"""Para las demostraciones de CC, PS y RHF: hace lo de otras tres personas solicitantes.

    docker compose exec backend python -m app.semillas.acompanantes PROGRAMA [modo]

PROGRAMA es `cc`, `ps` o `rhf`. Modos:
    (nada)         envía las 3 solicitudes ya
    --esperar      las envía en cuanto `solicitante` mande la suya desde el navegador
    --pasos        hace lo que les toque en este momento: firmar, registrar CLABE, entregar el informe de
                   actividades (solo CC) y confirmar el pago
    --automatico   las dos cosas: espera, envía y sigue atendiendo sus pasos hasta Ctrl+C

Usa la API del sistema con `solicitante2` a `4` y el autollenado de pruebas, así que pasan las mismas
validaciones que si se capturara a mano. Solo hace lo de la persona solicitante: recibir, dictaminar, aprobar,
validar la firma y pagar se hace desde las pantallas. Se puede repetir sin duplicar nada.
Para enviar requiere HABILITAR_AUTOLLENADO=true y la convocatoria del programa vigente. Todo es ficticio.
"""
import io
import struct
import sys
import time
import zlib

from sqlalchemy import select

from app.nucleo import base_datos
from app.semillas.flujo_demo import Persona
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo import servicio as catalogo
from app.servicios.contratos import servicio as contratos
from app.servicios.contratos.clabe import digito_verificador
from app.servicios.contratos.modelos import CuentaBancaria
from app.servicios.cumplimiento import servicio as cumplimiento
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

PROGRAMAS = {"cc": cumplimiento.CC, "ps": "plantaciones_sustentables", "rhf": "restauracion_hidrologico_forestal"}
PRINCIPAL = "solicitante"
# Municipios de la Delegación Toluca, para que las reciba la misma persona que a la principal.
# La CURP y la clave de elector coinciden entre sí (fecha y sexo); el autollenado daría la misma a las tres.
ACOMPANANTES = (
    {"usuario": "solicitante2", "municipio": "Toluca", "predio": "Predio El Encino (prueba)",
     "curp": "SODS790520MMCLSR04", "clave_elector": "SLDSSR79052015M200", "nacimiento": "1979-05-20", "sexo": "M"},
    {"usuario": "solicitante3", "municipio": "Zinacantepec", "predio": "Rancho La Loma (prueba)",
     "curp": "SOTS820903HMCLRR05", "clave_elector": "SLTRSR82090315H300", "nacimiento": "1982-09-03", "sexo": "H"},
    {"usuario": "solicitante4", "municipio": "Almoloya de Juárez", "predio": "Predio Las Cruces (prueba)",
     "curp": "SOCS901127MMCLTL08", "clave_elector": "SLCTSL90112715M400", "nacimiento": "1990-11-27", "sexo": "M"},
)


def _situacion(clave: str, usuario: str) -> tuple[int | None, bool]:
    """(id del borrador de PS sin enviar, ya envió en la convocatoria vigente)."""
    sesion = base_datos.nueva_sesion()
    try:
        programa = next(p for p in catalogo.listar_programas(sesion) if p.clave == clave)
        convocatoria = publicaciones.convocatoria_vigente(sesion, programa.id)
        if convocatoria is None:
            sys.exit(f"No hay convocatoria vigente de {programa.nombre}: publícala primero.")
        propias = list(sesion.scalars(select(Solicitud).join(Usuario, Usuario.id == Solicitud.solicitante_id)
                                      .where(Usuario.correo == f"{usuario}@probosque.test",
                                             Solicitud.programa_id == programa.id)))
        borrador = next((s.id for s in propias if s.estado == "borrador"), None)
        return borrador, any(s.estado != "borrador" and s.publicacion_id == convocatoria.id for s in propias)
    finally:
        sesion.close()


def _enviar(app, clave: str, datos: dict) -> None:
    usuario = datos["usuario"]
    borrador, enviada = _situacion(clave, usuario)
    if enviada:
        print(f"  {usuario}: ya tenía su solicitud enviada; no se repite.")
        return
    persona = Persona(app, usuario)
    if borrador is None:
        programas = persona.get("/api/solicitudes/catalogos/programas")
        municipios = persona.get("/api/solicitudes/catalogos/municipios")
        borrador = persona.post("/api/solicitudes", json={
            "programa_id": next(p["id"] for p in programas if p["clave"] == clave),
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
    print(f"  {usuario}: {prefolio} enviada ({datos['municipio']}, 5 ha).")


def _pendientes(clave: str) -> list[tuple[str, str, str, int]]:
    """Lo que hoy les toca a las tres: (clave, usuario, paso, id). Sale del estado en la base."""
    sesion = base_datos.nueva_sesion()
    try:
        lista = []
        for datos in ACOMPANANTES:
            usuario = datos["usuario"]
            propias = sesion.scalars(select(Solicitud).join(Usuario, Usuario.id == Solicitud.solicitante_id)
                                     .where(Usuario.correo == f"{usuario}@probosque.test").order_by(Solicitud.id))
            for s in propias:
                if s.programa.clave != clave:
                    continue
                contrato = contratos.de_solicitud(sesion, s.id)
                if contrato and contrato.estado == "liberado":
                    lista.append((f"firmar:{contrato.id}", usuario, "firmar", contrato.id))
                if (contrato and contrato.estado == "firmado" and s.estado in ("contratada", "verificada")
                        and not sesion.scalar(select(CuentaBancaria.id).where(CuentaBancaria.solicitud_id == s.id))):
                    lista.append((f"clabe:{s.id}", usuario, "clabe", s.id))
                if (clave == cumplimiento.CC and s.estado == "contratada" and contrato and contrato.estado == "firmado"
                        and cumplimiento.informe_de(sesion, s.id) is None):
                    lista.append((f"informe:{s.id}", usuario, "informe", s.id))
                pagos = sesion.scalars(select(SolicitudPago.id).join(Pago, Pago.solicitud_pago_id == SolicitudPago.id)
                                       .where(SolicitudPago.solicitud_id == s.id,
                                              Pago.recepcion_confirmada_en.is_(None)))
                lista.extend((f"confirmar:{p}", usuario, "confirmar", p) for p in pagos)
        return lista
    finally:
        sesion.close()


def _foto() -> bytes:
    """PNG verde de 240 × 160, para que la evidencia se vea en el visor."""
    def bloque(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    filas = (b"\x00" + bytes((46, 125, 70)) * 240) * 160
    return (b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", 240, 160, 8, 2, 0, 0, 0))
            + bloque(b"IDAT", zlib.compress(filas)) + bloque(b"IEND", b""))


def _hacer(app, usuario: str, paso: str, numero: int) -> str:
    persona = Persona(app, usuario)  # sesión nueva: en modo automático la anterior pudo caducar
    if paso == "firmar":
        persona.post(f"/api/contratos/{numero}/firmar")
        return "firmó su contrato (falta que la Delegación valide la firma)"
    if paso == "clabe":
        # CLABE ficticia, distinta por persona, con su dígito verificador.
        base = f"0121800001183597{usuario[-1]}"
        datos = persona.get("/api/auth/yo")
        persona.put(f"/api/contratos/mio/{numero}/datos-bancarios", data={
            "titular": datos["nombre_completo"], "banco": "BBVA México", "clabe": base + str(digito_verificador(base))})
        return "registró su CLABE"
    if paso == "informe":
        informe = construir_pdf(["INFORME DE ACTIVIDADES (PRUEBA)", "Reforestación realizada en el predio apoyado."],
                                [(persona.get("/api/auth/yo")["nombre_completo"], "Persona beneficiaria")])
        persona.post(f"/api/solicitudes/{numero}/informe-final", files=[
            ("informe", ("informe-actividades.pdf", io.BytesIO(informe), "application/pdf")),
            ("evidencias", ("evidencia.png", io.BytesIO(_foto()), "image/png"))])
        return "entregó su informe de actividades"
    persona.post(f"/api/pagos/solicitudes/{numero}/confirmar-recepcion")
    return "confirmó que recibió su pago"


def _atender(app, clave: str, fallidos: set[str]) -> int:
    hechos = 0
    for tarea, usuario, paso, numero in _pendientes(clave):
        if tarea in fallidos:
            continue
        try:
            print(f"  {usuario}: {_hacer(app, usuario, paso, numero)}.", flush=True)
            hechos += 1
        except RuntimeError as error:
            fallidos.add(tarea)  # no se insiste: se muestra una vez
            print(f"  {usuario}: no se pudo ({error})", flush=True)
    return hechos


def ejecutar(opciones: list[str]) -> int:
    from fastapi.testclient import TestClient
    from app.main import crear_app

    elegidos = [o for o in opciones if o in PROGRAMAS]
    if len(elegidos) != 1:
        print("Indica el programa: cc, ps o rhf. Ejemplo: python -m app.semillas.acompanantes ps --automatico")
        return 2
    clave = PROGRAMAS[elegidos[0]]
    automatico, pasos = "--automatico" in opciones, "--pasos" in opciones
    if (automatico or "--esperar" in opciones) and not _situacion(clave, PRINCIPAL)[1]:
        print(f"Esperando a que `solicitante` envíe su solicitud de {elegidos[0].upper()}… (Ctrl+C para cancelar)",
              flush=True)
        while not _situacion(clave, PRINCIPAL)[1]:
            time.sleep(3)
    app = crear_app()
    with TestClient(app):
        if pasos:
            if not _atender(app, clave, set()):
                print("Las tres no tienen ningún paso pendiente por ahora.")
            return 0
        for datos in ACOMPANANTES:
            _enviar(app, clave, datos)
        print("Listo: entra con `delegacion.toluca` a /recepcion para verlas junto a la principal.", flush=True)
        if automatico:
            print("Atendiendo sus pasos… Ctrl+C para terminar.", flush=True)
            fallidos: set[str] = set()
            while True:
                _atender(app, clave, fallidos)
                time.sleep(3)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(ejecutar(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(0)
