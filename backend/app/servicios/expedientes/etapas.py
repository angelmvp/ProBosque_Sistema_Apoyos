"""Ciclo de vida del trámite visto desde el expediente: etapas, documentos de cada una y etapa actual."""

ETAPAS = ("Solicitud enviada", "Recepción y folio", "Visita técnica", "Polígono del predio",
          "Dictamen técnico", "Dictamen jurídico", "Comité y resultados", "Contrato",
          "Pagos y verificación", "Cierre")

# Tipo de documento generado -> número de etapa. Lo presentado por la persona es de la etapa 1.
ETAPA_DE_TIPO = {
    "acuse_envio": 1, "fo-pb-501a-envio": 1, "fo-pb-502": 1,
    "acuse_recepcion": 2, "fo-pb-501a": 2, "minuta_faltantes": 2,
    "diagnostico_visita": 3, "evidencia_visita": 3, "minuta_visita": 3,
    "minuta_poligono": 4,
    "dictamen_tecnico": 5, "minuta_dictamen_tecnico": 5,
    "dictamen_juridico": 6, "minuta_dictamen_juridico": 6,
    "acta_comite": 7, "constancia_aprobacion": 7, "minuta_comite": 7, "minuta_sustituta": 7,
    "contrato_firmado": 8, "minuta_contrato": 8, "caratula_bancaria": 8,
    "minuta_rechazo_firma": 8, "minuta_baja_contrato": 8, "minuta_cambio_cuenta": 8,
    "oficio_pago": 9, "acuse_pago": 9, "informe_final": 9, "evidencia_informe": 9, "acuse_visita": 9,
    "minuta_verificacion": 9, "evidencia_incidencia": 9,
    "minuta_incidencia": 9, "minuta_levantamiento": 9, "minuta_sustitucion": 9, "minuta_cierre": 10,
}


def etapa_de(origen: str, tipo: str) -> int:
    if origen == "presentado":
        return 1
    # Un tipo nuevo que no esté en la tabla se muestra al final, para que no se pierda.
    return ETAPA_DE_TIPO.get(tipo, len(ETAPAS))


def situacion(estado_solicitud: str, estado_expediente: str, tipos: set[str],
              validacion_poligono: bool) -> tuple[int, str, bool]:
    """(etapa actual, qué está pasando, trámite detenido sin más pasos)."""
    if estado_solicitud == "recibida":
        if estado_expediente in ("abierto", "en_visita"):
            return 3, "En la cola de visitas", False
        if estado_expediente == "diagnosticado":
            return 4, "Falta registrar el polígono", False
        if estado_expediente == "poligono_devuelto":
            return 4, "Polígono devuelto para corregir", False
        if estado_expediente == "poligono_registrado" and validacion_poligono:
            return 4, "Polígono en validación por la Delegación", False
        return 5, "Pendiente del dictamen técnico", False
    if estado_solicitud == "no_procedente":
        return (6 if "dictamen_juridico" in tipos else 5), "No procedente", True
    if estado_solicitud == "baja":
        return (9 if "contrato_firmado" in tipos else 8), "Baja", True
    return {
        "enviada": (2, "En revisión documental", False),
        "con_faltantes": (2, "Con documentos faltantes", False),
        "desechada": (2, "Desechada por vencer el plazo", True),
        "dictaminada": (6, "Pendiente del dictamen jurídico", False),
        "factible": (7, "Factible, en evaluación del comité", False),
        "lista_espera": (7, "En lista de espera", False),
        "no_aprobada": (7, "No aprobada", True),
        "aprobada": (8, "Aprobada, en elaboración y firma del contrato", False),
        "contratada": (9, "Contrato firmado, en pagos y verificación", False),
        "verificada": (9, "Verificada, pendiente del último pago", False),
        "posible_incumplimiento": (9, "En revisión por posible incumplimiento", False),
        "suspendida": (9, "Apoyo suspendido", False),
        "pagada": (10, "Pagada, pendiente del cierre del ejercicio", False),
        "concluida": (10, "Concluida", False),
    }.get(estado_solicitud, (1, estado_solicitud.replace("_", " "), False))


def linea_de_vida(estado_solicitud: str, actual: int, detenido: bool) -> list[dict]:
    def estado(numero: int) -> str:
        if numero < actual or estado_solicitud == "concluida":
            return "completada"
        if numero == actual:
            return "detenida" if detenido else "actual"
        return "pendiente"
    return [{"numero": n, "nombre": nombre, "estado": estado(n)} for n, nombre in enumerate(ETAPAS, start=1)]
