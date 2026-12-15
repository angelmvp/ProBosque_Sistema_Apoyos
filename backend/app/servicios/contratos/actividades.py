"""Actividades del contrato (HU-17), que se marcan de una lista.

Salen de las Reglas de Operación 2026 de cada programa. Las de `PROPUESTA` son del equipo: las reglas no las
enumeran (Capturando Carbono las remite al formato FO-PB-520-B, que no tenemos) y falta que PROBOSQUE las
confirme.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import DatosInvalidos
from app.servicios.requisitos.modelos import ConceptoSuperficie, SuperficieSolicitud
from app.servicios.requisitos.servicio import CONCEPTOS_CON_ANIO
from app.servicios.solicitudes.modelos import Solicitud

TEXTOS = {
    "vigilancia_densidad": "Vigilancia para asegurar la conservación de la densidad arbórea",
    "monitoreo_carbono": "Monitoreo de la captura de carbono junto con personal de PROBOSQUE",
    "plantacion": "Establecimiento de la plantación, con la planta distribuida en el 100 % de la superficie",
    "preparacion_terreno": "Preparación del terreno antes de plantar",
    "preparacion_sitio": "Preparación del sitio para la reforestación de la segunda etapa",
    "reforestacion": "Reforestación",
    "replante": "Replante",
    "reposicion": "Reposición de la planta muerta",
    "obras_suelo_agua": "Obras de conservación de suelos y captación de agua",
    "rehabilitar_obras": "Rehabilitación o mantenimiento de obras de conservación de suelos y captación de agua",
    "proteccion_forestal": "Acciones de protección forestal",
    "acomodo_material": "Acomodo de material vegetal muerto",
    "cajeteo": "Cajeteo",
    "deshierbe": "Deshierbe",
    "plagas": "Combate de plagas y enfermedades",
    "fertilizacion": "Fertilización",
    "podas": "Podas",
    "hidrogel": "Aplicación de hidrogel",
    "riegos": "Riegos de auxilio",
    "vigilancia": "Vigilancia",
    "brechas": "Brechas cortafuego",
    "cercado": "Cercado",
    "terrazas": "Terrazas individuales",
    "zanjas_bordo": "Zanjas bordo",
    "zanjas_trinchera": "Zanjas trinchera",
    "vigilancia_cobertura": "Vigilancia para asegurar la conservación de la densidad y cobertura arbórea",
    "incendios": "Prevención y atención de incendios forestales",
    "estudio_tecnico": "Elaboración del estudio técnico de la modalidad aprobada",
    "anexo_ptrfi": "Cumplir con el anexo del proyecto PTRFI",
    "entregable_mfs": "Entrega de la bitácora de autorización o del resolutivo",
}


def _grupo(titulo: str, obligatorias: tuple = (), opciones: tuple = (), minimo: int = 0) -> dict:
    return {"titulo": titulo, "obligatorias": obligatorias, "opciones": opciones, "minimo": minimo}


CAPTURA = _grupo("Capturando Carbono · Reglas de Operación 8.1.7", ("vigilancia_densidad", "monitoreo_carbono"))
CAPTURA_PROPUESTA = _grupo(
    "Para mantener o incrementar los almacenes de carbono",
    opciones=("reposicion", "cajeteo", "deshierbe", "podas", "plagas", "brechas", "cercado"), minimo=1)
PS_PLANTACION = _grupo("Plantación forestal comercial", ("plantacion",),
                       ("preparacion_terreno", "brechas", "cercado"))
PS_CUIDADO = _grupo("Cuidado de la plantación",
                    opciones=("cajeteo", "deshierbe", "plagas", "fertilizacion", "podas", "riegos", "vigilancia"))
PS_MANTENIMIENTO = _grupo("Mantenimiento de plantaciones", ("reposicion",),
                          ("cajeteo", "deshierbe", "plagas", "fertilizacion", "podas", "hidrogel", "riegos",
                           "vigilancia"), 2)
PS_PROTECCION = _grupo("Trabajos de protección (opcionales)", opciones=("brechas", "cercado"))
PS_NAVIDENA = _grupo("Mantenimiento de plantaciones navideñas", ("reposicion",))
RHF_UNO = _grupo("Restauración Forestal Integral, modalidad uno (según el PTRFI)", ("preparacion_sitio", "anexo_ptrfi"),
                 ("obras_suelo_agua", "zanjas_bordo", "zanjas_trinchera", "terrazas", "acomodo_material"), 1)
RHF_DOS = _grupo("Restauración Forestal Integral, modalidad dos", ("reforestacion", "anexo_ptrfi"),
                 ("rehabilitar_obras", "proteccion_forestal", "brechas", "cercado", "vigilancia"), 2)
RHF_AGUA = _grupo("Bosques de Agua", ("reforestacion", "anexo_ptrfi"),
                  ("acomodo_material", "cajeteo", "deshierbe", "terrazas", "zanjas_bordo", "zanjas_trinchera"), 1)
RHF_PRESERVACION = _grupo("Preservación de reforestaciones establecidas", ("replante",),
                          ("cajeteo", "deshierbe", "brechas", "cercado", "podas", "riegos", "vigilancia", "terrazas",
                           "zanjas_bordo", "zanjas_trinchera"), 2)

SAH_GRUPO = _grupo("Pago por Servicios Ambientales Hidrológicos · Reglas de Operación 8.1.7",
                   ("vigilancia_cobertura",))
# Las actividades se registran en el formato FO-PB-520-A, que no tenemos: falta que PROBOSQUE las confirme.
SAH_PROPUESTA = _grupo("Protección, conservación y mantenimiento",
                       opciones=("brechas", "plagas", "incendios", "cercado", "obras_suelo_agua", "reforestacion"),
                       minimo=1)
MFS_ETF = _grupo("Estudios Técnicos Forestales · Reglas de Operación 8.1.7", ("estudio_tecnico", "entregable_mfs"))

POR_PROGRAMA = {
    "servicios_ambientales_hidrologicos": (SAH_GRUPO, SAH_PROPUESTA),
    "manejo_forestal_sustentable": (MFS_ETF,),
    "capturando_carbono": (CAPTURA, CAPTURA_PROPUESTA),
    "plantaciones_sustentables": (PS_PLANTACION, PS_CUIDADO),
    "restauracion_hidrologico_forestal": (RHF_DOS,),
}
RHF_POR_CONCEPTO = {"rhf_modalidad_uno": RHF_UNO, "rhf_modalidad_dos": RHF_DOS, "rhf_bosques_agua": RHF_AGUA}


def _grupos(sesion: Session, solicitud: Solicitud) -> tuple:
    programa = solicitud.programa.clave
    claves = {clave for clave, ha in sesion.execute(
        select(ConceptoSuperficie.clave, SuperficieSolicitud.hectareas)
        .join(SuperficieSolicitud, SuperficieSolicitud.concepto_id == ConceptoSuperficie.id)
        .where(SuperficieSolicitud.solicitud_id == solicitud.id)) if ha and ha > 0}
    # Las filas por año son antecedentes cuando hay superficie nueva; solas, son lo que se pide apoyar.
    nuevos = claves - set(CONCEPTOS_CON_ANIO)
    if programa == "restauracion_hidrologico_forestal":
        grupos = tuple(g for clave, g in RHF_POR_CONCEPTO.items() if clave in nuevos)
        if not grupos and claves:
            grupos = (RHF_PRESERVACION,)
    elif programa == "plantaciones_sustentables":
        grupos = (PS_PLANTACION, PS_CUIDADO) if nuevos - {"ps_mantenimiento_navidena"} else ()
        if "ps_mantenimiento_navidena" in nuevos:
            grupos += (PS_NAVIDENA,)
        if not grupos and claves:
            grupos = (PS_MANTENIMIENTO, PS_PROTECCION)
    else:
        grupos = ()
    return grupos or POR_PROGRAMA.get(programa, ())


def opciones(sesion: Session, solicitud: Solicitud, guardadas: str) -> list[dict]:
    """Lista para la pantalla; las obligatorias salen siempre marcadas."""
    marcadas = set((guardadas or "").splitlines())
    return [{
        "titulo": g["titulo"], "minimo": g["minimo"],
        "actividades": [{"clave": c, "texto": TEXTOS[c], "obligatoria": c in g["obligatorias"],
                         "marcada": c in g["obligatorias"] or TEXTOS[c] in marcadas}
                        for c in g["obligatorias"] + g["opciones"]],
    } for g in _grupos(sesion, solicitud)]


def otras_de(sesion: Session, solicitud: Solicitud, guardadas: str) -> str:
    """Lo escrito a mano: los renglones guardados que no son de la lista de esta solicitud."""
    de_lista = {TEXTOS[c] for g in _grupos(sesion, solicitud) for c in g["obligatorias"] + g["opciones"]}
    return "\n".join(r for r in (guardadas or "").splitlines() if r not in de_lista)


def texto_de(sesion: Session, solicitud: Solicitud, claves: list[str], otras: str = "") -> str:
    """Un renglón por actividad marcada, en el orden de la lista; las obligatorias entran siempre.
    Al final van las «otras actividades», una por renglón; no cuentan para el mínimo de las reglas."""
    grupos = _grupos(sesion, solicitud)
    validas = [c for g in grupos for c in g["obligatorias"] + g["opciones"]]
    if set(claves) - set(validas):
        raise DatosInvalidos("Hay actividades que no corresponden a este programa o concepto.",
                             [{"campo": "actividades", "mensaje": "Márcalas de la lista."}])
    elegidas = set(claves).union(*(g["obligatorias"] for g in grupos))
    # Sin punto final: el contrato las une con «; ».
    a_mano = [r for r in (renglon.strip(" \t.;") for renglon in otras.splitlines()) if r]
    return "\n".join(dict.fromkeys([TEXTOS[c] for c in validas if c in elegidas] + a_mano))


def exigir_minimos(sesion: Session, solicitud: Solicitud, guardadas: str) -> None:
    """Las reglas piden un número de actividades adicionales según el concepto."""
    marcadas = set((guardadas or "").splitlines())
    for g in _grupos(sesion, solicitud):
        if sum(TEXTOS[c] in marcadas for c in g["opciones"]) < g["minimo"]:
            mensaje = f"Marca al menos {g['minimo']} en «{g['titulo']}»."
            raise DatosInvalidos(mensaje, [{"campo": "actividades", "mensaje": mensaje}])
