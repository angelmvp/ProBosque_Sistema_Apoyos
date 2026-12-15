"""Configuración central. Todo se lee de variables de entorno (ver `.env.ejemplo`)."""
from functools import lru_cache
from pathlib import Path
from pydantic import AliasChoices
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

RAIZ_BACKEND = Path(__file__).resolve().parents[2]


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    url_base_datos: str = "postgresql+psycopg://probosque:probosque@localhost:5432/probosque"
    clave_secreta: str = "cambiar-esta-clave-en-produccion"
    minutos_inactividad: int = 30
    nombre_cookie_sesion: str = "sesion_probosque"
    cookie_segura: bool = False
    directorio_archivos: Path = RAIZ_BACKEND / "almacenamiento"
    directorio_formatos: Path = RAIZ_BACKEND.parent / "docs" / "formatos"
    tamano_maximo_pdf_mb: int = 20
    tamano_maximo_documento_mb: int = 10
    tamano_maximo_archivo_mb: int = Field(
        default=20,
        validation_alias=AliasChoices("tamano_maximo_archivo_mb", "TAMANO_MAXIMO_ARCHIVO_MB",
                                      "tamano_maximo_pdf_mb", "TAMANO_MAXIMO_PDF_MB"),
    )
    cargar_datos_demo: bool = False
    # Servicios Ambientales Hidrológicos y Manejo Forestal Sustentable (entregable opcional). Apagado, no admiten
    # solicitud en línea y el portal se comporta igual que solo con CC, PS y RHF.
    programas_sah_mfs_activos: bool = False
    # Pedido del equipo (2026-12-14): los formatos se entregan solo en PDF, para que nadie modifique lo que genera
    # el sistema. Con true vuelven las descargas en Word (llenos y en blanco).
    descarga_word_activa: bool = False
    habilitar_autollenado: bool = False
    # HU-07: el profesor pidió quitar el acuse de recepción (2026-12-09). Se desactiva en lugar de
    # borrarlo por si hay que revertirlo: con true vuelve a generarse y a mostrarse.
    acuse_recepcion_activo: bool = False
    # HU-10: validar que el polígono quede dentro de la zona declarada en la solicitud (municipio o
    # localidad, según OpenStreetMap). Apagado por omisión (pedido del equipo); con true se exige.
    validar_zona_predio: bool = False
    # HU-19 (pedido del equipo, 2026-12-10): revisar el dígito verificador de la CLABE y que sus 3 primeros
    # dígitos sean del banco elegido. Apagado para poder probar con CLABE de ejemplo; los 18 dígitos siempre se exigen.
    validar_clabe: bool = False
    # HU-10.5 (corrección del profesor, 2026-12-09): la Delegación Regional valida el polígono levantado
    # antes del dictamen técnico. Activa por omisión; con false el polígono pasa directo al dictaminador.
    validacion_poligono_activa: bool = True
    # HU-11 y HU-12: campo de fundamento escrito a mano. Apagado; el fundamento legal sale solo.
    fundamento_manual_activo: bool = False
    # HU-16 (pedido del equipo): el PDF de los resultados lleva el nombre completo, como el listado oficial de
    # PROBOSQUE. Con false lleva el nombre censurado de la tabla pública (HU-16-CA-4).
    resultados_nombre_completo: bool = True
    # HU-28 (profesor, 2026-12-10): interruptor para que el solicitante no vea todo el proceso. Encendido por
    # omisión (equipo); con false se ocultan el siguiente paso, el resultado, el puntaje y el avance.
    mi_resultado_detalle_visible: bool = True
    # HU-14 (corrección al equipo, 2026-12-14): en la propuesta de priorización se puede cambiar el monto del corte.
    # Encendido por omisión; con false se usa solo el presupuesto de la convocatoria, en solo lectura.
    monto_corte_editable: bool = True
    # Notificaciones en la interfaz (pendientes de cada persona). Con false no se calculan ni se muestran.
    notificaciones_activas: bool = True
    # HU-08: plazo para completar documentos (días hábiles; por confirmar con el área) y correo.
    plazo_subsanacion_dias_habiles: int = 10
    dias_aviso_por_vencer: int = 2
    smtp_servidor: str = ""
    smtp_puerto: int = 587
    smtp_usuario: str = ""
    smtp_contrasena: str = ""
    smtp_remitente: str = "no-responder@probosque.test"
    entorno: str = "desarrollo"


@lru_cache
def obtener_configuracion() -> Configuracion:
    return Configuracion()
