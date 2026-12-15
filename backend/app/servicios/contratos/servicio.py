"""HU-17 y HU-18: contrato, revisión de la Unidad Jurídica, firma autógrafa digitalizada y vencimiento.

Flujo: borrador → en_revision → (observado ↔ en_revision) → liberado → firma_cargada → firmado.
Si se agota el plazo de firma (10 días hábiles desde la liberación) el contrato pasa a `vencido` y la
solicitud a `baja`; la sustitución con la lista de espera es HU-35.
"""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios import programas
from app.servicios.apoyos import calculo, ministraciones
from app.servicios.contratos import actividades as catalogo
from app.servicios.archivos.almacenamiento import guardar_archivo, guardar_pdf
from app.servicios.archivos.pdf_documento import Columna, DocumentoPdf
from app.servicios.autenticacion.modelos import Rol, Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.contratos.modelos import Contrato
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.plazos import dias_habiles_restantes, inhabiles, sumar_dias_habiles
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.sustituciones.modelos import Sustitucion
from app.servicios.solicitudes.resumen import (
    dinero, exigir_region, folio_de, nombre_de, obtener_solicitud, sumar_meses,
)

PLAZO_FIRMA_DIAS_HABILES = 10  # D13
MESES_VIGENCIA = 6  # ficticio, por confirmar con el área
# Plantilla de cláusula por programa: texto ficticio y constante.
PLANTILLA = {
    "capturando_carbono": "LA PERSONA BENEFICIARIA se obliga a establecer y mantener la plantación para captura de "
                          "carbono en la superficie indicada y a entregar el informe final con evidencias.",
    "plantaciones_sustentables": "LA PERSONA BENEFICIARIA se obliga a establecer la plantación forestal comercial en "
                                 "la superficie indicada y a mantenerla durante la vigencia del contrato.",
    "restauracion_hidrologico_forestal": "LA PERSONA BENEFICIARIA se obliga a ejecutar las obras y prácticas de "
                                         "restauración hidrológico-forestal en la superficie indicada.",
    "servicios_ambientales_hidrologicos": "LA PERSONA BENEFICIARIA se obliga a proteger, conservar y mantener la "
                                          "cobertura forestal de la superficie indicada.",
    "manejo_forestal_sustentable": "LA PERSONA BENEFICIARIA se obliga a destinar el apoyo a la elaboración del "
                                   "estudio técnico forestal de la modalidad aprobada.",
}


def obtener(sesion: Session, contrato_id: int) -> Contrato:
    contrato = sesion.get(Contrato, contrato_id)
    if contrato is None:
        raise NoEncontrado("El contrato no existe.")
    return contrato


def de_solicitud(sesion: Session, solicitud_id: int) -> Contrato | None:
    return sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))


def acuerdo_aprobado(sesion: Session, solicitud_id: int) -> AcuerdoComite | None:
    return sesion.scalar(select(AcuerdoComite).join(ActaComite, ActaComite.id == AcuerdoComite.acta_id).where(
        AcuerdoComite.solicitud_id == solicitud_id, AcuerdoComite.decision == "aprobada",
        ActaComite.estado == "emitida").order_by(AcuerdoComite.id.desc()))


def _exigir_estado(contrato: Contrato, *estados: str, accion: str) -> None:
    if contrato.estado not in estados:
        raise Conflicto(f"No se puede {accion}: el contrato está «{contrato.estado}».")


def crear(sesion: Session, solicitud_id: int, usuario: Usuario, actividades: list[str],
          otras: str = "") -> Contrato:
    """HU-17-CA-1: con la solicitud aprobada, el contrato se llena con superficie, actividades y monto aprobado."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado != "aprobada":
        raise Conflicto("Solo se elabora contrato para una solicitud aprobada por el comité.")
    if de_solicitud(sesion, solicitud_id) is not None:
        raise Conflicto("La solicitud ya tiene contrato.")
    # La sustituta (HU-35) sigue en `lista_espera` dentro del acta, que no se edita: su monto viene de la sustitución.
    sustitucion = sesion.scalar(select(Sustitucion).where(Sustitucion.sustituta_solicitud_id == solicitud_id))
    acuerdo = acuerdo_aprobado(sesion, solicitud_id)
    if sustitucion is not None:
        monto = sustitucion.monto_aprobado
    elif acuerdo is not None and acuerdo.monto_aprobado is not None:
        monto = acuerdo.monto_aprobado
    else:
        raise Conflicto("La solicitud no tiene un acuerdo de aprobación con monto.")
    superficie = calculo.superficie_apoyable(sesion, solicitud)
    contrato = Contrato(solicitud_id=solicitud_id, superficie_ha=superficie, monto_total=monto,
                        actividades=catalogo.texto_de(sesion, solicitud, actividades, otras),
                        elaborado_por_id=usuario.id)
    sesion.add(contrato)
    sesion.flush()
    _regenerar_pdf(sesion, contrato)  # borrador para la vista previa (mockup HU17)
    registrar(sesion, accion="contrato_creado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    return contrato


def editar(sesion: Session, contrato: Contrato, usuario: Usuario, actividades: list[str],
           otras: str = "") -> Contrato:
    _exigir_estado(contrato, "borrador", "observado", accion="editar")
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    exigir_abierta(sesion, solicitud)
    contrato.actividades = catalogo.texto_de(sesion, solicitud, actividades, otras)
    _regenerar_pdf(sesion, contrato)
    sesion.flush()
    return contrato


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre")
ORDINALES = ("PRIMERA", "SEGUNDA", "TERCERA", "CUARTA", "QUINTA", "SEXTA", "SÉPTIMA", "OCTAVA", "NOVENA", "DÉCIMA",
             "DÉCIMA PRIMERA", "DÉCIMA SEGUNDA")

# Obligaciones de la persona beneficiaria tomadas de las Reglas de Operación de Capturando Carbono 2026
# (numeral 8.1.7). Para PS y RHF se usan las comunes mientras el área no entregue su clausulado.
OBLIGACIONES_COMUNES = (
    "Acudir a las visitas de verificación o seguimiento a las que sea convocada por la Delegación Regional Forestal.",
    "Realizar las actividades comprometidas en la superficie aprobada, que fue verificada en campo, "
    "georreferenciada y aceptada como dato definitivo.",
    "Notificar por escrito, en un plazo no mayor a 15 días hábiles, los conflictos por límites, de representación, "
    "de posesión o litigios que se presenten en el predio, así como cualquier siniestro o afectación.",
    "No cambiar el uso del suelo ni la cobertura forestal del predio durante la vigencia de este contrato.",
    "Atender de forma oportuna los incendios forestales ocurridos en el predio, realizar la denuncia "
    "correspondiente y considerar la NOM-015-SEMARNAT/SAGARPA-2007.",
    "Utilizar los apoyos para los fines para los que fueron otorgados.",
    "Reintegrar de manera inmediata los recursos depositados de más o no aplicados, a la cuenta que indique la "
    "Dirección de Administración, Finanzas y de Gestión Documental de PROBOSQUE.",
    "Informar a la Delegación Regional Forestal el término de las actividades comprometidas.",
)
OBLIGACIONES_PROGRAMA = {
    "capturando_carbono": (
        "Conservar en buenas condiciones el predio mediante las actividades que permitan mantener o incrementar "
        "los almacenes de carbono, y mantener la vigilancia para asegurar la densidad arbórea.",
        "Participar, junto con el personal de PROBOSQUE, en el monitoreo de la captura de carbono.",
    ),
    "servicios_ambientales_hidrologicos": (
        "Conservar en buenas condiciones el predio mediante las actividades que permitan conservar o incrementar la "
        "cobertura forestal, registradas en el formato FO-PB-520-A, anexo a este contrato.",
        "Mantener la vigilancia para asegurar la densidad y cobertura arbórea que tiene el predio a la firma.",
        "Asistir a la capacitación gratuita y dar facilidades para la colecta de germoplasma forestal.",
    ),
    "manejo_forestal_sustentable": (
        "Levantar, con apoyo de un prestador de servicios forestales, el polígono del área por estudiar.",
        "Asistir a la formación en campo que se otorgue de forma gratuita.",
        "Presentar copia de la Bitácora para la autorización del Programa de Manejo del concepto aprobado o, en su "
        "caso, del resolutivo respectivo.",
    ),
}
DOCUMENTOS_PROGRAMA = {
    "capturando_carbono": "la propuesta de actividades que permitan mantener o incrementar los almacenes de "
                          "carbono (FO-PB-520-B) y el Informe Final de Actividades (FO-PB-509-A)",
    "servicios_ambientales_hidrologicos": "el Informe Final de Actividades, con la comprobación de gastos que "
                                          "corresponda",
}


def _fecha_larga(fecha: date) -> str:
    return f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def _pesos(valor) -> str:
    return f"${valor:,.2f}"


def _nombre_rol(sesion: Session, clave: str, region_id: int | None = None) -> str:
    """Titular (cuenta de prueba) del rol que firma el contrato."""
    consulta = select(Usuario).join(Rol, Rol.id == Usuario.rol_id).where(Rol.clave == clave).order_by(Usuario.id)
    cuentas = list(sesion.scalars(consulta))
    cuenta = next((u for u in cuentas if u.region_id == region_id), cuentas[0] if cuentas else None)
    return _nombre(cuenta)


def _nombre(cuenta: Usuario | None) -> str:
    return " ".join(filter(None, [cuenta.nombre, cuenta.apellido_paterno, cuenta.apellido_materno])) if cuenta else ""


def _pdf(sesion: Session, contrato: Contrato) -> bytes:
    """Contrato de Adhesión (así lo llaman las Reglas de Operación): proemio, declaraciones, datos del apoyo,
    cláusulas y firmas. El texto base sale de las Reglas de Operación de CC 2026; lo valida la Unidad Jurídica."""
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    programa = solicitud.programa
    clave = programa.clave
    datos = solicitud.datos_501 or {}
    folio = folio_de(sesion, solicitud.id)
    nombre = nombre_de(solicitud)
    predio = datos.get("predio_nombre") or "sin nombre registrado"
    localidad = datos.get("poblacion_localidad") or ""
    regimen = (datos.get("tipo_persona") or "propietaria o poseedora").replace("_", " ")
    municipio = solicitud.municipio.nombre
    region = solicitud.region.nombre
    acuerdo = acuerdo_aprobado(sesion, solicitud.id)
    acta = sesion.get(ActaComite, acuerdo.acta_id) if acuerdo else None
    anio = (solicitud.recibida_en.astimezone(ZONA).year if solicitud.recibida_en else fecha_hoy().year)

    pagos = ministraciones.repartir(contrato.monto_total, ministraciones.calendario(clave, contrato.superficie_ha))
    if len(pagos) == 1:
        forma_pago = f"Una sola ministración del 100 % ({_pesos(pagos[0][1])}), " \
                     f"{ministraciones.etiqueta_condicion(clave, pagos[0][2]).lower()}."
    else:
        forma_pago = " ".join(
            f"{'Primera' if n == 0 else 'Segunda'} ministración del {p:.0f} % ({_pesos(m)}), "
            f"{ministraciones.etiqueta_condicion(clave, c).lower()}." for n, (p, m, c) in enumerate(pagos))

    # Fecha del contrato: la de la firma en el portal o, mientras no se firme, el día en que se arma el PDF.
    firma = contrato.firma_aplicada_en.astimezone(ZONA) if contrato.firma_aplicada_en else None
    fecha_contrato = _fecha_larga(firma.date() if firma else fecha_hoy())
    doc = DocumentoPdf(vertical=True, margen=56,
                       pie=f"PROBOSQUE · Contrato de Adhesión · Folio {folio} · Texto base de las Reglas de "
                           "Operación, por validar con la Unidad Jurídica")
    doc.titulo("Protectora de Bosques del Estado de México", 10)
    doc.titulo(f"Contrato de Adhesión al Programa {programa.nombre} {anio}", 10)
    doc.parrafo(f"Folio {folio} · Fecha: {fecha_contrato}", 8, "derecha")
    doc.parrafo(
        "CONTRATO DE ADHESIÓN QUE CELEBRAN, POR UNA PARTE, LA PROTECTORA DE BOSQUES DEL ESTADO DE MÉXICO, EN LO "
        "SUCESIVO «PROBOSQUE», REPRESENTADA POR LA PERSONA TITULAR DE LA DIRECCIÓN DE RESTAURACIÓN Y FOMENTO "
        f"FORESTAL, Y POR LA OTRA, {nombre.upper()}, EN LO SUCESIVO «LA PERSONA BENEFICIARIA», AL TENOR DE LAS "
        "DECLARACIONES Y CLÁUSULAS SIGUIENTES:", 8)

    doc.encabezado("DECLARACIONES")
    doc.parrafo("I. Declara PROBOSQUE que es un organismo público descentralizado del Gobierno del Estado de México, "
                "con personalidad jurídica y patrimonio propios, y que opera el Programa conforme a sus Reglas de "
                "Operación vigentes, publicadas en el Periódico Oficial «Gaceta del Gobierno».", 8)
    aprobacion = (f"en el acuerdo {acta.numero_acuerdo} de la sesión del "
                  f"{_fecha_larga(acta.fecha_sesion)}" if acta and acta.fecha_sesion else "en sesión del Comité")
    doc.parrafo(f"II. Declara PROBOSQUE que el Comité del Programa aprobó la solicitud con folio {folio} "
                f"{aprobacion}, por un monto de {_pesos(contrato.monto_total)}.", 8)
    doc.parrafo(f"III. Declara LA PERSONA BENEFICIARIA que es {regimen} del predio «{predio}»"
                f"{', en ' + localidad if localidad else ''}, municipio de {municipio}, Estado de México; que "
                "conoce la Convocatoria y las Reglas de Operación del Programa y que es su voluntad adherirse a "
                "él en los términos de este contrato.", 8)

    doc.encabezado("DATOS DEL APOYO")
    doc.tabla([Columna("Concepto", 1.2), Columna("Dato", 2.6)], [
        ["Folio", folio], ["Programa", f"{programa.nombre} {anio}"], ["Delegación Regional Forestal", region],
        ["Predio", predio], ["Localidad y municipio", f"{localidad + ', ' if localidad else ''}{municipio}"],
        ["Régimen", regimen], ["Superficie apoyada", f"{contrato.superficie_ha:.4f} ha"],
        ["Monto total del apoyo", _pesos(contrato.monto_total)], ["Forma de pago", forma_pago],
        ["Vigencia", f"{MESES_VIGENCIA} meses a partir de la firma"],
    ])

    # RO SAH 8.1.7: su apoyo se entrega con cheque.
    medio_de_pago = ("Los pagos se hacen con cheque" if clave == programas.SAH else
                     "Los pagos se hacen por transferencia electrónica a la cuenta bancaria que registre LA PERSONA "
                     "BENEFICIARIA")
    doc.encabezado("CLÁUSULAS")
    obligaciones = OBLIGACIONES_PROGRAMA.get(clave, ()) + OBLIGACIONES_COMUNES
    documentos = DOCUMENTOS_PROGRAMA.get(clave, "el informe de actividades que determine PROBOSQUE")
    clausulas = [
        ("Objeto", f"{PLANTILLA.get(clave, '')} El apoyo es gratuito y lo cubre en su totalidad el Gobierno del "
                   f"Estado de México, a través de PROBOSQUE."),
        ("Monto y forma de pago", f"PROBOSQUE otorga a LA PERSONA BENEFICIARIA un apoyo de "
                                  f"{_pesos(contrato.monto_total)} por {contrato.superficie_ha:.4f} ha. {forma_pago} "
                                  f"{medio_de_pago}, de acuerdo con la disponibilidad de recursos del "
                                  "Programa."),
        ("Actividades comprometidas", f"LA PERSONA BENEFICIARIA se obliga a realizar: "
                                      f"{'; '.join(contrato.actividades.splitlines())}."),
        ("Obligaciones de la persona beneficiaria",
         obligaciones),
        ("Informe y verificación", f"LA PERSONA BENEFICIARIA entregará {documentos}, firmado por ella y por el "
                                   "personal comisionado por PROBOSQUE, sin exceder la vigencia de este contrato. "
                                   "PROBOSQUE podrá realizar visitas de campo para comprobar la ejecución."),
        ("Vigencia", f"Este contrato estará vigente durante {MESES_VIGENCIA} meses contados a partir de su firma."),
        ("Incumplimiento y sanciones",
         "Son causas de incumplimiento no realizar las actividades comprometidas, proporcionar información falsa, "
         "no informar los conflictos o litigios del predio, utilizar los apoyos para fines distintos o no cumplir "
         "este contrato. Según el caso, el Comité podrá suspender temporalmente el apoyo, dar de baja a LA PERSONA "
         "BENEFICIARIA e incluirla en el Listado de Personas Beneficiarias Incumplidas, y exigir el reintegro de "
         "las ministraciones recibidas, incluso cuando las actividades realizadas sean menores al 70 % de la "
         "superficie asignada."),
        ("Plazo para firmar", f"LA PERSONA BENEFICIARIA debe firmar este contrato dentro de los "
                              f"{PLAZO_FIRMA_DIAS_HABILES} días hábiles siguientes a la notificación"
                              + (f", a más tardar el {_fecha_larga(contrato.fecha_limite_firma)}"
                                 if contrato.fecha_limite_firma else "")
                              + "; de lo contrario, causará baja del Programa."),
        ("Datos personales", "Los datos personales recabados serán tratados en términos de la Ley de Protección de "
                             "Datos Personales en Posesión de Sujetos Obligados del Estado de México y Municipios."),
        ("Interpretación", "Lo no previsto en este contrato se resolverá conforme a la Convocatoria y las Reglas de "
                           "Operación del Programa, y lo que determine la Instancia Normativa."),
    ]
    if clave == programas.MFS:  # no hay informe ni verificación en campo: lo que se comprueba es el entregable
        clausulas[4] = ("Entregable", "LA PERSONA BENEFICIARIA presentará copia de la Bitácora de autorización o del "
                        "resolutivo de su modalidad, dentro de la vigencia de este contrato. La Delegación Regional "
                        "Forestal lo revisa y, al aceptarlo, procede el segundo pago.")
    for n, (titulo, texto) in enumerate(clausulas):
        doc.encabezado(f"{ORDINALES[n]}. {titulo.upper()}.")
        if isinstance(texto, tuple):
            doc.parrafo("LA PERSONA BENEFICIARIA se obliga a:", 8)
            for k, obligacion in enumerate(texto, start=1):
                doc.parrafo(f"{_romano(k)}. {obligacion}", 8)
        else:
            doc.parrafo(texto, 8)

    doc.parrafo(f"Leído que fue el presente contrato y enteradas las partes de su contenido y alcance, lo firman de "
                f"conformidad en {municipio}, Estado de México, a {fecha_contrato}.", 8)
    # Cada quien firma cuando interviene: PROBOSQUE al generarlo, Jurídico al revisarlo, la persona
    # beneficiaria al pulsar «Firmar» (la Delegación deja constancia al validar, en su minuta).
    elaboro = sesion.get(Usuario, contrato.elaborado_por_id) if contrato.elaborado_por_id else None
    revisado = contrato.estado in ("liberado", "firma_cargada", "firmado")
    doc.firmas([(_nombre(elaboro), "Por PROBOSQUE · Elaboró"),
                (nombre if firma else "", f"La persona beneficiaria{'' if firma else ' · ' + nombre}")])
    # La firma de Jurídico lleva la fecha en que aprobó (liberó) el contrato.
    aprobado = (f" · {contrato.liberado_en.astimezone(ZONA).strftime('%d/%m/%Y')}"
                if revisado and contrato.liberado_en else "")
    doc.firmas([(_nombre_rol(sesion, "unidad_juridica") if revisado else "", f"Revisión · Unidad Jurídica{aprobado}"),
                (_nombre_rol(sesion, "delegacion_regional", solicitud.region_id) if contrato.estado == "firmado" else "",
                 f"Testigo · Delegación Regional Forestal {region.removeprefix('Región ')}")])
    if firma:
        doc.parrafo(f"FIRMADO ELECTRÓNICAMENTE por {nombre} el {firma.strftime('%d/%m/%Y a las %H:%M:%S')} "
                    "(hora del centro de México), desde su cuenta en el portal.", 8)
    return doc.construir()


def _romano(numero: int) -> str:
    valores = ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))
    texto = ""
    for valor, letra in valores:
        while numero >= valor:
            texto += letra
            numero -= valor
    return texto


def _regenerar_pdf(sesion: Session, contrato: Contrato) -> None:
    folio = folio_de(sesion, contrato.solicitud_id)
    archivo = guardar_pdf(sesion, f"contrato-{folio}.pdf", _pdf(sesion, contrato))
    contrato.archivo_id = archivo.id


def enviar(sesion: Session, contrato: Contrato, usuario: Usuario) -> Contrato:
    _exigir_estado(contrato, "borrador", "observado", accion="enviar a revisión")
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    exigir_abierta(sesion, solicitud)
    if not contrato.actividades:
        raise DatosInvalidos("Marca las actividades del contrato.",
                             [{"campo": "actividades", "mensaje": "Las actividades son obligatorias."}])
    catalogo.exigir_minimos(sesion, solicitud, contrato.actividades)
    contrato.estado = "en_revision"
    _regenerar_pdf(sesion, contrato)
    registrar(sesion, accion="contrato_en_revision", recurso=f"solicitud:{contrato.solicitud_id}",
              resultado="exitoso", usuario_id=usuario.id)
    return contrato


def observar(sesion: Session, contrato: Contrato, usuario: Usuario, observaciones: str) -> Contrato:
    """HU-17-CA-2: si Jurídica observa, regresa a ajuste y no se libera."""
    _exigir_estado(contrato, "en_revision", accion="observar")
    if not (observaciones or "").strip():
        raise DatosInvalidos("Las observaciones son obligatorias.",
                             [{"campo": "observaciones", "mensaje": "Escribe las observaciones del contrato."}])
    contrato.estado = "observado"
    contrato.observaciones_juridico = observaciones.strip()
    registrar(sesion, accion="contrato_observado", recurso=f"solicitud:{contrato.solicitud_id}",
              resultado="exitoso", detalle=contrato.observaciones_juridico[:200], usuario_id=usuario.id)
    sesion.flush()
    return contrato


def liberar(sesion: Session, contrato: Contrato, usuario: Usuario, hoy: date | None = None) -> Contrato:
    """Libera para firma: arranca el plazo de 10 días hábiles y se avisa a la persona beneficiaria."""
    _exigir_estado(contrato, "en_revision", accion="liberar")
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    hoy = hoy or fecha_hoy()
    contrato.estado = "liberado"
    contrato.observaciones_juridico = ""
    contrato.liberado_en = datetime.now(ZONA)
    contrato.fecha_limite_firma = sumar_dias_habiles(hoy, PLAZO_FIRMA_DIAS_HABILES, inhabiles(sesion))
    _regenerar_pdf(sesion, contrato)
    folio = folio_de(sesion, solicitud.id)
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_liberado",
                  solicitud_id=solicitud.id, asunto=f"Su contrato de la solicitud {folio} está listo para firma",
                  cuerpo=(f"Folio {folio}: descargue el contrato, fírmelo y súbalo en PDF antes del "
                          f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')} ({PLAZO_FIRMA_DIAS_HABILES} días "
                          "hábiles). Si no lo hace en ese plazo, se dará de baja su apoyo."))
    registrar(sesion, accion="contrato_liberado", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return contrato


def subir_firmado(sesion: Session, contrato: Contrato, usuario: Usuario, nombre: str, contenido: bytes,
                  hoy: date | None = None) -> Contrato:
    """Solo la dueña, con el contrato liberado y dentro del plazo (HU-18-CA-4)."""
    solicitud = solicitudes.exigir_propietario(sesion, contrato.solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    _exigir_estado(contrato, "liberado", accion="subir el contrato firmado")
    if (hoy or fecha_hoy()) > contrato.fecha_limite_firma:
        raise Conflicto("El plazo para firmar el contrato ya venció.")
    archivo = guardar_pdf(sesion, nombre or "contrato-firmado.pdf", contenido)
    contrato.archivo_firmado_id = archivo.id
    contrato.motivo_rechazo_firma = ""
    contrato.estado = "firma_cargada"
    registrar(sesion, accion="contrato_firma_cargada", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return contrato


def firmar(sesion: Session, contrato: Contrato, usuario: Usuario, hoy: date | None = None) -> Contrato:
    """La persona beneficiaria pulsa «Firmar»: el sistema incrusta su nombre completo, la fecha y la hora en el PDF
    (sin descargar ni volver a subir nada) y el contrato queda como firma cargada para que la Delegación la valide."""
    solicitud = solicitudes.exigir_propietario(sesion, contrato.solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    _exigir_estado(contrato, "liberado", accion="firmar el contrato")
    if (hoy or fecha_hoy()) > contrato.fecha_limite_firma:
        raise Conflicto("El plazo para firmar el contrato ya venció.")
    contrato.firma_aplicada_en = datetime.now(ZONA)
    folio = folio_de(sesion, solicitud.id)
    archivo = guardar_pdf(sesion, f"contrato-firmado-{folio}.pdf", _pdf(sesion, contrato))
    contrato.archivo_firmado_id = archivo.id
    contrato.motivo_rechazo_firma = ""
    contrato.estado = "firma_cargada"
    registrar(sesion, accion="contrato_firmado_en_portal", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return contrato


def validar_firma(sesion: Session, contrato: Contrato, usuario: Usuario, aceptar: bool, motivo: str = "",
                  hoy: date | None = None) -> Contrato:
    """La Delegación acepta (solicitud `contratada`) o rechaza con motivo (vuelve a `liberado`)."""
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    exigir_region(usuario, solicitud)
    exigir_abierta(sesion, solicitud)
    _exigir_estado(contrato, "firma_cargada", accion="validar la firma")
    folio = folio_de(sesion, solicitud.id)
    if aceptar:
        hoy = hoy or fecha_hoy()
        contrato.estado = "firmado"
        contrato.firmado_en = datetime.now(ZONA)
        contrato.fecha_fin = sumar_meses(hoy, MESES_VIGENCIA)
        contrato.motivo_rechazo_firma = ""
        solicitud.estado = "contratada"
        if contrato.firma_aplicada_en:  # firmado en el portal: se agrega la firma de la Delegación como testigo
            contrato.archivo_firmado_id = guardar_pdf(
                sesion, f"contrato-firmado-{folio}.pdf", _pdf(sesion, contrato)).id
        expediente = exp.de_solicitud(sesion, solicitud)
        exp.agregar_documento(sesion, expediente, contrato.archivo_firmado_id, "contrato_firmado",
                              "Contrato firmado")
        exp.minuta_de_paso(sesion, expediente, "Validación del contrato firmado", "contrato", [
            "Resultado: firma ACEPTADA.", f"Monto del contrato: ${contrato.monto_total}.",
            f"Liberado para firma: {contrato.liberado_en.astimezone(ZONA).strftime('%d/%m/%Y') if contrato.liberado_en else 'sin dato'}. "
            f"Validado: {contrato.firmado_en.astimezone(ZONA).strftime('%d/%m/%Y')}.",
            f"Vigencia hasta el {contrato.fecha_fin.strftime('%d/%m/%Y')}."],
            " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])),
            documentos=["Contrato firmado"])
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_firmado",
                      solicitud_id=solicitud.id, asunto=f"Su contrato de la solicitud {folio} quedó firmado",
                      cuerpo=f"Folio {folio}: la Delegación validó su contrato firmado. Vigencia hasta el "
                             f"{contrato.fecha_fin.strftime('%d/%m/%Y')}.")
        detalle = "firmado"
    else:
        if not (motivo or "").strip():
            raise DatosInvalidos("El motivo del rechazo es obligatorio.",
                                 [{"campo": "motivo", "mensaje": "Escribe por qué se rechaza el contrato firmado."}])
        contrato.estado = "liberado"
        contrato.motivo_rechazo_firma = motivo.strip()
        contrato.archivo_firmado_id = None
        exp.minuta_de_paso(sesion, exp.de_solicitud(sesion, solicitud), "Rechazo del contrato firmado",
                           "rechazo_firma", [f"Motivo: {contrato.motivo_rechazo_firma}",
                           f"Debe firmarse de nuevo antes del {contrato.fecha_limite_firma.strftime('%d/%m/%Y')}."],
                           " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno,
                                                  usuario.apellido_materno])))
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="firma_rechazada",
                      solicitud_id=solicitud.id, asunto=f"Su contrato firmado de la solicitud {folio} fue rechazado",
                      cuerpo=f"Motivo: {contrato.motivo_rechazo_firma}. Suba el contrato firmado de nuevo antes del "
                             f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')}.")
        detalle = "rechazada"
    registrar(sesion, accion="contrato_firma_validada", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=detalle, usuario_id=usuario.id)
    sesion.flush()
    return contrato


def vencer(sesion: Session, hoy: date | None = None, region_id: int | None = None) -> list[Solicitud]:
    """HU-18-CA-2: contratos liberados o con firma cargada y plazo vencido → `vencido`; solicitud → `baja`."""
    hoy = hoy or fecha_hoy()
    afectadas = []
    consulta = select(Contrato).where(Contrato.estado.in_(("liberado", "firma_cargada")),
                                      Contrato.fecha_limite_firma < hoy)
    for contrato in sesion.scalars(consulta):
        solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
        if region_id is not None and solicitud.region_id != region_id:
            continue
        contrato.estado = "vencido"
        solicitud.estado = "baja"
        folio = folio_de(sesion, solicitud.id)
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_vencido",
                      solicitud_id=solicitud.id, asunto=f"Su solicitud {folio} causó baja",
                      cuerpo=f"Folio {folio}: venció el plazo para firmar el contrato "
                             f"({contrato.fecha_limite_firma.strftime('%d/%m/%Y')}) y se dio de baja.")
        registrar(sesion, accion="contrato_vencido", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
                  detalle="baja")
        exp.minuta_de_paso(sesion, exp.de_solicitud(sesion, solicitud), "Baja por no firmar el contrato",
                           "baja_contrato", ["Venció el plazo de firma: "
                           f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')}. La solicitud causa baja."],
                           "Sistema (automático)", firmar=False)
        afectadas.append(solicitud)
    sesion.flush()
    return afectadas


def a_dict(sesion: Session, contrato: Contrato) -> dict:
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    dias = None
    if contrato.estado == "liberado" and contrato.fecha_limite_firma:
        dias = dias_habiles_restantes(fecha_hoy(), contrato.fecha_limite_firma, inhabiles(sesion))
    return {
        "id": contrato.id, "solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
        "programa": solicitud.programa.nombre, "programa_clave": solicitud.programa.clave,
        "nombre": nombre_de(solicitud), "estado": contrato.estado, "tipo": contrato.tipo,
        "estado_solicitud": solicitud.estado, "delegacion": solicitud.region.nombre,
        "superficie_ha": str(contrato.superficie_ha), "monto_total": dinero(contrato.monto_total),
        "actividades": contrato.actividades,
        "actividades_opciones": catalogo.opciones(sesion, solicitud, contrato.actividades),
        "actividades_otras": catalogo.otras_de(sesion, solicitud, contrato.actividades),
        "observaciones_juridico": contrato.observaciones_juridico,
        "firma_aplicada_en": contrato.firma_aplicada_en, "liberado_en": contrato.liberado_en, "fecha_limite_firma": contrato.fecha_limite_firma,
        "dias_habiles_restantes": dias, "firmado_en": contrato.firmado_en, "fecha_fin": contrato.fecha_fin,
        "motivo_rechazo_firma": contrato.motivo_rechazo_firma,
        "tiene_archivo": bool(contrato.archivo_id), "tiene_firmado": bool(contrato.archivo_firmado_id),
        # Cambia con cada PDF nuevo: la pantalla lo pone en la ruta para que el visor no muestre el anterior.
        "archivo_id": contrato.archivo_id, "archivo_firmado_id": contrato.archivo_firmado_id,
    }


def bandeja(sesion: Session, usuario: Usuario) -> dict:
    """Contratos y, para la Dirección, solicitudes aprobadas que todavía no tienen contrato."""
    filtro_region = usuario.region_id
    contratos = [c for c in sesion.scalars(select(Contrato).order_by(Contrato.id.desc()))
                 if filtro_region is None or obtener_solicitud(sesion, c.solicitud_id).region_id == filtro_region]
    con_contrato = {c.solicitud_id for c in contratos}
    pendientes = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.estado == "aprobada").order_by(Solicitud.id)):
        if solicitud.id in con_contrato or (filtro_region is not None and solicitud.region_id != filtro_region):
            continue
        pendientes.append({"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                           "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud)})
    return {"contratos": [a_dict(sesion, c) for c in contratos], "sin_contrato": pendientes}
