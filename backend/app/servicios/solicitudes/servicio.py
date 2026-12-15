"""Reglas de negocio para solicitudes y recepción."""
from datetime import datetime
import re
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import AccesoDenegado, Conflicto, DatosInvalidos, NoEncontrado
from app.servicios import programas
from app.servicios.apoyos import calculo as apoyos
from app.servicios.archivos.almacenamiento import guardar_documento_solicitud, guardar_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.catalogo import servicio as catalogo
from app.servicios.cierre.guardia import exigir_abierta_para_solicitar
from app.servicios.catalogo.modelos import Municipio, Programa
from app.servicios.expedientes.modelos import Expediente, ExpedienteDocumento
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.requisitos.modelos import DocumentoSolicitud, Requisito
from app.servicios.requisitos.servicio import (
    GRUPOS, NINGUNO, anios_previos, asegurar_catalogo, checklist, faltantes, guardar_grupos,
    guardar_superficies,
)
from app.servicios.solicitudes import folios, identidad
from app.servicios.solicitudes.modelos import Acuse, Folio, Recepcion, RegistroRefrendo, Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

ZONA = ZoneInfo("America/Mexico_City")
ESTADOS = ("borrador", "enviada", "recibida", "con_faltantes", "desechada", "no_procedente", "dictaminada",
           "factible", "aprobada", "lista_espera", "no_aprobada", "contratada", "baja", "verificada",
           "posible_incumplimiento", "pagada", "concluida", "suspendida")
ENTIDAD_PREDETERMINADA = "Estado de México"
# Personas que se capturan según el tipo de persona (I.1). Las demás no se muestran ni se guardan.
PERSONAS_POR_TIPO = {
    "propietario": ("solicitante", "segunda_beneficiaria"),
    "poseedor": ("solicitante", "segunda_beneficiaria"),
    "nucleo_agrario": ("solicitante", "secretario", "tesorero", "segunda_beneficiaria"),
    "sociedad": ("solicitante", "secretario", "tesorero", "segunda_beneficiaria"),
    "otro": ("solicitante", "secretario", "tesorero", "segunda_beneficiaria"),
}
TOLERANCIA_HA = 0.0005

folio_de = folios.folio_de


def _obtener(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    return solicitud


def exigir_propietario(sesion: Session, solicitud_id: int, usuario: Usuario) -> Solicitud:
    solicitud = _obtener(sesion, solicitud_id)
    if solicitud.solicitante_id != usuario.id:
        raise AccesoDenegado("La solicitud no pertenece a la persona autenticada.")
    return solicitud


def convocatoria_de(sesion: Session, solicitud: Solicitud) -> Publicacion | None:
    return sesion.get(Publicacion, solicitud.publicacion_id) if solicitud.publicacion_id else None


def anio_convocatoria(sesion: Session, solicitud: Solicitud) -> int:
    return folios.anio_de(sesion, solicitud)


def borrador_de(sesion: Session, usuario: Usuario) -> Solicitud | None:
    return sesion.scalar(select(Solicitud).where(
        Solicitud.solicitante_id == usuario.id, Solicitud.estado == "borrador"
    ).order_by(Solicitud.id))


def crear(sesion: Session, usuario: Usuario, programa_id: int, municipio_id: int) -> Solicitud:
    municipio = sesion.get(Municipio, municipio_id)
    if municipio is None:
        raise NoEncontrado("El municipio no existe.")
    programa = sesion.get(Programa, programa_id)
    if programa is None or not programa.solicitud_en_linea:
        raise DatosInvalidos("El programa no admite solicitudes en línea.")
    # Corte de la convocatoria (2026-12-13): cerrada, nadie empieza una solicitud; el aviso lo explica.
    for publicada in publicaciones.publicadas_de_programa(sesion, programa_id):
        if publicaciones.estado_de(publicada) == publicaciones.VIGENTE:
            exigir_abierta_para_solicitar(sesion, publicada.id)
    # Un solo borrador activo por usuario (por confirmar si debe ser por programa).
    existente = borrador_de(sesion, usuario)
    if existente is not None:
        raise Conflicto(
            f"Ya tienes un borrador en curso ({existente.prefolio or 'solicitud ' + str(existente.id)}). "
            "Continúalo o descártalo para iniciar otro.",
            [{"campo": "borrador_id", "mensaje": str(existente.id)}],
        )
    # HU-03-CA-2: solo se puede solicitar un programa con convocatoria vigente.
    convocatoria = publicaciones.convocatoria_vigente(sesion, programa_id)
    if convocatoria is None:
        raise Conflicto("El programa no tiene una convocatoria vigente; no se pueden iniciar solicitudes.")
    solicitud = Solicitud(solicitante_id=usuario.id, programa_id=programa_id,
                          municipio_id=municipio_id, region_id=municipio.region_id,
                          publicacion_id=convocatoria.id)
    sesion.add(solicitud)
    sesion.flush()
    sesion.refresh(solicitud)
    folios.asignar_prefolio(sesion, solicitud)
    asegurar_catalogo(sesion)
    registrar(sesion, accion="solicitud_creada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=solicitud.prefolio, usuario_id=usuario.id)
    return solicitud


def descartar(sesion: Session, solicitud: Solicitud, usuario: Usuario) -> None:
    """Descarta un borrador (y sus documentos) para poder iniciar otro."""
    if solicitud.estado != "borrador":
        raise Conflicto("Solo se puede descartar una solicitud en borrador.")
    registrar(sesion, accion="borrador_descartado", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=solicitud.prefolio or "", usuario_id=usuario.id)
    sesion.delete(solicitud)
    sesion.flush()


def normalizar_501(datos: dict) -> dict:
    """Limpia lo que no aplica según tipo de persona, PMF y certificado."""
    datos = dict(datos)
    for obsoleto in ("folio_refrendo_2023", "folio_refrendo_2024", "folio_refrendo_2025"):
        datos.pop(obsoleto, None)
    tipo = str(datos.get("tipo_persona", ""))
    personas = datos.get("personas") if isinstance(datos.get("personas"), dict) else {}
    if tipo in PERSONAS_POR_TIPO:
        personas = {clave: valor for clave, valor in personas.items() if clave in PERSONAS_POR_TIPO[tipo]}
    datos["personas"] = personas
    if tipo not in {"nucleo_agrario", "sociedad"}:
        datos["denominacion"] = ""
    if tipo != "otro":
        datos["tipo_persona_otro"] = ""
    if datos.get("pmf_vigente") != "si":
        datos["cuenta_certificado"] = ""
    if datos.get("pmf_vigente") != "si" or datos.get("cuenta_certificado") != "si":
        datos["tipo_certificado"] = ""
    refrendo = datos.get("refrendo") if isinstance(datos.get("refrendo"), dict) else {}
    filas = refrendo.get("folios") if isinstance(refrendo.get("folios"), list) else []
    if refrendo.get("aplica") != "si":
        filas = []
    if datos.get("representante_legal") not in ("si", "no"):
        datos["representante_legal"] = ""
    datos["refrendo"] = {
        "aplica": refrendo.get("aplica", "") if refrendo.get("aplica") in ("si", "no") else "",
        "folios": [{"anio": fila.get("anio"), "folio": str(fila.get("folio", "")).strip()}
                   for fila in filas if isinstance(fila, dict)],
    }
    return datos


def _nombre_completo_502(datos: dict, datos_501: dict) -> str:
    persona = ((datos_501.get("personas") or {}).get("solicitante") or {}) if isinstance(
        datos_501.get("personas"), dict) else {}
    nombres = str(datos.get("nombres", "")).strip() or str(persona.get("nombre", "")).strip()
    primero = str(datos.get("primer_apellido", "")).strip() or str(persona.get("primer_apellido", "")).strip()
    segundo = str(datos.get("segundo_apellido", "")).strip() or str(persona.get("segundo_apellido", "")).strip()
    return " ".join(filter(None, [nombres, primero, segundo]))


def estampar_502(solicitud: Solicitud, datos: dict) -> dict:
    """Campos de solo lectura que asigna el sistema: la persona no los captura."""
    datos = dict(datos)
    for obsoleto in ("folio_refrendo_2023", "folio_refrendo_2024", "folio_refrendo_2025"):
        datos.pop(obsoleto, None)
    deducidos = identidad.deducir(datos)
    if deducidos:
        # El sexo ya no se captura: se toma de la CURP o de la clave de elector.
        datos["sexo"] = deducidos["sexo"]
        for campo in ("fecha_nacimiento", "entidad_nacimiento"):
            if not str(datos.get(campo, "")).strip():
                datos[campo] = deducidos[campo]
    ahora = datetime.now(ZONA)
    municipio = str(datos.get("municipio", "")).strip() or solicitud.municipio.nombre
    datos["fecha_elaboracion"] = ahora.isoformat(timespec="seconds")
    datos["lugar_elaboracion"] = f"{municipio}, {ENTIDAD_PREDETERMINADA}"
    datos["lugar_fecha"] = f"{datos['lugar_elaboracion']}, {ahora.strftime('%d/%m/%Y %H:%M')}"
    datos["nombre_beneficiario"] = _nombre_completo_502(datos, solicitud.datos_501 or {})
    return datos


def actualizar_formulario(sesion: Session, solicitud: Solicitud, *, datos_501: dict | None = None,
                          datos_502: dict | None = None, aviso_privacidad: bool | None = None) -> Solicitud:
    if solicitud.estado != "borrador":
        raise Conflicto("Solo se puede editar una solicitud en borrador.")
    if datos_501 is not None:
        datos_501 = normalizar_501(datos_501)
        grupos = datos_501.get("grupos")
        grupos = [g for g in grupos if isinstance(g, str)] if isinstance(grupos, list) else []
        if NINGUNO in grupos and len(grupos) > 1:
            grupos = [NINGUNO]
        datos_501["grupos"] = grupos
        asegurar_catalogo(sesion)
        solicitud.datos_501 = datos_501
        guardar_superficies(sesion, solicitud.id, datos_501, solicitud.programa.clave)
        guardar_grupos(sesion, solicitud.id, grupos)
    if datos_502 is not None:
        _validar_formatos_502(sesion, datos_502)
        solicitud.datos_502 = estampar_502(solicitud, datos_502)
        asegurar_catalogo(sesion)
        requisito_502 = sesion.scalar(select(Requisito).where(Requisito.clave == "registro_502"))
        registro_502 = sesion.get(DocumentoSolicitud, (solicitud.id, requisito_502.id))
        if registro_502:
            registro_502.entregado = False
    if aviso_privacidad is not None:
        solicitud.aviso_privacidad = aviso_privacidad
    return solicitud


def _error_campos(errores: list[dict[str, str]], mensaje: str) -> None:
    if errores:
        raise DatosInvalidos(mensaje, errores)


def _exigir(datos: dict, campos: tuple[str, ...], prefijo: str) -> list[dict[str, str]]:
    return [{"campo": f"{prefijo}.{campo}", "mensaje": "Campo obligatorio"}
            for campo in campos if not str(datos.get(campo, "")).strip()]


def validar_501(solicitud: Solicitud, sesion: Session | None = None) -> None:
    datos = solicitud.datos_501 or {}
    errores: list[dict[str, str]] = []
    tipo = datos.get("tipo_persona", "")
    tipos = {"propietario", "poseedor", "nucleo_agrario", "sociedad", "otro"}
    if tipo not in tipos:
        errores.append({"campo": "datos_501.tipo_persona", "mensaje": "Selecciona un tipo de persona."})
    if tipo == "otro" and not str(datos.get("tipo_persona_otro", "")).strip():
        errores.append({"campo": "datos_501.tipo_persona_otro", "mensaje": "Campo obligatorio"})
    if tipo in {"nucleo_agrario", "sociedad"} and not str(datos.get("denominacion", "")).strip():
        errores.append({"campo": "datos_501.denominacion", "mensaje": "Campo obligatorio"})
    personas = datos.get("personas") or {}
    persona = personas.get("solicitante", {}) if isinstance(personas, dict) else {}
    for campo in ("nombre", "primer_apellido"):
        if not str(persona.get(campo, "")).strip():
            errores.append({"campo": f"datos_501.personas.solicitante.{campo}",
                            "mensaje": "Campo obligatorio"})
    grupos = datos.get("grupos")
    if not isinstance(grupos, list) or not grupos:
        errores.append({"campo": "datos_501.grupos", "mensaje": "Selecciona al menos una opción."})
    elif any(grupo not in GRUPOS for grupo in grupos):
        errores.append({"campo": "datos_501.grupos", "mensaje": "Hay un grupo que no existe en el catálogo."})
    elif "Ninguno" in grupos and len(grupos) > 1:
        errores.append({"campo": "datos_501.grupos", "mensaje": "Ninguno no puede combinarse con otros grupos."})
    for campo in ("predio_nombre", "poblacion_localidad"):
        if not str(datos.get(campo, "")).strip():
            errores.append({"campo": f"datos_501.{campo}", "mensaje": "Campo obligatorio"})
    cp_predio = str(datos.get("predio_codigo_postal", "")).strip()
    if cp_predio and sesion is not None:
        encontrado = catalogo.buscar_codigo_postal(sesion, cp_predio) if re.fullmatch(r"\d{5}", cp_predio) else None
        if encontrado is None:
            errores.append({"campo": "datos_501.predio_codigo_postal",
                            "mensaje": "El código postal no está en el catálogo de SEPOMEX."})
        elif encontrado["municipio"] != solicitud.municipio.nombre:
            errores.append({"campo": "datos_501.predio_codigo_postal",
                            "mensaje": f"El código postal es de {encontrado['municipio']}, "
                                       f"no de {solicitud.municipio.nombre}."})
    superficie = datos.get("superficie_total")
    try:
        superficie_total = float(superficie)
        if superficie_total <= 0:
            raise ValueError
    except (TypeError, ValueError):
        superficie_total = 0
        errores.append({"campo": "datos_501.superficie_total",
                        "mensaje": "La superficie total debe ser mayor que cero."})
    if not datos.get("declaratoria_no_litigio"):
        errores.append({"campo": "datos_501.declaratoria_no_litigio",
                        "mensaje": "Debes aceptar la declaratoria."})

    superficies = datos.get("superficies", {})
    if not isinstance(superficies, dict):
        superficies = {}
        errores.append({"campo": "datos_501.superficies", "mensaje": "Ingresa conceptos de superficie válidos."})
    suma = 0.0
    for clave, valor in superficies.items():
        if valor in (None, ""):
            continue
        try:
            hectareas = float(valor)
            if hectareas < 0:
                raise ValueError
            suma += hectareas
        except (TypeError, ValueError):
            errores.append({"campo": f"datos_501.superficies.{clave}",
                            "mensaje": "Ingresa una superficie válida y no negativa."})
    if superficie_total and abs(suma - superficie_total) > TOLERANCIA_HA:
        errores.append({"campo": "datos_501.superficies",
                        "mensaje": f"La suma de los conceptos ({_ha(suma)} ha) debe ser igual a la "
                                   f"superficie total ({_ha(superficie_total)} ha)."})
    if datos.get("pmf_vigente") == "si" and datos.get("cuenta_certificado") == "si" and not str(
        datos.get("tipo_certificado", "")
    ).strip():
        errores.append({"campo": "datos_501.tipo_certificado", "mensaje": "Campo obligatorio"})
    errores.extend(_validar_programa(solicitud.programa.clave, datos, superficie_total))
    errores.extend(_validar_refrendo(datos, anios_previos(
        folios.anio_de(sesion, solicitud) if sesion is not None else datetime.now(ZONA).year),
        sesion, str((solicitud.datos_502 or {}).get("curp", "")).strip().upper()))
    if datos.get("otro_programa_beneficiado") == "si" and not str(
        datos.get("otro_programa_detalle", "")
    ).strip():
        errores.append({"campo": "datos_501.otro_programa_detalle", "mensaje": "Campo obligatorio"})
    _error_campos(errores, "Revisa los campos obligatorios de la Solicitud Única.")


def _validar_programa(programa_clave: str, datos: dict, superficie_total: float) -> list[dict[str, str]]:
    """Reglas de la solicitud propias de SAH (superficie mínima) y MFS (modalidad y su rango de superficie)."""
    if programa_clave == programas.SAH and 0 < superficie_total < programas.MINIMO_HA_SAH:
        return [{"campo": "datos_501.superficie_total",
                 "mensaje": f"El programa pide al menos {programas.MINIMO_HA_SAH} ha."}]
    if programa_clave != programas.MFS:
        return []
    modalidad = programas.modalidad_de(datos)
    if modalidad is None:
        return [{"campo": "datos_501.mfs_modalidad", "mensaje": "Elige la modalidad de apoyo."}]
    if superficie_total and (
            (modalidad.mas_de_ha is not None and superficie_total <= modalidad.mas_de_ha)
            or (modalidad.hasta_ha is not None and superficie_total > modalidad.hasta_ha)):
        return [{"campo": "datos_501.superficie_total",
                 "mensaje": f"La superficie no corresponde a la modalidad «{modalidad.nombre}»."}]
    return []


def _ha(valor: float) -> str:
    return f"{valor:.3f}".rstrip("0").rstrip(".")


def mensaje_refrendo_inexistente(anio, folio) -> str:
    return (f"El folio de refrendo «{folio}» del año {anio} no existe en los registros previos para esta persona "
            "o entidad. Verifica el número; sin un folio válido no puedes continuar.")


def buscar_refrendo(sesion: Session, anio, folio: str, curp: str = "") -> RegistroRefrendo | None:
    """Busca el folio en los registros previos. Con CURP capturada, debe ser de la misma persona o entidad."""
    try:
        anio = int(anio)
    except (TypeError, ValueError):
        return None
    registro = sesion.scalar(select(RegistroRefrendo).where(
        RegistroRefrendo.anio == anio, func.upper(RegistroRefrendo.folio) == str(folio).strip().upper()))
    if registro is None or (curp and registro.curp.upper() != curp.upper()):
        return None
    return registro


def _validar_refrendo(datos: dict, anios_validos: list[int], sesion: Session | None = None,
                      curp: str = "") -> list[dict[str, str]]:
    refrendo = datos.get("refrendo") if isinstance(datos.get("refrendo"), dict) else {}
    errores: list[dict[str, str]] = []
    if refrendo.get("aplica") != "si":
        return errores
    filas = refrendo.get("folios") if isinstance(refrendo.get("folios"), list) else []
    if not filas:
        return [{"campo": "datos_501.refrendo", "mensaje": "Agrega al menos un folio de refrendo."}]
    vistos: set[int] = set()
    for indice, fila in enumerate(filas):
        campo = f"datos_501.refrendo.folios.{indice}"
        try:
            anio = int(fila.get("anio"))
        except (TypeError, ValueError):
            errores.append({"campo": f"{campo}.anio", "mensaje": "Selecciona el año."})
            continue
        if anio not in anios_validos:
            errores.append({"campo": f"{campo}.anio", "mensaje": "El año debe ser uno de los tres previos "
                            f"a la convocatoria ({', '.join(map(str, anios_validos))})."})
        elif anio in vistos:
            errores.append({"campo": f"{campo}.anio", "mensaje": "El año ya está repetido."})
            continue
        vistos.add(anio)
        if not str(fila.get("folio", "")).strip():
            errores.append({"campo": f"{campo}.folio", "mensaje": "Campo obligatorio"})
        elif sesion is not None and anio in anios_validos and buscar_refrendo(sesion, anio, fila["folio"], curp) is None:
            errores.append({"campo": f"{campo}.folio", "mensaje": mensaje_refrendo_inexistente(anio, fila["folio"])})
    return errores


def _validar_formatos_502(sesion: Session, datos: dict) -> None:
    errores: list[dict[str, str]] = []
    curp = str(datos.get("curp", "")).strip().upper()
    if curp and not re.fullmatch(r"[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d", curp):
        errores.append({"campo": "datos_502.curp", "mensaje": "Ingresa una CURP válida de 18 caracteres."})
    domicilio = datos.get("domicilio") or {}
    if not isinstance(domicilio, dict):
        domicilio = {}
    cp = str(datos.get("codigo_postal", domicilio.get("codigo_postal", ""))).strip()
    if cp and not re.fullmatch(r"\d{5}", cp):
        errores.append({"campo": "datos_502.codigo_postal", "mensaje": "El código postal debe tener 5 dígitos."})
    errores.extend(_validar_cp_e_identificacion(sesion, datos))
    for campo in ("telefono_fijo", "telefono_celular"):
        valor = str(datos.get(campo, "")).strip()
        if valor and not re.fullmatch(r"\d{10}", valor):
            errores.append({"campo": f"datos_502.{campo}", "mensaje": "Debe contener 10 dígitos."})
    correo = str(datos.get("correo_electronico", "")).strip()
    if correo and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
        errores.append({"campo": "datos_502.correo_electronico", "mensaje": "Ingresa un correo válido."})
    errores.extend(_validar_municipio_502(sesion, datos))
    _error_campos(errores, "Revisa los datos del Registro de Información.")


def _validar_cp_e_identificacion(sesion: Session, datos: dict) -> list[dict[str, str]]:
    """El CP debe existir en el catálogo SEPOMEX y la clave de elector debe tener su formato."""
    errores: list[dict[str, str]] = []
    cp = str(datos.get("codigo_postal", "")).strip()
    if re.fullmatch(r"\d{5}", cp) and catalogo.buscar_codigo_postal(sesion, cp) is None:
        errores.append({"campo": "datos_502.codigo_postal",
                        "mensaje": "El código postal no está en el catálogo de SEPOMEX."})
    folio = str(datos.get("folio_identificacion", "")).strip()
    tipo_id = datos.get("tipo_identificacion")
    if tipo_id == "CURP":  # la CURP no es una identificación oficial (2026-12-13): se acepta INE o pasaporte
        errores.append({"campo": "datos_502.tipo_identificacion",
                        "mensaje": "La CURP no es una identificación oficial: elige INE o pasaporte."})
    elif tipo_id == "Pasaporte" and folio and not re.fullmatch(r"[A-Za-z]\d{8}", folio):
        errores.append({"campo": "datos_502.folio_identificacion",
                        "mensaje": "Ingresa el número de pasaporte: una letra y 8 dígitos."})
    if datos.get("tipo_identificacion") == "INE" and folio and identidad.desde_clave_elector(folio) is None:
        errores.append({"campo": "datos_502.folio_identificacion",
                        "mensaje": "Ingresa la clave de elector de 18 caracteres como aparece en la credencial."})
    return errores


def _validar_municipio_502(sesion: Session, datos: dict) -> list[dict[str, str]]:
    """Con entidad Estado de México el municipio debe ser del catálogo (del proyecto o de SEPOMEX);
    en otra entidad es texto libre."""
    entidad = str(datos.get("entidad", "")).strip()
    municipio = str(datos.get("municipio", "")).strip()
    if entidad == ENTIDAD_PREDETERMINADA and municipio and sesion.scalar(
        select(Municipio.id).where(Municipio.nombre == municipio)
    ) is None and not catalogo.municipio_en_catalogo_cp(sesion, ENTIDAD_PREDETERMINADA, municipio):
        return [{"campo": "datos_502.municipio",
                 "mensaje": "Selecciona un municipio del catálogo del Estado de México."}]
    return []


def validar_502(sesion: Session, solicitud: Solicitud, *, marcar: bool = True) -> None:
    datos = solicitud.datos_502 or {}
    requeridos = (
        "primer_apellido", "segundo_apellido", "nombres", "fecha_nacimiento", "estado_civil",
        "grado_estudios", "tipo_identificacion", "folio_identificacion", "nacionalidad",
        "entidad_nacimiento", "curp", "telefono_celular", "correo_electronico",
        "calle", "numero_exterior", "colonia", "localidad", "municipio", "entidad",
        "codigo_postal",
    )
    errores = _exigir(datos, requeridos, "datos_502")
    if not solicitud.aviso_privacidad:
        errores.append({"campo": "aviso_privacidad", "mensaje": "Debes aceptar el aviso de privacidad."})
    if datos.get("curp") and not re.fullmatch(
        r"[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d", str(datos["curp"]).upper()
    ):
        errores.append({"campo": "datos_502.curp", "mensaje": "Ingresa una CURP válida de 18 caracteres."})
    if datos.get("codigo_postal") and not re.fullmatch(r"\d{5}", str(datos["codigo_postal"])):
        errores.append({"campo": "datos_502.codigo_postal", "mensaje": "El código postal debe tener 5 dígitos."})
    if datos.get("telefono_celular") and not re.fullmatch(r"\d{10}", str(datos["telefono_celular"])):
        errores.append({"campo": "datos_502.telefono_celular", "mensaje": "Debe contener 10 dígitos."})
    if datos.get("correo_electronico") and not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+", str(datos["correo_electronico"])
    ):
        errores.append({"campo": "datos_502.correo_electronico", "mensaje": "Ingresa un correo válido."})
    if datos.get("fecha_nacimiento"):
        try:
            datetime.strptime(str(datos["fecha_nacimiento"]), "%Y-%m-%d")
        except ValueError:
            errores.append({"campo": "datos_502.fecha_nacimiento",
                            "mensaje": "Usa el formato de fecha AAAA-MM-DD."})
    if datos.get("sexo") and datos["sexo"] not in {"H", "M"}:
        errores.append({"campo": "datos_502.curp", "mensaje": "No se pudo deducir el sexo: revisa la CURP."})
    if not datos.get("sexo") and not any(e["campo"] == "datos_502.curp" for e in errores):
        errores.append({"campo": "datos_502.curp", "mensaje": "No se pudo deducir el sexo: revisa la CURP."})
    errores.extend(_validar_cp_e_identificacion(sesion, datos))
    errores.extend(_validar_municipio_502(sesion, datos))
    _error_campos(errores, "Completa los campos obligatorios del Registro de Información.")
    if marcar:
        asegurar_catalogo(sesion)
        _marcar_502(sesion, solicitud.id)


def validar_paso(sesion: Session, solicitud: Solicitud, paso: int) -> None:
    if solicitud.estado != "borrador":
        raise Conflicto("La solicitud ya no se puede editar.")
    if paso == 1:
        validar_501(solicitud, sesion)
    elif paso == 2:
        validar_502(sesion, solicitud)
    elif paso in {3, 4}:
        requisitos = checklist(
            sesion, solicitud.id, solicitud.programa.clave,
            (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
        )
        grupos = {"identidad_representacion"} if paso == 3 else {"propiedad_modalidad", "programa"}
        # El FO-PB-502 (documento 3) se valida en el paso 2, no aquí: en el paso 3 ni se muestra.
        faltantes_paso = [
            item for item in requisitos
            if item["aplica"] and item["obligatorio"] and item["grupo"] in grupos and not item["entregado"]
            and item["clave"] != "registro_502"
        ]
        sin_respuesta = paso == 3 and (solicitud.datos_501 or {}).get("representante_legal") not in ("si", "no")
        _error_campos(
            ([{"campo": "datos_501.representante_legal",
               "mensaje": "Indica si tienes representante legal."}] if sin_respuesta else [])
            + [{"campo": f"documentos.{item['clave']}", "mensaje": f"Falta adjuntar: {item['nombre']}."}
               for item in faltantes_paso],
            "Completa los documentos obligatorios de este paso.",
        )
    elif paso == 5:
        validar_501(solicitud, sesion)
        validar_502(sesion, solicitud)
        pendientes = faltantes(
            sesion, solicitud.id, solicitud.programa.clave,
            (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
        )
        _error_campos(
            [{"campo": f"documentos.{item['clave']}", "mensaje": f"Falta adjuntar: {item['nombre']}."}
             for item in pendientes],
            "La solicitud tiene documentos obligatorios pendientes.",
        )
    else:
        raise DatosInvalidos("El paso solicitado no es válido.")


def _marcar_502(sesion: Session, solicitud_id: int) -> None:
    requisito = sesion.scalar(select(Requisito).where(Requisito.clave == "registro_502"))
    if requisito:
        documento = sesion.get(DocumentoSolicitud, (solicitud_id, requisito.id))
        if documento is None:
            documento = DocumentoSolicitud(solicitud_id=solicitud_id, requisito_id=requisito.id)
            sesion.add(documento)
        documento.entregado = True


def _exigir_documento_modificable(sesion: Session, solicitud: Solicitud, requisito: Requisito) -> None:
    """En borrador se puede todo. Con faltantes (HU-08) solo se reponen documentos que la
    Delegación no aceptó (✗) o que no se habían presentado."""
    if solicitud.estado == "borrador":
        return
    if solicitud.estado != "con_faltantes":
        raise Conflicto("Solo se pueden modificar documentos en borradores o con faltantes.")
    documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
    if documento is not None and documento.resultado == "cumple":
        raise Conflicto("Ese documento ya fue aceptado por la Delegación.")


def agregar_documento(sesion: Session, solicitud: Solicitud, requisito_clave: str,
                      nombre: str, contenido: bytes, usuario: Usuario) -> DocumentoSolicitud:
    requisito = sesion.scalar(select(Requisito).where(Requisito.clave == requisito_clave))
    if requisito is None:
        raise NoEncontrado("El requisito no existe.")
    _exigir_documento_modificable(sesion, solicitud, requisito)
    if requisito.clave == "registro_502":
        raise DatosInvalidos("El FO-PB-502 se completa en línea y no se adjunta.")
    estado = next((item for item in checklist(
        sesion, solicitud.id, solicitud.programa.clave,
        (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
    ) if item["clave"] == requisito_clave), None)
    if not estado or not estado["aplica"]:
        raise DatosInvalidos("Este documento no aplica al programa o tipo de persona seleccionado.")
    archivo = guardar_documento_solicitud(sesion, nombre, contenido)
    documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
    if documento is None:
        documento = DocumentoSolicitud(solicitud_id=solicitud.id, requisito_id=requisito.id)
        sesion.add(documento)
    documento.archivo_id = archivo.id
    documento.entregado = True
    documento.observacion = ""
    # Un documento nuevo (p. ej. al subsanar) vuelve a quedar pendiente de revisión.
    documento.resultado = None
    documento.revisado_por_id = None
    documento.revisado_en = None
    registrar(sesion, accion="documento_agregado", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=requisito_clave, usuario_id=usuario.id)
    return documento


def quitar_documento(sesion: Session, solicitud: Solicitud, requisito_clave: str,
                     usuario: Usuario) -> None:
    requisito = sesion.scalar(select(Requisito).where(Requisito.clave == requisito_clave))
    if requisito is None:
        raise NoEncontrado("El requisito no existe.")
    _exigir_documento_modificable(sesion, solicitud, requisito)
    if requisito.clave == "registro_502":
        raise DatosInvalidos("El FO-PB-502 se completa en línea y no se puede quitar.")
    documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
    if documento is None:
        raise NoEncontrado("El documento no existe.")
    documento.archivo_id = None
    documento.entregado = False
    documento.observacion = ""
    registrar(sesion, accion="documento_quitado", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=requisito_clave, usuario_id=usuario.id)


def enviar(sesion: Session, solicitud: Solicitud, usuario: Usuario) -> Solicitud:
    if solicitud.estado != "borrador":
        raise Conflicto("La solicitud ya fue enviada.")
    exigir_abierta_para_solicitar(sesion, solicitud.publicacion_id)
    validar_501(solicitud, sesion)
    validar_502(sesion, solicitud)
    pendientes = faltantes(
        sesion, solicitud.id, solicitud.programa.clave,
        (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
    )
    if pendientes:
        raise DatosInvalidos(
            "La solicitud tiene documentos obligatorios pendientes.",
            [{"campo": f"documentos.{item['clave']}",
              "mensaje": f"Falta adjuntar: {item['nombre']}."} for item in pendientes],
        )
    # La fecha de elaboración es el sello del sistema al enviar, no una captura de la persona.
    solicitud.datos_502 = estampar_502(solicitud, solicitud.datos_502 or {})
    solicitud.estado = "enviada"
    solicitud.enviada_en = datetime.now(ZONA)
    registrar(sesion, accion="solicitud_enviada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=solicitud.prefolio or "", usuario_id=usuario.id)
    generar_acuse(sesion, solicitud, usuario, tipo="envio")
    return solicitud


def listar_propias(sesion: Session, usuario: Usuario) -> list[Solicitud]:
    return list(sesion.scalars(select(Solicitud).where(Solicitud.solicitante_id == usuario.id)
                               .order_by(Solicitud.id.desc())))


def listar_para_recepcion(sesion: Session, usuario: Usuario) -> list[Solicitud]:
    consulta = select(Solicitud).where(Solicitud.estado.in_(("enviada", "con_faltantes", "recibida")))
    if usuario.region_id is not None:
        consulta = consulta.where(Solicitud.region_id == usuario.region_id)
    return list(sesion.scalars(consulta.order_by(Solicitud.id.desc())))


def _exigir_delegacion(solicitud: Solicitud, usuario: Usuario) -> None:
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")


def revisar_documento(sesion: Session, solicitud: Solicitud, usuario: Usuario, requisito_clave: str,
                      resultado: str, observacion: str = "") -> DocumentoSolicitud:
    """✓ Cumple / ✗ No cumple por documento. El ✗ exige observación (p. ej. «no es legible»)."""
    _exigir_delegacion(solicitud, usuario)
    if solicitud.estado not in {"enviada", "con_faltantes"}:
        raise Conflicto("Solo se pueden revisar documentos de solicitudes enviadas o con faltantes.")
    if resultado not in {"cumple", "no_cumple"}:
        raise DatosInvalidos("El resultado debe ser «cumple» o «no_cumple».")
    observacion = observacion.strip()
    if resultado == "no_cumple" and not observacion:
        raise DatosInvalidos("Indica la observación: por qué el documento no cumple.",
                             [{"campo": "observacion", "mensaje": "La observación es obligatoria."}])
    requisito = sesion.scalar(select(Requisito).where(Requisito.clave == requisito_clave))
    if requisito is None:
        raise NoEncontrado("El requisito no existe.")
    documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
    if documento is None or not documento.archivo_id:
        raise NoEncontrado("El documento no fue presentado.")
    documento.resultado = resultado
    documento.observacion = observacion if resultado == "no_cumple" else ""
    documento.revisado_por_id = usuario.id
    documento.revisado_en = datetime.now(ZONA)
    registrar(sesion, accion="documento_revisado", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=f"{requisito_clave}={resultado}", usuario_id=usuario.id)
    return documento


def documentos_a_revisar(sesion: Session, solicitud: Solicitud) -> list[dict]:
    """Documentos aplicables que la Delegación revisa (el FO-PB-502 se llena en línea)."""
    return [item for item in checklist(
        sesion, solicitud.id, solicitud.programa.clave,
        (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
    ) if item["aplica"] and item["clave"] != "registro_502"]


def pendientes_de_cumplir(sesion: Session, solicitud: Solicitud) -> list[dict]:
    """Bloquean el folio: obligatorios sin ✓ (incluye los faltantes) y cualquier documento con ✗."""
    return [item for item in documentos_a_revisar(sesion, solicitud)
            if item["resultado"] == "no_cumple"
            or (item["obligatorio"] and (not item["archivo_id"] or item["resultado"] != "cumple"))]


def recibir(sesion: Session, solicitud: Solicitud, usuario: Usuario, *,
            observacion: str = "") -> Solicitud:
    """Con todos los documentos obligatorios en ✓ genera folio, expediente y acuse de recepción.
    Si hay algún ✗ o falta uno, registra los documentos faltantes (sin folio ni acuse)."""
    _exigir_delegacion(solicitud, usuario)
    if solicitud.estado not in {"enviada", "con_faltantes"}:
        raise Conflicto("Solo se pueden revisar solicitudes enviadas o con faltantes.")
    asegurar_catalogo(sesion)
    pendientes = pendientes_de_cumplir(sesion, solicitud)
    recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    if recepcion is None:
        recepcion = Recepcion(solicitud_id=solicitud.id, receptor_id=usuario.id)
        sesion.add(recepcion)
    recepcion.receptor_id = usuario.id
    recepcion.observacion = observacion.strip()
    if pendientes:
        for item in pendientes:
            requisito = sesion.scalar(select(Requisito).where(Requisito.clave == item["clave"]))
            documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
            if documento is None:
                documento = DocumentoSolicitud(solicitud_id=solicitud.id, requisito_id=requisito.id)
                sesion.add(documento)
            documento.entregado = False
            if not documento.observacion:
                documento.observacion = "Documento faltante o pendiente de revisión."
        solicitud.estado = "con_faltantes"
        detalle = observacion.strip() or "La Delegación registró documentos faltantes."
        recepcion.observacion = detalle
        registrar(sesion, accion="solicitud_con_faltantes", recurso=f"solicitud:{solicitud.id}",
                  resultado="exitoso", detalle=detalle, usuario_id=usuario.id)
        return solicitud
    solicitud.estado = "recibida"
    solicitud.recibida_en = datetime.now(ZONA)
    folio = folios.crear_folio(sesion, solicitud)
    solicitud.monto_solicitado = apoyos.monto_para_solicitud(sesion, solicitud)
    expediente = _crear_expediente(sesion, solicitud, folio)
    if acuse_recepcion_activo():
        generar_acuse(sesion, solicitud, usuario, tipo="recepcion")
    _vincular_documentos_expediente(sesion, solicitud, expediente)
    from app.servicios.seguimiento import requerimientos  # import local: seguimiento importa a solicitudes
    requerimientos.minuta_de_faltantes(sesion, solicitud, expediente, usuario)
    registrar(sesion, accion="solicitud_recibida", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=folio.valor, usuario_id=usuario.id)
    # HU-09 (corrección del profesor): con el folio, la solicitud entra sola a la cola de visitas.
    from app.servicios.seguimiento import visitas  # import local: seguimiento importa a solicitudes
    visitas.asignar(sesion, solicitud, usuario)
    return solicitud


def _crear_expediente(sesion: Session, solicitud: Solicitud, folio: Folio) -> Expediente:
    """El expediente queda casado con la solicitud (mismo folio) y con la convocatoria."""
    expediente = sesion.scalar(select(Expediente).where(Expediente.solicitud_id == solicitud.id))
    if expediente is None:
        expediente = Expediente(folio=folio.valor, programa_id=solicitud.programa_id,
                                region_id=solicitud.region_id, solicitud_id=solicitud.id,
                                publicacion_id=solicitud.publicacion_id, estado="abierto",
                                tramite=f"Solicitud {solicitud.prefolio or solicitud.id}")
        sesion.add(expediente)
        sesion.flush()
        sesion.refresh(expediente)
    return expediente


def _agregar_a_expediente(sesion: Session, expediente: Expediente, archivo_id: int, origen: str,
                          tipo: str, etiqueta: str) -> None:
    if any(d.archivo_id == archivo_id for d in expediente.documentos):
        return
    expediente.documentos.append(ExpedienteDocumento(
        archivo_id=archivo_id, origen=origen, tipo=tipo, etiqueta=etiqueta))
    sesion.flush()


def _vincular_documentos_expediente(sesion: Session, solicitud: Solicitud, expediente: Expediente) -> None:
    for item in documentos_a_revisar(sesion, solicitud):
        if item["archivo_id"]:
            _agregar_a_expediente(sesion, expediente, item["archivo_id"], "presentado",
                                  item["clave"], item["nombre"])
    for tipo, etiqueta in (("envio", "Acuse de envío"), ("recepcion", "Acuse de recepción")):
        acuse = sesion.scalar(select(Acuse).where(Acuse.solicitud_id == solicitud.id, Acuse.tipo == tipo))
        if acuse is not None:
            _agregar_a_expediente(sesion, expediente, acuse.archivo_id, "generado",
                                  f"acuse_{tipo}", etiqueta)


def acuse_recepcion_activo() -> bool:
    """Interruptor del acuse de recepción (ACUSE_RECEPCION_ACTIVO). Desactivado, no se genera ni se
    muestra; los que ya existan se ocultan."""
    return obtener_configuracion().acuse_recepcion_activo


def generar_acuse(sesion: Session, solicitud: Solicitud, usuario: Usuario, tipo: str = "recepcion") -> Acuse:
    """Acuse de envío (con prefolio) o de recepción (con folio). Se genera una sola vez."""
    if tipo not in {"envio", "recepcion"}:
        raise DatosInvalidos("El tipo de acuse no es válido.")
    if tipo == "recepcion" and not acuse_recepcion_activo():
        raise Conflicto("El acuse de recepción está desactivado.")
    if tipo == "recepcion" and solicitud.estado != "recibida":
        raise Conflicto("Solo se puede generar acuse de recepción de una solicitud recibida.")
    if tipo == "envio" and solicitud.estado == "borrador":
        raise Conflicto("Solo se puede generar acuse de envío de una solicitud enviada.")
    existente = sesion.scalar(select(Acuse).where(Acuse.solicitud_id == solicitud.id, Acuse.tipo == tipo))
    if existente:
        return existente
    folio = folio_de(sesion, solicitud.id)
    if tipo == "recepcion" and folio is None:
        raise Conflicto("La solicitud todavía no tiene folio.")
    contenido = _pdf_acuse(sesion, solicitud, tipo, folio.valor if folio else None)
    referencia = folio.valor if tipo == "recepcion" else (solicitud.prefolio or str(solicitud.id))
    archivo = guardar_archivo(sesion, f"acuse-{tipo}-{referencia}.pdf", contenido)
    acuse = Acuse(solicitud_id=solicitud.id, tipo=tipo, archivo_id=archivo.id)
    sesion.add(acuse)
    sesion.flush()
    registrar(sesion, accion=f"acuse_{tipo}_generado", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", usuario_id=usuario.id)
    return acuse


def acuse_de(sesion: Session, solicitud_id: int, tipo: str = "recepcion") -> Acuse:
    if tipo == "recepcion" and not acuse_recepcion_activo():
        raise NoEncontrado("El acuse de recepción está desactivado.")
    acuse = sesion.scalar(select(Acuse).where(Acuse.solicitud_id == solicitud_id, Acuse.tipo == tipo))
    if acuse is None:
        raise NoEncontrado("El acuse todavía no está disponible.")
    return acuse


def _nombre_solicitante(solicitud: Solicitud) -> str:
    persona = solicitud.solicitante
    return " ".join(filter(None, [persona.nombre, persona.apellido_paterno, persona.apellido_materno]))


def _pdf_acuse(sesion: Session, solicitud: Solicitud, tipo: str, folio: str | None) -> bytes:
    datos = solicitud.datos_501 or {}
    if tipo == "envio":
        momento = solicitud.enviada_en or datetime.now(ZONA)
        lineas = [
            "PROBOSQUE - ACUSE DE ENVÍO",
            f"Prefolio: {solicitud.prefolio}    Fecha y hora de envío: "
            f"{momento.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}",
            f"Programa: {solicitud.programa.nombre}",
            f"Persona solicitante: {_nombre_solicitante(solicitud).strip()}",
            f"Predio: {datos.get('predio_nombre', 'No especificado')}",
            f"Municipio: {solicitud.municipio.nombre}",
            f"Delegación que atenderá la solicitud: {solicitud.region.nombre}",
            "Su solicitud fue enviada y está pendiente de revisión documental en la Delegación.",
            "Este acuse NO es el folio definitivo: el folio se asigna cuando la Delegación recibe la solicitud.",
            "El trámite es gratuito.",
        ]
        return construir_pdf(lineas, [(_nombre_solicitante(solicitud), "Persona solicitante")])
    documentos = [f"Documento {item['numero']}: {item['nombre']}"
                  for item in documentos_a_revisar(sesion, solicitud) if item["entregado"] or item["archivo_id"]]
    fecha = (solicitud.recibida_en or datetime.now(ZONA)).astimezone(ZONA).strftime("%d/%m/%Y %H:%M")
    lineas = [
        "PROBOSQUE - ACUSE DE RECEPCIÓN",
        f"Folio: {folio}    Prefolio: {solicitud.prefolio}    Fecha y hora: {fecha}",
        f"Programa: {solicitud.programa.nombre}",
        f"Persona solicitante: {_nombre_solicitante(solicitud).strip()}",
        f"Predio: {datos.get('predio_nombre', 'No especificado')}",
        f"Municipio: {solicitud.municipio.nombre}",
        f"Delegación: {solicitud.region.nombre}",
        "Documentos presentados:",
        *documentos,
        "El trámite es gratuito.",
        "La recepción no implica compromiso de otorgar el apoyo.",
    ]
    recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    receptor = sesion.get(Usuario, recepcion.receptor_id) if recepcion else None
    return construir_pdf(lineas, [
        (" ".join(filter(None, [receptor.nombre, receptor.apellido_paterno, receptor.apellido_materno]))
         if receptor else "", "Recibió · Delegación Regional Forestal"),
        (_nombre_solicitante(solicitud), "Persona solicitante")])
