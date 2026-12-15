"""Herramienta de demostración (no es parte del sistema): menú de consola para avanzar tres solicitudes acompañantes.

    docker compose exec backend python -m app.semillas.acompanantes [cc|ps|rhf]

Muestra las solicitudes de `solicitante2` a `4` con su siguiente paso. Nada avanza solo: se pulsa 1, 2 o 3 para hacer
el siguiente paso de esa acompañante (`t` para las tres). Incluye lo de la persona solicitante y lo del personal. La
propuesta de priorización, el acta del comité, los resultados, la nómina y el cierre se hacen en las pantallas.

Lo que alguien rechaza en las pantallas (documento «no cumple», polígono devuelto, «no procede», contrato observado,
fuera en el comité) detiene a esa acompañante. Usa la API del sistema con los usuarios de prueba, así que pasan las
mismas validaciones que si se capturara a mano. Para enviar requiere HABILITAR_AUTOLLENADO=true y la convocatoria del
programa vigente. Todo es ficticio.
"""
import io
import math
import struct
import sys
import zlib

from sqlalchemy import select

from app.nucleo import base_datos
from app.nucleo.tiempo import fecha_hoy
from app.semillas.flujo_demo import Persona
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo import servicio as catalogo
from app.servicios.contratos import servicio as contratos
from app.servicios.contratos.clabe import digito_verificador
from app.servicios.contratos.modelos import CuentaBancaria
from app.servicios.cumplimiento import servicio as cumplimiento
from app.servicios.cumplimiento.modelos import VerificacionCumplimiento, VisitaCumplimiento
from app.servicios.juridico.modelos import DictamenJuridico
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.requisitos.modelos import DocumentoSolicitud
from app.servicios.seguimiento import poligonos
from app.servicios.seguimiento.modelos import DictamenTecnico, Visita
from app.servicios.solicitudes.folios import folio_de
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

PROGRAMAS = {"cc": cumplimiento.CC, "ps": "plantaciones_sustentables", "rhf": "restauracion_hidrologico_forestal"}
PRINCIPAL = "solicitante"
# Municipios de la Delegación Toluca, para que las reciba la misma persona que a la principal.
# La CURP y la clave de elector coinciden entre sí (fecha y sexo); el autollenado daría la misma a las tres.
ACOMPANANTES = (
    {"usuario": "solicitante2", "municipio": "Toluca", "predio": "Predio El Encino (prueba)", "centro": (19.2926, -99.6569),
     "curp": "SODS790520MMCLSR04", "clave_elector": "SLDSSR79052015M200", "nacimiento": "1979-05-20", "sexo": "M"},
    {"usuario": "solicitante3", "municipio": "Zinacantepec", "predio": "Rancho La Loma (prueba)", "centro": (19.2836, -99.7347),
     "curp": "SOTS820903HMCLRR05", "clave_elector": "SLTRSR82090315H300", "nacimiento": "1982-09-03", "sexo": "H"},
    {"usuario": "solicitante4", "municipio": "Almoloya de Juárez", "predio": "Predio Las Cruces (prueba)", "centro": (19.3739, -99.7420),
     "curp": "SOCS901127MMCLTL08", "clave_elector": "SLCTSL90112715M400", "nacimiento": "1990-11-27", "sexo": "M"},
)
DELEGACION = "delegacion.toluca"
AVANCE_CONTRATO = {"borrador": 1, "observado": 1, "en_revision": 2, "liberado": 3, "firma_cargada": 4, "firmado": 5}
# Todos los pasos que puede hacer el menú.
PASOS = {"recepcion", "visita", "poligono", "validacion", "dictamen", "juridico", "contrato1", "contrato2",
         "contrato3", "contrato4", "contrato5", "clabe", "apoyo", "informe", "visita_cumplimiento", "verificacion",
         "solicitar:firma_contrato", "solicitar:verificacion", "pagar:firma_contrato", "pagar:verificacion", "confirmar"}
# Texto de cada paso, en el orden en que se ofrece cuando hay varios posibles.
ETIQUETAS = {
    "enviar_solicitud": "enviar su solicitud", "recibir": "recibir (Delegación)", "visitar": "hacer la visita técnica",
    "levantar": "levantar el polígono", "validar": "validar el polígono", "dictaminar": "dictamen técnico",
    "juridico": "dictamen jurídico", "elaborar": "elaborar el contrato", "enviar": "enviar el contrato a Jurídico",
    "liberar": "liberar el contrato", "firmar": "firmar el contrato", "validar_firma": "validar la firma",
    "clabe": "registrar la CLABE", "apoyo": "calcular el apoyo", "solicitar": "solicitar el pago",
    "pagar": "registrar el pago", "confirmar": "confirmar que recibió el pago", "informe": "entregar el informe",
    "visita_cumplimiento": "visita de verificación", "verificar": "verificar (Delegación)",
}
ORDEN = list(ETIQUETAS)


def _de(sesion, usuario: str, programa: str) -> list[Solicitud]:
    """Solicitudes de una persona de prueba en un programa, la más reciente primero."""
    consulta = (select(Solicitud).join(Usuario, Usuario.id == Solicitud.solicitante_id)
                .where(Usuario.correo == f"{usuario}@probosque.test").order_by(Solicitud.id.desc()))
    return [s for s in sesion.scalars(consulta) if s.programa.clave == programa]


def _foto() -> bytes:
    """PNG verde de 240 × 160, para que la evidencia se vea en el visor."""
    def bloque(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    filas = (b"\x00" + bytes((46, 125, 70)) * 240) * 160
    return (b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", 240, 160, 8, 2, 0, 0, 0))
            + bloque(b"IDAT", zlib.compress(filas)) + bloque(b"IEND", b""))


# ---------- Envío de las tres solicitudes ----------

def _enviar(app, programa: str, datos: dict, borrador: int | None) -> str:
    persona = Persona(app, datos["usuario"])
    if borrador is None:
        programas = persona.get("/api/solicitudes/catalogos/programas")
        municipios = persona.get("/api/solicitudes/catalogos/municipios")
        borrador = persona.post("/api/solicitudes", json={
            "programa_id": next(p["id"] for p in programas if p["clave"] == programa),
            "municipio_id": next(m["id"] for m in municipios if m["nombre"] == datos["municipio"])}).json()["id"]
    base = f"/api/solicitudes/{borrador}"
    datos_501 = persona.post(f"{base}/autollenar/1").json()["datos_501"]
    datos_501.update(predio_nombre=datos["predio"], representante_legal="no")
    persona.put(base, json={"datos_501": datos_501})
    datos_502 = persona.post(f"{base}/autollenar/2").json()["datos_502"]
    datos_502.update(curp=datos["curp"], folio_identificacion=datos["clave_elector"],
                     fecha_nacimiento=datos["nacimiento"], sexo=datos["sexo"])
    persona.put(base, json={"datos_502": datos_502, "aviso_privacidad": True})
    for paso in (3, 4):
        persona.post(f"{base}/autollenar/{paso}")
    persona.post(f"{base}/pasos/2/validar")
    prefolio = persona.post(f"{base}/enviar").json()["prefolio"]
    return f"{prefolio} enviada ({datos['municipio']}, 5 ha)"


# ---------- Qué se hizo ya con cada solicitud ----------

def _hechos(sesion, s: Solicitud) -> set[str]:
    hechos: set[str] = set()
    uno = lambda modelo: sesion.scalar(select(modelo).where(modelo.solicitud_id == s.id))  # noqa: E731
    if s.estado not in ("borrador", "enviada", "con_faltantes"):
        hechos.add("recepcion")
    visita = sesion.scalar(select(Visita.id).where(Visita.solicitud_id == s.id, Visita.estado == "realizada"))
    if visita:
        hechos.add("visita")
    poligono = poligonos.obtener(sesion, s.id)
    if poligono:
        hechos.add("poligono")
        if poligono.validacion == "validado":
            hechos.add("validacion")
    dictamen = uno(DictamenTecnico)
    if dictamen and dictamen.estado == "emitido":
        hechos.add("dictamen")
    juridico = uno(DictamenJuridico)
    if juridico and juridico.estado == "emitido":
        hechos.add("juridico")
    contrato = contratos.de_solicitud(sesion, s.id)
    if contrato:
        hechos.update(f"contrato{n}" for n in range(1, AVANCE_CONTRATO.get(contrato.estado, 0) + 1))
    if uno(CuentaBancaria):
        hechos.add("clabe")
    if uno(CalculoApoyo):
        hechos.add("apoyo")
    if cumplimiento.informe_de(sesion, s.id):
        hechos.add("informe")
    if uno(VisitaCumplimiento):
        hechos.add("visita_cumplimiento")
    if uno(VerificacionCumplimiento):
        hechos.add("verificacion")
    for sp in sesion.scalars(select(SolicitudPago).where(SolicitudPago.solicitud_id == s.id)):
        condicion = sesion.get(Ministracion, sp.ministracion_id).condicion
        hechos.add(f"solicitar:{condicion}")
        pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id))
        if pago:
            hechos.add(f"pagar:{condicion}")
            if pago.recepcion_confirmada_en:
                hechos.add("confirmar")
    return hechos


# ---------- Pasos del personal y de la persona solicitante ----------

def _recibir(app, numero: int) -> str:
    delegacion = Persona(app, DELEGACION)
    for d in delegacion.get(f"/api/recepcion/solicitudes/{numero}")["documentos"]:
        if d["aplica"] and d["archivo_id"] and d["clave"] != "registro_502":
            delegacion.put(f"/api/recepcion/solicitudes/{numero}/documentos/{d['clave']}/revision",
                           json={"resultado": "cumple", "observacion": ""})
    delegacion.post(f"/api/recepcion/solicitudes/{numero}/recibir", json={})
    return "recibida por la Delegación"


def _visitar(app, numero: int) -> str:
    visita = next((v for v in Persona(app, "coordinador.tecnico").get("/api/visitas")
                   if v["solicitud_id"] == numero and v["estado"] == "programada"), None)
    if visita is None:
        raise RuntimeError("La solicitud no tiene visita programada.")
    tecnico = Persona(app, visita["tecnico_correo"].split("@")[0])
    base = f"/api/visitas/{visita['id']}"
    tecnico.put(f"{base}/diagnostico", json={"cobertura": "Media", "accesibilidad": "Buena",
                                             "observaciones": "Sin novedades (dato de prueba)."})
    tecnico.post(f"{base}/evidencias", files={"archivo": ("evidencia.png", io.BytesIO(_foto()), "image/png")})
    tecnico.post(f"{base}/cerrar")
    return "visita técnica cerrada"


def _levantar(app, numero: int, centro: tuple[float, float], hectareas: float) -> str:
    lat, lon = centro
    lado = math.sqrt(hectareas * 10_000)
    dlat, dlon = lado / 111_195, lado / (111_195 * math.cos(math.radians(lat)))
    Persona(app, "tecnico.campo").put(f"/api/poligonos/solicitudes/{numero}", json={"vertices": [
        {"lat": lat, "lon": lon}, {"lat": lat, "lon": lon + dlon},
        {"lat": lat + dlat, "lon": lon + dlon}, {"lat": lat + dlat, "lon": lon}]})
    return "polígono levantado"


def _validar_poligono(app, numero: int) -> str:
    Persona(app, DELEGACION).post(f"/api/poligonos/solicitudes/{numero}/validacion",
                                  json={"decision": "validar", "zona_correcta": True, "trazo_correcto": True})
    return "polígono validado"


def _dictaminar(app, numero: int) -> str:
    Persona(app, "tecnico.dictaminador").post(f"/api/dictamenes/solicitudes/{numero}/emitir", json={
        "criterios": {"zona_elegible": True, "vegetacion_acorde": True}, "resultado": "procede",
        "fundamento": "Cumple los criterios técnicos (dato de prueba)."})
    return "dictamen técnico: procede"


def _juridico(app, numero: int) -> str:
    juridica = Persona(app, "unidad.juridica")
    marcas = juridica.get(f"/api/juridico/solicitudes/{numero}")["dictamen"]
    impedida = marcas["en_listado_incumplidos"] or marcas["tiene_adeudo"]
    juridica.post(f"/api/juridico/solicitudes/{numero}/emitir", json={
        "en_listado_incumplidos": marcas["en_listado_incumplidos"], "tiene_adeudo": marcas["tiene_adeudo"],
        "resultado": "no_procedente" if impedida else "procedente",
        "motivo": "Con impedimentos (dato de prueba)." if impedida else "Documentación completa (dato de prueba).",
        "acredita_propiedad": True, "identidad_coincide": True, "representacion_acreditada": True,
        "sin_controversia": True})
    return "dictamen jurídico: " + ("no procede" if impedida else "procede")


def _contrato(app, paso: str, numero: int) -> str:
    if paso == "elaborar":
        direccion = Persona(app, "direccion.restauracion")
        contrato = direccion.post(f"/api/contratos/solicitudes/{numero}", json={}).json()
        direccion.put(f"/api/contratos/{contrato['id']}", json={"actividades": [
            a["clave"] for g in contrato["actividades_opciones"] for a in g["actividades"]]})
        return "contrato elaborado"
    if paso == "enviar":
        Persona(app, "direccion.restauracion").post(f"/api/contratos/{numero}/enviar")
        return "contrato enviado a Jurídico"
    if paso == "liberar":
        Persona(app, "unidad.juridica").post(f"/api/contratos/{numero}/liberar")
        return "contrato liberado"
    Persona(app, DELEGACION).post(f"/api/contratos/{numero}/validar-firma", json={"aceptar": True})
    return "firma validada"


def _firmar(app, usuario: str, contrato_id: int) -> str:
    Persona(app, usuario).post(f"/api/contratos/{contrato_id}/firmar")
    return "firmó su contrato"


def _clabe(app, usuario: str, numero: int) -> str:
    persona = Persona(app, usuario)
    base = f"0121800001183597{usuario[-1]}"  # ficticia, distinta por persona, con su dígito verificador
    persona.put(f"/api/contratos/mio/{numero}/datos-bancarios", data={
        "titular": persona.get("/api/auth/yo")["nombre_completo"], "banco": "BBVA México",
        "clabe": base + str(digito_verificador(base))})
    return "registró su CLABE"


def _apoyo(app, numero: int) -> str:
    Persona(app, "finanzas").post(f"/api/apoyos/solicitudes/{numero}")
    return "apoyo calculado"


def _informe(app, usuario: str, numero: int) -> str:
    persona = Persona(app, usuario)
    informe = construir_pdf(["INFORME DE ACTIVIDADES (PRUEBA)", "Reforestación realizada en el predio apoyado."],
                            [(persona.get("/api/auth/yo")["nombre_completo"], "Persona beneficiaria")])
    persona.post(f"/api/solicitudes/{numero}/informe-final", files=[
        ("informe", ("informe-actividades.pdf", io.BytesIO(informe), "application/pdf")),
        ("evidencias", ("evidencia.png", io.BytesIO(_foto()), "image/png"))])
    return "entregó su informe de actividades"


def _visita_cumplimiento(app, numero: int) -> str:
    Persona(app, "tecnico.campo").post(f"/api/cumplimiento/solicitudes/{numero}/visita", data={
        "porcentaje_cumplimiento": "100", "observaciones": "Cumple lo pactado (dato de prueba)."},
        files=[("evidencias", ("evidencia.png", io.BytesIO(_foto()), "image/png"))])
    return "visita de verificación registrada"


def _verificar(app, numero: int) -> str:
    Persona(app, DELEGACION).post(f"/api/cumplimiento/solicitudes/{numero}/verificacion", json={
        "observaciones": "Se confirma el reporte del técnico (dato de prueba)."})
    return "verificada por la Delegación"


def _solicitar_pago(app, ministracion_id: int) -> str:
    Persona(app, "direccion.restauracion").post(f"/api/pagos/ministraciones/{ministracion_id}/solicitar")
    return "pago solicitado"


def _pagar(app, solicitud_pago_id: int, monto: str) -> str:
    Persona(app, "finanzas").post(f"/api/pagos/solicitudes/{solicitud_pago_id}/pagar", json={
        "fecha": fecha_hoy().isoformat(), "monto": monto, "medio": "cheque",
        "referencia": f"CH-PRUEBA-{solicitud_pago_id}"})
    return "pago registrado"


def _confirmar(app, usuario: str, solicitud_pago_id: int) -> str:
    Persona(app, usuario).post(f"/api/pagos/solicitudes/{solicitud_pago_id}/confirmar-recepcion")
    return "confirmó que recibió su pago"


def _siguientes(sesion, s: Solicitud, datos: dict) -> list:
    """Los pasos que hoy se pueden hacer en una acompañante: (clave, acción)."""
    usuario, propios, n = datos["usuario"], _hechos(sesion, s), s.id
    tareas: list = []

    def falta(paso: str) -> bool:
        return paso not in propios

    if falta("recepcion") and s.estado == "enviada":
        rechazado = sesion.scalar(select(DocumentoSolicitud.solicitud_id).where(
            DocumentoSolicitud.solicitud_id == n, DocumentoSolicitud.resultado == "no_cumple"))
        if not rechazado:
            tareas.append(("recibir", lambda app: _recibir(app, n)))
    if s.estado == "recibida":
        poligono = poligonos.obtener(sesion, n)
        dictamen = sesion.scalar(select(DictamenTecnico.id).where(DictamenTecnico.solicitud_id == n))
        validado = poligono is not None and (not poligonos.validacion_activa() or poligono.validacion == "validado")
        programada = sesion.scalar(select(Visita.id).where(Visita.solicitud_id == n, Visita.estado == "programada"))
        if falta("visita") and programada:
            tareas.append(("visitar", lambda app: _visitar(app, n)))
        elif falta("poligono") and "visita" in propios:
            hectareas = float(poligonos._declarada_ha(s) or 5)
            tareas.append(("levantar", lambda app: _levantar(app, n, datos["centro"], hectareas)))
        elif (falta("validacion") and poligonos.validacion_activa() and poligono is not None
              and poligono.validacion == "pendiente" and poligono.elegible):
            tareas.append(("validar", lambda app: _validar_poligono(app, n)))
        elif falta("dictamen") and "visita" in propios and validado and poligono.elegible and not dictamen:
            tareas.append(("dictaminar", lambda app: _dictaminar(app, n)))
    if falta("juridico") and s.estado == "dictaminada" and not sesion.scalar(
            select(DictamenJuridico.id).where(DictamenJuridico.solicitud_id == n)):
        tareas.append(("juridico", lambda app: _juridico(app, n)))

    contrato = contratos.de_solicitud(sesion, n)
    if contrato is None:
        if "contrato1" in PASOS and s.estado == "aprobada":
            tareas.append(("elaborar", lambda app: _contrato(app, "elaborar", n)))
    else:
        c = contrato.id
        if contrato.estado == "borrador" and "contrato2" in PASOS:
            tareas.append(("enviar", lambda app: _contrato(app, "enviar", c)))
        elif contrato.estado == "en_revision" and "contrato3" in PASOS:
            tareas.append(("liberar", lambda app: _contrato(app, "liberar", c)))
        elif contrato.estado == "liberado" and "contrato4" in PASOS and not contrato.motivo_rechazo_firma:
            tareas.append(("firmar", lambda app: _firmar(app, usuario, c)))
        elif contrato.estado == "firma_cargada" and "contrato5" in PASOS:
            tareas.append(("validar_firma", lambda app: _contrato(app, "validar", c)))

    firmado = contrato is not None and contrato.estado == "firmado"
    vigente = firmado and s.estado in ("contratada", "verificada")
    if vigente:
        # La CLABE también se registra con el apoyo calculado: sin ella la nómina deja fuera el pago.
        if ({"clabe", "apoyo"} & PASOS) and "clabe" not in propios:
            tareas.append(("clabe", lambda app: _clabe(app, usuario, n)))
        if falta("apoyo"):
            tareas.append(("apoyo", lambda app: _apoyo(app, n)))
    if firmado and s.estado == "contratada":
        cc = s.programa.clave == cumplimiento.CC
        if cc and falta("informe"):
            tareas.append(("informe", lambda app: _informe(app, usuario, n)))
        if falta("visita_cumplimiento") and (not cc or "informe" in propios):
            tareas.append(("visita_cumplimiento", lambda app: _visita_cumplimiento(app, n)))
        if falta("verificacion") and "visita_cumplimiento" in propios:
            tareas.append(("verificar", lambda app: _verificar(app, n)))

    calculo = sesion.scalar(select(CalculoApoyo.id).where(CalculoApoyo.solicitud_id == n))
    if calculo and vigente:
        for m in sesion.scalars(select(Ministracion).where(Ministracion.calculo_id == calculo,
                                                           Ministracion.estado == "programada")):
            if f"solicitar:{m.condicion}" in PASOS and (m.condicion != "verificacion" or s.estado == "verificada"):
                tareas.append((f"solicitar:{m.id}", lambda app, i=m.id: _solicitar_pago(app, i)))
    for sp in sesion.scalars(select(SolicitudPago).where(SolicitudPago.solicitud_id == n)):
        m = sesion.get(Ministracion, sp.ministracion_id)
        pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id))
        if pago is None:
            if sp.estado in ("solicitada", "vencida") and f"pagar:{m.condicion}" in PASOS:
                tareas.append((f"pagar:{sp.id}", lambda app, i=sp.id, t=str(m.monto): _pagar(app, i, t)))
        elif "confirmar" in PASOS and not pago.recepcion_confirmada_en:
            tareas.append((f"confirmar:{sp.id}", lambda app, i=sp.id: _confirmar(app, usuario, i)))
    return sorted(tareas, key=lambda x: ORDEN.index(x[0].split(":")[0]))


# ---------- Menú ----------

def _detalle(sesion, s: Solicitud) -> str:
    """Estado de la solicitud, con lo que la detiene o lo que falta en las pantallas."""
    estado = s.estado.replace("_", " ")
    poligono = poligonos.obtener(sesion, s.id)
    contrato = contratos.de_solicitud(sesion, s.id)
    if s.estado == "enviada" and sesion.scalar(select(DocumentoSolicitud.solicitud_id).where(
            DocumentoSolicitud.solicitud_id == s.id, DocumentoSolicitud.resultado == "no_cumple")):
        return f"{estado}: tiene un documento «no cumple»"
    if s.estado == "recibida" and poligono is not None and poligonos.validacion_activa():
        return f"{estado}, polígono {poligono.validacion}"
    if s.estado == "factible":
        return f"{estado}: falta la propuesta y el comité (pantallas)"
    if contrato is not None and s.estado in ("aprobada", "contratada"):
        return f"{estado}, contrato {contrato.estado.replace('_', ' ')}"
    return estado


def _tablero(programa: str) -> list[dict]:
    """Una fila por acompañante: su solicitud, cómo va y su siguiente paso (o None)."""
    sesion = base_datos.nueva_sesion()
    try:
        registro = next(p for p in catalogo.listar_programas(sesion) if p.clave == programa)
        vigente = publicaciones.convocatoria_vigente(sesion, registro.id)
        filas = []
        for datos in ACOMPANANTES:
            propias = _de(sesion, datos["usuario"], programa)
            s = next((x for x in propias if x.estado != "borrador"), None)
            if s is None or (vigente is not None and s.publicacion_id != vigente.id):
                fila = {"folio": "—", "estado": "sin solicitud", "clave": None, "accion": None}
                if vigente is None:
                    fila["estado"] += ": no hay convocatoria vigente"
                else:
                    borrador = next((x.id for x in propias if x.estado == "borrador"), None)
                    fila["clave"] = "enviar_solicitud"
                    fila["accion"] = lambda app, d=datos, b=borrador: _enviar(app, programa, d, b)
            else:
                folio = folio_de(sesion, s.id)
                tareas = _siguientes(sesion, s, datos)
                clave, accion = tareas[0] if tareas else (None, None)
                fila = {"folio": folio.valor if folio else s.prefolio, "estado": _detalle(sesion, s),
                        "clave": clave.split(":")[0] if clave else None, "accion": accion}
            filas.append({"usuario": datos["usuario"], **fila})
        return filas
    finally:
        sesion.close()


def _principal(programa: str) -> str:
    """Cómo va la solicitud de `solicitante`, para compararla."""
    sesion = base_datos.nueva_sesion()
    try:
        s = next((x for x in _de(sesion, PRINCIPAL, programa) if x.estado != "borrador"), None)
        if s is None:
            return "sin solicitud enviada"
        folio = folio_de(sesion, s.id)
        return f"{folio.valor if folio else s.prefolio} · {_detalle(sesion, s)}"
    finally:
        sesion.close()


def _avanzar(app, fila: dict) -> None:
    if fila["accion"] is None:
        print(f"  {fila['usuario']}: no tiene ningún paso que hacer ahora.")
        return
    try:
        print(f"  {fila['usuario']}: {fila['accion'](app)}.")
    except Exception as error:  # una traba se muestra y el menú sigue
        print(f"  {fila['usuario']}: no se pudo ({error})")


def ejecutar(opciones: list[str]) -> int:
    from fastapi.testclient import TestClient
    from app.main import crear_app

    siglas = list(PROGRAMAS)
    actual = next((o for o in opciones if o in PROGRAMAS), "ps")
    app = crear_app()
    with TestClient(app):
        while True:
            filas = _tablero(PROGRAMAS[actual])
            print(f"\n=== Acompañantes de {actual.upper()} ===")
            print(f"  Tu solicitud (solicitante): {_principal(PROGRAMAS[actual])}\n")
            for n, fila in enumerate(filas, start=1):
                paso = ETIQUETAS[fila["clave"]] if fila["clave"] else "—"
                print(f"  [{n}] {fila['usuario']:<13} {fila['folio']:<14} {fila['estado']}")
                print(f"      siguiente paso: {paso}")
            print("\n  1, 2, 3 = siguiente paso · t = las tres · p = cambiar programa · Enter = actualizar · q = salir")
            try:
                opcion = input("> ").strip().lower()
            except EOFError:
                return 0
            if opcion == "q":
                return 0
            if opcion == "p":
                actual = siglas[(siglas.index(actual) + 1) % len(siglas)]
            elif opcion == "t":
                for fila in _tablero(PROGRAMAS[actual]):
                    _avanzar(app, fila)
            elif opcion.isdigit() and 1 <= int(opcion) <= len(filas):
                _avanzar(app, _tablero(PROGRAMAS[actual])[int(opcion) - 1])


if __name__ == "__main__":
    try:
        sys.exit(ejecutar(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(0)
