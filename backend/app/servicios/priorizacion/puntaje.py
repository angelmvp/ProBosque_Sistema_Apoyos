"""HU-13: puntaje de una solicitud factible. Una tabla de 100 pts para CC, PS y RHF (D3) y la de sus Reglas
de Operación para SAH. MFS usa por ahora la general: sus criterios propios están pendientes.

Los valores son constantes del código ("valores de referencia"), no una tabla de la base: salen de
documentos normativos que cambian poco. Cada criterio da todos sus puntos o ninguno, salvo la superficie.
Sin evidencia, el criterio da 0 (HU-13-CA-2).
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto
from app.nucleo.tiempo import ZONA
from app.servicios import programas
from app.servicios.apoyos import calculo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.cierre import padron
from app.servicios.bitacora.servicio import registrar
from app.servicios.juridico.modelos import DictamenJuridico
from app.servicios.priorizacion.modelos import Priorizacion, Puntaje
from app.servicios.requisitos.servicio import NINGUNO
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes.modelos import Solicitud

GRUPO_INDIGENA = "Pueblos y comunidades indígenas"
NOTA_REFERENCIA = ("Valores de referencia: la tabla de puntaje sale de documentos normativos y está por "
                   "confirmar con el área.")
# (clave, criterio, máximo)
CRITERIOS = (
    ("superficie", "Hectáreas totales declaradas", 20),
    ("zona_prioritaria", "Zona prioritaria: alto potencial, parte alta de cuenca u origen de manantial", 25),
    ("sin_sobreposicion", "Sin sobreposición con otros apoyos", 15),
    ("sin_sancion_profepa", "Sin sanción PROFEPA", 15),
    ("comunidad_indigena", "Pueblos y comunidades indígenas", 10),
    ("grupo_vulnerable", "Grupo prioritario o vulnerable", 10),
    ("primera_vez", "Primera vez: sin apoyo previo", 5),
)
MAXIMO = sum(m for _, _, m in CRITERIOS)  # 100


def puntos_superficie(hectareas: Decimal | None) -> int:
    """<1 → 5; 1 a <5 → 10; 5 a <20 → 15; ≥20 → 20. Sin superficie declarada, 0."""
    if hectareas is None or hectareas <= 0:
        return 0
    if hectareas < 1:
        return 5
    if hectareas < 5:
        return 10
    if hectareas < 20:
        return 15
    return 20


def _hectareas_declaradas(solicitud: Solicitud) -> Decimal | None:
    try:
        return Decimal(str((solicitud.datos_501 or {}).get("superficie_total", "")).replace(",", ".").strip())
    except InvalidOperation:
        return None


def _grupos(solicitud: Solicitud) -> list[str]:
    grupos = (solicitud.datos_501 or {}).get("grupos")
    return [g for g in grupos if isinstance(g, str)] if isinstance(grupos, list) else []


def obtener(sesion: Session, solicitud_id: int) -> Puntaje | None:
    return sesion.scalar(select(Puntaje).where(Puntaje.solicitud_id == solicitud_id))


def desglose(sesion: Session, solicitud: Solicitud) -> list[dict]:
    """Criterios con sus puntos y el dato de origen. Es determinista: mismos datos, mismo resultado."""
    tecnico = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud.id))
    criterios = tecnico.criterios if tecnico is not None and tecnico.estado == "emitido" else {}
    if solicitud.programa.clave == programas.SAH:
        return _desglose_sah(sesion, solicitud, criterios)
    previo = padron.apoyo_previo(sesion, solicitud)
    juridico = sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == solicitud.id))
    juridico_emitido = juridico is not None and juridico.estado == "emitido"
    grupos = _grupos(solicitud)
    hectareas = _hectareas_declaradas(solicitud)
    es_indigena = GRUPO_INDIGENA in grupos
    es_vulnerable = any(g not in (NINGUNO, GRUPO_INDIGENA) for g in grupos)
    cumple = {
        "zona_prioritaria": (bool(criterios.get("zona_prioritaria")), "Dictamen técnico"),
        "sin_sobreposicion": (bool(criterios.get("sin_sobreposicion")), "Dictamen técnico"),
        # Quien ya fue beneficiaria no suma «primera vez», aunque el técnico lo haya marcado.
        "primera_vez": (bool(criterios.get("primera_vez")) and not previo, "Dictamen técnico y padrón"),
        "sin_sancion_profepa": (juridico_emitido and not juridico.sancion_profepa, "Dictamen jurídico"),
        "comunidad_indigena": (es_indigena, "Solicitud (FO-PB-501, grupos prioritarios)"),
        "grupo_vulnerable": (es_vulnerable, "Solicitud (FO-PB-501, grupos prioritarios)"),
    }
    filas = []
    for clave, criterio, maximo in CRITERIOS:
        if clave == "superficie":
            puntos = puntos_superficie(hectareas)
            dato = f"{hectareas} ha declaradas" if hectareas is not None else "Sin superficie declarada"
            origen = "Solicitud (FO-PB-501)"
        else:
            ok, origen = cumple[clave]
            puntos = maximo if ok else 0
            dato = "Sí" if ok else "No"
            if clave == "primera_vez" and previo:
                dato = f"No: {previo}"
        filas.append({"clave": clave, "criterio": criterio, "puntos": puntos, "maximo": maximo,
                      "origen": origen, "dato": dato})
    return filas


def _desglose_sah(sesion: Session, solicitud: Solicitud, criterios: dict) -> list[dict]:
    """RO SAH 8.1.1.1. Sin captura del dictaminador, el criterio da 0."""
    capturado = dict(criterios.get("sah") or {})
    previo = padron.apoyo_previo(sesion, solicitud)
    if previo:  # el padrón manda sobre lo que capture el técnico
        capturado["apoyo_anterior"] = "si"
    filas = []
    for clave, criterio, opciones in programas.CRITERIOS_SAH:
        elegida = next((o for o in opciones if o[0] == capturado.get(clave)), None)
        origen = "Dictamen técnico y padrón" if clave == "apoyo_anterior" and previo else "Dictamen técnico"
        filas.append({"clave": clave, "criterio": criterio, "puntos": elegida[2] if elegida else 0,
                      "maximo": max(o[2] for o in opciones), "origen": origen,
                      "dato": elegida[1] if elegida else "Sin dato"})
    grupos = _grupos(solicitud)
    vulnerable = (GRUPO_INDIGENA in grupos or "Mujeres" in grupos
                  or (solicitud.datos_502 or {}).get("sexo") == "M")
    for clave, criterio, cumple, puntos, origen in (
        ("vulnerable", "Situación de vulnerabilidad (indígena o mujer)", vulnerable,
         programas.PUNTOS_VULNERABLE, "Solicitud"),
        ("certificado", "Certificado de buen manejo forestal", calculo.certificado_validado(sesion, solicitud.id),
         programas.PUNTOS_CERTIFICADO, "Documentos validados"),
    ):
        filas.append({"clave": clave, "criterio": criterio, "puntos": puntos[0 if cumple else 1],
                      "maximo": puntos[0], "origen": origen, "dato": "Sí" if cumple else "No"})
    return filas


def _exigir_calculable(sesion: Session, solicitud: Solicitud) -> Puntaje | None:
    if solicitud.estado != "factible":
        raise Conflicto("Solo se calcula el puntaje de una solicitud factible (con dictamen jurídico procedente).")
    puntaje = obtener(sesion, solicitud.id)
    if puntaje is not None and puntaje.congelado:
        raise Conflicto("El puntaje quedó congelado al enviar la propuesta al comité.")
    if solicitud.publicacion_id:
        priorizacion = sesion.scalar(select(Priorizacion).where(
            Priorizacion.publicacion_id == solicitud.publicacion_id))
        if priorizacion is not None and priorizacion.estado != "propuesta":
            raise Conflicto("La propuesta de la convocatoria ya se envió al comité: el puntaje no se recalcula.")
    return puntaje


def calcular(sesion: Session, solicitud: Solicitud, usuario: Usuario | None) -> Puntaje:
    """Calcula (o recalcula) el puntaje vigente. Uno por solicitud."""
    puntaje = _exigir_calculable(sesion, solicitud)
    detalle = desglose(sesion, solicitud)
    if puntaje is None:
        puntaje = Puntaje(solicitud_id=solicitud.id, total=0, detalle=[])
        sesion.add(puntaje)
    puntaje.detalle = detalle
    puntaje.total = min(MAXIMO, sum(f["puntos"] for f in detalle))
    puntaje.calculado_en = datetime.now(ZONA)
    puntaje.calculado_por_id = usuario.id if usuario else None
    sesion.flush()
    registrar(sesion, accion="puntaje_calculado", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=str(puntaje.total), usuario_id=usuario.id if usuario else None)
    return puntaje


def a_dict(puntaje: Puntaje) -> dict:
    return {"solicitud_id": puntaje.solicitud_id, "total": puntaje.total, "maximo": MAXIMO,
            "detalle": puntaje.detalle, "congelado": puntaje.congelado, "calculado_en": puntaje.calculado_en,
            "valores_de_referencia": True, "nota": NOTA_REFERENCIA}
