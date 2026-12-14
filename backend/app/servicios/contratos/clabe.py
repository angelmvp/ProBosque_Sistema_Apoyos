"""HU-19: CLABE interbancaria y datos bancarios de la persona beneficiaria.

Solo con el contrato `firmado`. Exactamente 18 dígitos con dígito verificador válido (pesos 3, 7, 1). Se puede
corregir mientras no exista un pago por depósito ni la solicitud esté pagada. La CLABE nunca sale completa.
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import Conflicto, DatosInvalidos
from app.nucleo.tiempo import ZONA
from app.servicios.archivos.almacenamiento import guardar_documento_solicitud
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.contratos.modelos import Contrato, CuentaBancaria
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.seguimiento import expediente as exp
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import obtener_solicitud

PESOS = (3, 7, 1)

# Catálogo de bancos (pedido del equipo): clave de 3 dígitos con que empieza la CLABE (catálogo SPEI de
# Banxico / ABM) y nombre. Son los bancos de uso común en México; PROBOSQUE no ha publicado cuáles acepta.
BANCOS = {
    "002": "Banamex", "012": "BBVA México", "014": "Santander", "021": "HSBC", "030": "BanBajío",
    "036": "Inbursa", "042": "Mifel", "044": "Scotiabank", "058": "Banregio", "059": "Invex", "060": "Bansí",
    "062": "Afirme", "072": "Banorte", "127": "Banco Azteca", "128": "Autofin", "130": "Compartamos",
    "132": "Multiva", "136": "Intercam Banco", "137": "BanCoppel", "140": "Consubanco", "152": "Bancrea",
    "166": "Banco del Bienestar", "019": "Banjército",
}


def catalogo_bancos() -> list[dict]:
    return sorted(({"clave": clave, "nombre": nombre} for clave, nombre in BANCOS.items()),
                  key=lambda banco: banco["nombre"].casefold())
ESTADOS_SIN_EDICION = ("pagada", "concluida", "baja")


def digito_verificador(primeros_17: str) -> int:
    suma = sum((int(d) * PESOS[i % 3]) % 10 for i, d in enumerate(primeros_17))
    return (10 - suma % 10) % 10


def clabe_valida(clabe: str) -> bool:
    return len(clabe) == 18 and clabe.isdigit() and digito_verificador(clabe[:17]) == int(clabe[17])


def enmascarar(clabe: str) -> str:
    """HU-19-CA-3: solo se ven los últimos 4 dígitos."""
    return "*" * 14 + clabe[-4:]


def de_solicitud(sesion: Session, solicitud_id: int) -> CuentaBancaria | None:
    return sesion.scalar(select(CuentaBancaria).where(CuentaBancaria.solicitud_id == solicitud_id))


def a_dict(cuenta: CuentaBancaria | None) -> dict | None:
    if cuenta is None:
        return None
    return {"titular": cuenta.titular, "banco": cuenta.banco, "clabe": enmascarar(cuenta.clabe),
            "tiene_caratula": bool(cuenta.caratula_archivo_id), "registrada_en": cuenta.registrada_en,
            "actualizada_en": cuenta.actualizada_en}


def pagada_por_deposito(sesion: Session, solicitud_id: int) -> bool:
    return sesion.scalar(select(Pago.id).join(SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(
        SolicitudPago.solicitud_id == solicitud_id, Pago.medio == "deposito").limit(1)) is not None


def _validar(titular: str, banco: str, clabe: str) -> None:
    errores = []
    if not titular:
        errores.append({"campo": "titular", "mensaje": "Captura el titular de la cuenta."})
    if not banco:
        errores.append({"campo": "banco", "mensaje": "Elige el banco."})
    elif banco not in BANCOS.values():
        errores.append({"campo": "banco", "mensaje": "Elige un banco del catálogo."})
    if len(clabe) != 18 or not clabe.isdigit():
        errores.append({"campo": "clabe", "mensaje": "La CLABE debe tener 18 dígitos."})  # HU-19-CA-2
    elif not clabe_valida(clabe):
        errores.append({"campo": "clabe", "mensaje": "El dígito verificador de la CLABE no es válido."})
    elif banco in BANCOS.values() and BANCOS.get(clabe[:3]) != banco:
        errores.append({"campo": "clabe", "mensaje": f"La CLABE no es de {banco}: sus 3 primeros dígitos "
                                                     "corresponden a otro banco."})
    if errores:
        raise DatosInvalidos("Los datos bancarios no son válidos.", errores)


def _minuta_de_cambio(sesion: Session, solicitud: Solicitud, usuario: Usuario, anterior: tuple[str, str, str],
                      nueva: tuple[str, str, str], con_caratula: bool) -> None:
    """Minuta del cambio de cuenta (pedido del equipo). El primer registro no la lleva y la CLABE va enmascarada."""
    def datos(cuenta: tuple[str, str, str]) -> list[str]:
        titular, banco, clabe = cuenta
        return [f"Titular: {titular or 'sin dato'}", f"Banco: {banco or 'sin dato'}",
                f"CLABE: {enmascarar(clabe) if clabe else 'sin dato'}"]

    cambios = [nombre for nombre, antes, ahora in zip(("titular", "banco", "CLABE"), anterior, nueva) if antes != ahora]
    exp.minuta_de_paso(
        sesion, exp.de_solicitud(sesion, solicitud), "Cambio de cuenta bancaria", "cambio_cuenta",
        [f"Datos que cambiaron: {', '.join(cambios)}.", "", "Cuenta anterior", *datos(anterior), "",
         "Cuenta nueva", *datos(nueva)],
        " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])),
        documentos=["Estado de cuenta o carátula bancaria"] if con_caratula else None,
        firmar=False)  # la persona captura el cambio en el portal; no firma la minuta


def guardar(sesion: Session, solicitud_id: int, usuario: Usuario, titular: str, banco: str, clabe: str,
            caratula: tuple[str, bytes] | None = None) -> CuentaBancaria:
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    if contrato is None or contrato.estado != "firmado":
        raise Conflicto("Los datos bancarios se registran cuando el contrato está firmado.")  # HU-19-CA-1
    if solicitud.estado in ESTADOS_SIN_EDICION or pagada_por_deposito(sesion, solicitud_id):
        raise Conflicto("Ya no se pueden modificar los datos bancarios: existe un pago por depósito o la "
                        "solicitud ya no admite cambios.")
    titular, banco, clabe = (titular or "").strip(), (banco or "").strip(), (clabe or "").strip()
    if obtener_configuracion().validar_clabe:
        _validar(titular, banco, clabe)
    # VALIDAR_CLABE=false: se guarda lo capturado, sin revisarlo (pedido del equipo); solo se recorta a la columna.
    titular, banco, clabe = titular[:200], banco[:120], clabe[:18]
    archivo = guardar_documento_solicitud(sesion, *caratula) if caratula else None
    cuenta = de_solicitud(sesion, solicitud_id)
    anterior = (cuenta.titular, cuenta.banco, cuenta.clabe) if cuenta else None
    if cuenta is None:
        cuenta = CuentaBancaria(solicitud_id=solicitud_id, titular=titular, banco=banco, clabe=clabe)
        sesion.add(cuenta)
    cuenta.titular, cuenta.banco, cuenta.clabe = titular, banco, clabe
    cuenta.actualizada_en = datetime.now(ZONA)
    if archivo is not None:
        cuenta.caratula_archivo_id = archivo.id
        exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), archivo.id, "caratula_bancaria",
                              "Estado de cuenta o carátula bancaria")
    if anterior is not None and anterior != (titular, banco, clabe):
        _minuta_de_cambio(sesion, solicitud, usuario, anterior, (titular, banco, clabe), archivo is not None)
    registrar(sesion, accion="clabe_registrada", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return cuenta


def propia(sesion: Session, solicitud_id: int, usuario: Usuario) -> dict:
    """Estado de la pantalla: si ya se puede capturar, los datos guardados (enmascarados) y si siguen editables."""
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    firmado = contrato is not None and contrato.estado == "firmado"
    bloqueada = solicitud.estado in ESTADOS_SIN_EDICION or pagada_por_deposito(sesion, solicitud_id)
    return {"contrato_firmado": firmado, "editable": firmado and not bloqueada,
            "cuenta": a_dict(de_solicitud(sesion, solicitud_id)), "bancos": catalogo_bancos()}
