"""Escenario de demostración: deja solicitudes ya en cada etapa, en Capturando Carbono, Plantaciones
Sustentables y Restauración Hidrológico-Forestal.

Se corre a voluntad (NO al arrancar y nunca en las pruebas):

    docker compose exec backend python -m app.semillas.flujo_demo

No inserta datos directos: maneja la API del propio sistema, en proceso, con los usuarios de prueba y las
mismas reglas que una persona usando las pantallas. Requiere las semillas de demostración (convocatorias con
presupuesto, cupos y tarifa) y una base **sin solicitudes**; si ya hay, se detiene sin tocar nada.

Qué deja (todo ficticio):
- Capturando Carbono: seis solicitudes llevadas hasta los **resultados publicados** (HU-16): tres aprobadas, una
  en lista de espera por presupuesto, una no aprobada por el comité y una no procedente jurídica. Las tres
  aprobadas siguen el ciclo de vida: una **pagada** (con informe final y verificación), una **verificada** (pago
  final por solicitar) y una **contratada** (con apoyo calculado). La convocatoria queda abierta.
- Plantaciones Sustentables: seis hasta el **acta emitida**, **sin publicar** (se ve «Por publicar»): tres
  aprobadas, dos en lista de espera por cupo y una no procedente jurídica; las aprobadas quedan **contratada**,
  con el contrato **en revisión** y con el contrato **liberado** para firma. Más seis solicitudes en etapas
  anteriores (enviada, con faltantes, recibida, visita programada, dictaminada por el técnico y no procedente
  técnica).
- Restauración Hidrológico-Forestal: seis con acta emitida; las tres aprobadas recorren todo el ciclo (contrato,
  firma, apoyo, pagos con cheque, verificación) y la convocatoria se **cierra**: quedan **concluida**.
- La solicitud de Capturando Carbono `contratada` ya tiene su CLABE registrada (HU-19). La baja con evidencia (HU-25)
  y la sustitución con la lista de espera (HU-35) se muestran en vivo con ella y con la persona en lista de espera.
- No se deja ningún caso en `posible_incumplimiento`: se resuelve en vivo (HU-25) o no se cierra la convocatoria.
- La lista de espera por presupuesto solo sale en Capturando Carbono: PS y RHF tienen un tope de hectáreas que
  limita el monto.
"""
import io
import math
import sys

from sqlalchemy import func, select

from app.nucleo import base_datos
from app.nucleo.tiempo import fecha_hoy
from app.semillas.pdf_demo import generar_pdf
from app.semillas.roles import CONTRASENA_PRUEBA
from app.servicios.solicitudes.modelos import Solicitud

# Ficticios, coherentes con los usuarios de prueba: (usuario, nombres, primer apellido, segundo apellido).
PERSONAS = [
    ("solicitante", "Sofía", "Solicitante", "Prueba"),
    ("solicitante2", "Sara", "Solicitante", "Dos"),
    ("solicitante3", "Sergio", "Solicitante", "Tres"),
    ("solicitante4", "Silvia", "Solicitante", "Cuatro"),
    ("solicitante5", "Saúl", "Solicitante", "Cinco"),
    ("solicitante6", "Sonia", "Solicitante", "Seis"),
]
CURP_INCUMPLIDA = "DEMO000202MMCADE02"  # del catálogo de personas incumplidas (adeudo vigente)
CONCEPTO = {"capturando_carbono": "cc_reforestacion", "plantaciones_sustentables": "ps_maderable",
            "restauracion_hidrologico_forestal": "rhf_modalidad_uno"}
DOCUMENTO_PROGRAMA = {"capturando_carbono": "registro_plantacion", "restauracion_hidrologico_forestal": "proyecto_rhf"}
FOTO = b"\x89PNG\r\n\x1a\n" + b"0" * 64
VIABILIDAD_ALTA = {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}

# Las seis solicitudes de cada programa: (índice de persona, hectáreas, viabilidad, jurídico procedente).
# Puntajes de referencia ~75, 70, 60, 30, 30 y no procedente. Las 150 ha de la tercera no caben en el presupuesto de CC.
PRINCIPALES = (
    (0, 5, VIABILIDAD_ALTA, True),
    (1, 2, VIABILIDAD_ALTA, True),
    (2, 150, {"zona_prioritaria": True}, True),
    (3, 5, {}, True),
    (4, 5, {}, True),
    (5, 5, {}, False),
)


class Persona:
    """Una sesión de la API (en proceso) con las credenciales de un usuario de prueba."""

    def __init__(self, app, usuario: str):
        from fastapi.testclient import TestClient
        self.http = TestClient(app)
        self.usuario = usuario
        self.correo = f"{usuario}@probosque.test"
        self._ok(self.http.post("/api/auth/ingresar", json={"correo": self.correo, "contrasena": CONTRASENA_PRUEBA}))

    @staticmethod
    def _ok(respuesta, esperados=(200, 201)):
        if respuesta.status_code not in esperados:
            raise RuntimeError(f"{respuesta.request.method} {respuesta.request.url.path} → "
                               f"{respuesta.status_code}: {respuesta.text[:300]}")
        return respuesta

    def get(self, ruta, **kw):
        return self._ok(self.http.get(ruta, **kw)).json()

    def post(self, ruta, **kw):
        return self._ok(self.http.post(ruta, **kw))

    def put(self, ruta, **kw):
        return self._ok(self.http.put(ruta, **kw))


class Escenario:
    def __init__(self):
        from app.main import crear_app  # se importa aquí: `app.main` también usa las semillas
        from fastapi.testclient import TestClient
        self.app = crear_app()
        # Un solo arranque de la aplicación (carga el menú); las sesiones de cada persona lo reutilizan.
        self._arranque = TestClient(self.app)
        self._arranque.__enter__()
        self.pdf = generar_pdf("Documento de demostración", ["Contenido ficticio de demostración."])
        self._personas: dict[str, Persona] = {}
        self.duenos: dict[int, str] = {}  # solicitud_id → usuario solicitante

    def como(self, usuario: str) -> Persona:
        if usuario not in self._personas:
            self._personas[usuario] = Persona(self.app, usuario)
        return self._personas[usuario]

    # ---------- Sprint 2: solicitud, envío y recepción ----------
    def enviar(self, indice: int, programa: str, hectareas: float, curp: str | None = None,
               refrendo: dict | None = None) -> int:
        usuario, nombres, apellido1, apellido2 = PERSONAS[indice]
        c = self.como(usuario)
        programas = c.get("/api/solicitudes/catalogos/programas")
        municipio = next(m for m in c.get("/api/solicitudes/catalogos/municipios") if m["nombre"] == "Toluca")
        solicitud_id = c.post("/api/solicitudes", json={
            "programa_id": next(p["id"] for p in programas if p["clave"] == programa),
            "municipio_id": municipio["id"]}).json()["id"]
        curp = curp or f"DEMO00000{indice + 1}HDFBBB0{indice + 1}"
        c.put(f"/api/solicitudes/{solicitud_id}", json={
            "datos_501": {
                "tipo_persona": "propietario", "denominacion": "",
                "personas": {"solicitante": {"nombre": nombres, "primer_apellido": apellido1}},
                "grupos": ["Ninguno"], "predio_nombre": f"Predio de demostración {indice + 1}",
                "poblacion_localidad": "Localidad de demostración", "superficie_total": str(hectareas),
                "superficies": {CONCEPTO[programa]: str(hectareas)}, "declaratoria_no_litigio": True,
                **({"refrendo": refrendo} if refrendo else {})},
            "datos_502": {
                "primer_apellido": apellido1, "segundo_apellido": apellido2, "nombres": nombres,
                "fecha_nacimiento": "1980-01-02", "sexo": "M", "estado_civil": "Soltera",
                "grado_estudios": "Licenciatura", "tipo_identificacion": "INE", "folio_identificacion": "PRGRJN84031515H400",
                "nacionalidad": "Mexicana", "entidad_nacimiento": "Estado de México", "curp": curp,
                "telefono_celular": "5512345678", "correo_electronico": c.correo, "calle": "Calle de demostración",
                "numero_exterior": "10", "colonia": "Centro", "localidad": "Toluca", "municipio": "Toluca",
                "entidad": "Estado de México", "codigo_postal": "52140"},
            "aviso_privacidad": True})
        documentos = ("identificacion", "curp", "propiedad") + (
            (DOCUMENTO_PROGRAMA[programa],) if programa in DOCUMENTO_PROGRAMA else ())
        for requisito in documentos:
            c.post(f"/api/solicitudes/{solicitud_id}/documentos", data={"requisito": requisito},
                   files={"archivo": ("documento.pdf", io.BytesIO(self.pdf), "application/pdf")})
        c.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar")
        c.post(f"/api/solicitudes/{solicitud_id}/enviar")
        return solicitud_id

    def revisar(self, solicitud_id: int, resultado="cumple", observacion="") -> None:
        delegacion = self.como("delegacion.toluca")
        detalle = delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}")
        for d in detalle["documentos"]:
            if d["aplica"] and d["archivo_id"] and d["clave"] != "registro_502":
                delegacion.put(f"/api/recepcion/solicitudes/{solicitud_id}/documentos/{d['clave']}/revision",
                               json={"resultado": resultado, "observacion": observacion})

    def recibir(self, solicitud_id: int) -> None:
        self.revisar(solicitud_id)
        self.como("delegacion.toluca").post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})

    # ---------- Sprint 3: visita, polígono y dictamen técnico ----------
    def visita_asignada(self, solicitud_id: int) -> tuple[int, str]:
        """La visita se asigna sola al recibir la solicitud (cola FIFO): devuelve su id y su técnico."""
        visita = next(v for v in self.como("coordinador.tecnico").get("/api/visitas")
                      if v["solicitud_id"] == solicitud_id and v["estado"] == "programada")
        return visita["id"], visita["tecnico_correo"].split("@")[0]

    def visita_y_poligono(self, solicitud_id: int, hectareas: float, indice: int, validar: bool = True) -> None:
        visita_id, usuario_tecnico = self.visita_asignada(solicitud_id)
        tecnico = self.como(usuario_tecnico)
        tecnico.put(f"/api/visitas/{visita_id}/diagnostico", json={"cobertura": "Media", "accesibilidad": "Buena"})
        tecnico.post(f"/api/visitas/{visita_id}/evidencias", files={"archivo": ("foto.png", io.BytesIO(FOTO), "image/png")})
        tecnico.post(f"/api/visitas/{visita_id}/cerrar")
        lat, lon = 19.29 + indice * 0.01, -99.65
        lado = math.sqrt(hectareas * 10_000)
        dlat, dlon = lado / 111_195, lado / (111_195 * math.cos(math.radians(lat)))
        tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": [
            {"lat": lat, "lon": lon}, {"lat": lat, "lon": lon + dlon},
            {"lat": lat + dlat, "lon": lon + dlon}, {"lat": lat + dlat, "lon": lon}]})
        if validar:
            self.validar_poligono(solicitud_id)

    def validar_poligono(self, solicitud_id: int) -> None:
        """HU-10.5: la Delegación valida el polígono (si la validación está activa)."""
        delegacion = self.como("delegacion.toluca")
        if delegacion.get(f"/api/poligonos/solicitudes/{solicitud_id}")["validacion_activa"]:
            delegacion.post(f"/api/poligonos/solicitudes/{solicitud_id}/validacion", json={
                "decision": "validar", "zona_correcta": True, "trazo_correcto": True})

    def dictamen_tecnico(self, solicitud_id: int, viabilidad: dict, procede=True) -> None:
        criterios = {"zona_elegible": True, "vegetacion_acorde": True, **viabilidad}
        if procede:
            cuerpo = {"criterios": criterios, "resultado": "procede",
                      "fundamento": "Cumple los criterios técnicos (dato ficticio de demostración)."}
        else:
            cuerpo = {"criterios": {**criterios, "recibe_otro_pago_ambiental": True}, "resultado": "no_procede",
                      "fundamento": "El predio ya recibe otro pago por servicios ambientales (dato ficticio)."}
        self.como("tecnico.dictaminador").post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=cuerpo)

    # ---------- Sprint 4: jurídico, priorización, comité y resultados ----------
    def dictaminada(self, indice: int, programa: str, hectareas: float, viabilidad: dict, curp=None, procede=True) -> int:
        solicitud_id = self.enviar(indice, programa, hectareas, curp)
        self.recibir(solicitud_id)
        self.visita_y_poligono(solicitud_id, hectareas, indice)
        self.dictamen_tecnico(solicitud_id, viabilidad, procede)
        return solicitud_id

    def juridico(self, solicitud_id: int, procedente: bool) -> None:
        juridica = self.como("unidad.juridica")
        if procedente:
            cuerpo = {"resultado": "procedente", "motivo": "Documentación legal completa y sin impedimentos (ficticio).",
                      "acredita_propiedad": True, "identidad_coincide": True,
                      "representacion_acreditada": True, "sin_controversia": True}
        else:
            # Se conservan las marcas que la pantalla precarga del catálogo de incumplidos (no se corrigen).
            marcas = juridica.get(f"/api/juridico/solicitudes/{solicitud_id}")["dictamen"]
            cuerpo = {**{k: marcas[k] for k in ("en_listado_incumplidos", "tiene_adeudo")},
                      "resultado": "no_procedente", "motivo": "Adeudo vigente con PROBOSQUE (dato ficticio)."}
        juridica.post(f"/api/juridico/solicitudes/{solicitud_id}/emitir", json=cuerpo)

    def factibles(self, programa: str) -> list[int]:
        ids = []
        for indice, hectareas, viabilidad, procedente in PRINCIPALES:
            incumplida = not procedente
            if programa == "plantaciones_sustentables":
                hectareas = min(hectareas, 50)  # con 150 ha no cabría en el presupuesto de la demostración
            ids.append(self.dictaminada(indice, programa, hectareas, viabilidad,
                                        curp=CURP_INCUMPLIDA if incumplida else None))
            self.juridico(ids[-1], procedente)
            self.duenos[ids[-1]] = PERSONAS[indice][0]
            print(f"    {PERSONAS[indice][0]}: solicitud {ids[-1]} → {'factible' if procedente else 'no procedente (jurídico)'}")
        return ids

    def publicacion_id(self, programa: str) -> int:
        direccion = self.como("direccion.restauracion")
        return next(c["id"] for c in direccion.get("/api/priorizacion/convocatorias")["convocatorias"]
                    if c["programa_clave"] == programa)

    def propuesta_enviada(self, programa: str) -> int:
        publicacion_id = self.publicacion_id(programa)
        direccion = self.como("direccion.restauracion")
        direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta")
        direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar")
        return publicacion_id

    def acta(self, publicacion_id: int, acuerdos: list[dict] | None = None) -> None:
        secretaria = self.como("direccion.general")
        base = f"/api/comite/convocatorias/{publicacion_id}"
        secretaria.put(f"{base}/acuerdos", json={"fecha_sesion": fecha_hoy().isoformat(), "acuerdos": acuerdos or []})
        integrantes = secretaria.get(base)["integrantes"]
        secretaria.put(f"{base}/votos", json={"votos": [
            {"integrante_id": i["id"], "presente": True, "voto": "a_favor"} for i in integrantes]})
        secretaria.post(f"{base}/acta/emitir")

    def publicar_resultados(self, publicacion_id: int) -> None:
        self.como("direccion.restauracion").post(f"/api/resultados/convocatorias/{publicacion_id}/publicar", json={})

    # ---------- 3 programas completos: contrato, firma, apoyo, pagos, verificación y cierre ----------
    def aprobadas(self, publicacion_id: int) -> list[int]:
        """Solicitudes aprobadas por el comité, en el orden de la propuesta."""
        contexto = self.como("direccion.general").get(f"/api/comite/convocatorias/{publicacion_id}")
        return [a["solicitud_id"] for a in sorted(contexto["acuerdos"], key=lambda a: a["posicion"])
                if a["decision"] == "aprobada"]

    def contrato_elaborado(self, solicitud_id: int, hasta: str = "liberado") -> int:
        """`hasta`: `borrador`, `en_revision` o `liberado`. Devuelve el id del contrato."""
        direccion = self.como("direccion.restauracion")
        contrato = direccion.post(f"/api/contratos/solicitudes/{solicitud_id}", json={}).json()
        contrato_id = contrato["id"]
        direccion.put(f"/api/contratos/{contrato_id}", json={"actividades": [
            a["clave"] for g in contrato["actividades_opciones"] for a in g["actividades"]]})
        if hasta in ("en_revision", "liberado"):
            direccion.post(f"/api/contratos/{contrato_id}/enviar")
        if hasta == "liberado":
            self.como("unidad.juridica").post(f"/api/contratos/{contrato_id}/liberar")
        return contrato_id

    def contratada(self, solicitud_id: int) -> None:
        contrato_id = self.contrato_elaborado(solicitud_id)
        self.como(self.duenos[solicitud_id]).post(f"/api/contratos/{contrato_id}/firmado",
                                                  files={"archivo": ("contrato-firmado.pdf", self.pdf, "application/pdf")})
        self.como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": True})

    def apoyo(self, solicitud_id: int) -> dict:
        return self.como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}").json()

    def pagar(self, ministracion_id: int, referencia: str) -> None:
        pago = self.como("direccion.restauracion").post(f"/api/pagos/ministraciones/{ministracion_id}/solicitar").json()
        self.como("finanzas").post(f"/api/pagos/solicitudes/{pago['id']}/pagar", json={
            "fecha": fecha_hoy().isoformat(), "monto": pago["monto"], "medio": "cheque", "referencia": referencia})

    def clabe(self, solicitud_id: int) -> None:
        """HU-19: la persona beneficiaria registra su CLABE (datos ficticios; dígito verificador calculado)."""
        from app.servicios.contratos.clabe import digito_verificador
        base = "01218000011835971"
        self.como(self.duenos[solicitud_id]).put(f"/api/contratos/mio/{solicitud_id}/datos-bancarios", data={
            "titular": "Titular ficticio de demostración", "banco": "Banco ficticio",
            "clabe": base + str(digito_verificador(base))})

    def verificada(self, solicitud_id: int, programa: str) -> list[dict]:
        """Contratada → apoyo → 1.ª ministración (si hay) → informe (CC) → verificación. Devuelve las ministraciones."""
        self.contratada(solicitud_id)
        ministraciones = self.apoyo(solicitud_id)["ministraciones"]
        for m in ministraciones:
            if m["condicion"] == "firma_contrato":
                self.pagar(m["id"], f"CH-FIRMA-{solicitud_id}")
        if programa == "capturando_carbono":
            self.como(self.duenos[solicitud_id]).post(f"/api/solicitudes/{solicitud_id}/informe-final", files=[
                ("informe", ("informe-final.pdf", self.pdf, "application/pdf")),
                ("evidencias", ("evidencia.png", b"\x89PNG\r\n\x1a\n" + b"0" * 64, "image/png"))])
        self.como("tecnico.campo").post(f"/api/cumplimiento/solicitudes/{solicitud_id}/visita", data={
            "porcentaje_cumplimiento": "100", "observaciones": "Cumple lo pactado (dato ficticio)."})
        self.como("delegacion.toluca").post(f"/api/cumplimiento/solicitudes/{solicitud_id}/verificacion", json={
            "observaciones": "Se confirma el reporte del técnico (dato ficticio)."})
        return ministraciones

    def pagada(self, solicitud_id: int, programa: str) -> None:
        ministraciones = self.verificada(solicitud_id, programa)
        ultima = next(m for m in ministraciones if m["condicion"] == "verificacion")
        self.pagar(ultima["id"], f"CH-FINAL-{solicitud_id}")

    # ---------- Escenarios por programa ----------
    def capturando_carbono(self) -> None:
        print("Capturando Carbono: hasta resultados publicados")
        ids = self.factibles("capturando_carbono")
        publicacion_id = self.propuesta_enviada("capturando_carbono")
        # El comité no aprueba la última de la lista de espera por cupo (cambia lo propuesto, con motivo).
        self.acta(publicacion_id, [{"solicitud_id": ids[4], "decision": "no_aprobada",
                                    "motivo": "El comité no la aprueba (dato ficticio de demostración)."}])
        self.publicar_resultados(publicacion_id)
        pagada, verificada, contratada = self.aprobadas(publicacion_id)
        self.pagada(pagada, "capturando_carbono")
        print(f"    solicitud {pagada}: pagada (informe, verificación y pagos con cheque)")
        self.verificada(verificada, "capturando_carbono")
        print(f"    solicitud {verificada}: verificada, pago final por solicitar")
        self.contratada(contratada)
        self.apoyo(contratada)
        self.clabe(contratada)
        print(f"    solicitud {contratada}: contratada, apoyo calculado y CLABE registrada")

    def plantaciones(self) -> None:
        print("Plantaciones Sustentables: acta emitida, sin publicar, y solicitudes en etapas anteriores")
        self.factibles("plantaciones_sustentables")
        publicacion_id = self.propuesta_enviada("plantaciones_sustentables")
        self.acta(publicacion_id)
        contratada, en_revision, liberado = self.aprobadas(publicacion_id)
        self.contratada(contratada)
        self.apoyo(contratada)
        self.contrato_elaborado(en_revision, "en_revision")
        self.contrato_elaborado(liberado, "liberado")
        print(f"    solicitudes {contratada} (contratada), {en_revision} (contrato en revisión) y {liberado} "
              "(contrato liberado, esperando firma)")
        print("  Etapas anteriores:")
        programa = "plantaciones_sustentables"
        self.enviar(0, programa, 5)
        print("    solicitante: enviada, esperando recepción")
        x2 = self.enviar(1, programa, 5)
        self.revisar(x2, "no_cumple", "El documento no es legible (dato ficticio).")
        self.como("delegacion.toluca").post(f"/api/recepcion/solicitudes/{x2}/recibir", json={})
        print("    solicitante2: con documentos faltantes y plazo abierto")
        self.recibir(self.enviar(2, programa, 5))
        print("    solicitante3: recibida (con folio), sin visita")
        x4 = self.enviar(3, programa, 5)
        self.recibir(x4)
        self.programar_visita(x4)
        print("    solicitante4: visita técnica programada")
        self.dictaminada(4, programa, 5, VIABILIDAD_ALTA)
        print("    solicitante5: dictamen técnico favorable, pendiente del dictamen jurídico")
        self.dictaminada(5, programa, 5, {}, procede=False)
        print("    solicitante6: no procedente por el dictamen técnico")

    def restauracion(self) -> None:
        print("Restauración Hidrológico-Forestal: ciclo completo y convocatoria cerrada (concluida)")
        self.factibles("restauracion_hidrologico_forestal")
        publicacion_id = self.propuesta_enviada("restauracion_hidrologico_forestal")
        self.acta(publicacion_id)
        for solicitud_id in self.aprobadas(publicacion_id):
            self.pagada(solicitud_id, "restauracion_hidrologico_forestal")
            print(f"    solicitud {solicitud_id}: pagada")
        self.como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
        print("    convocatoria cerrada: las pagadas pasan a concluida")

    def ejecutar(self) -> None:
        try:
            self.capturando_carbono()
            self.plantaciones()
            self.restauracion()
        finally:
            self._arranque.__exit__(None, None, None)


def ejecutar() -> int:
    sesion = base_datos.nueva_sesion()
    try:
        existentes = sesion.scalar(select(func.count()).select_from(Solicitud))
    finally:
        sesion.close()
    if existentes:
        print(f"Ya hay {existentes} solicitudes: el escenario necesita una base sin solicitudes y no se ejecutó.\n"
              "Para repetirlo hay que reiniciar los datos (docker compose down -v; borra todo, confírmalo antes).")
        return 1
    Escenario().ejecutar()
    print("Listo. Entra con los usuarios de prueba (contraseña admin123); ver docs/pruebas-manuales.md.")
    return 0


if __name__ == "__main__":
    sys.exit(ejecutar())
