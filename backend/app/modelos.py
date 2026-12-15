"""Importa todos los modelos para que Alembic y `crear_todo` los conozcan.
Al agregar un servicio con modelos nuevos, importarlo aquí."""
from app.nucleo.base_datos import Base
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion  # noqa: F401
from app.servicios.archivos.modelos import Archivo  # noqa: F401
from app.servicios.autenticacion.modelos import Permiso, Rol, Usuario, roles_permisos  # noqa: F401
from app.servicios.bitacora.modelos import Bitacora  # noqa: F401
from app.servicios.catalogo.modelos import CodigoPostal, Municipio, Programa, Region  # noqa: F401
from app.servicios.expedientes.modelos import Expediente, ExpedienteDocumento  # noqa: F401
from app.servicios.cierre.modelos import CierreConvocatoria  # noqa: F401
from app.servicios.contratos.modelos import Contrato, CuentaBancaria  # noqa: F401
from app.servicios.incidencias.modelos import Incidencia  # noqa: F401
from app.servicios.sustituciones.modelos import Sustitucion  # noqa: F401
from app.servicios.cumplimiento.modelos import InformeFinal, VerificacionCumplimiento  # noqa: F401
from app.servicios.pagos.modelos import Pago, SolicitudPago  # noqa: F401
from app.servicios.comite.modelos import (  # noqa: F401
    ActaComite, AcuerdoComite, IntegranteComite, VotoComite,
)
from app.servicios.estudios.modelos import EstudioTecnico  # noqa: F401
from app.servicios.juridico.modelos import DictamenJuridico, PersonaIncumplida  # noqa: F401
from app.servicios.priorizacion.modelos import Priorizacion, PriorizacionItem, Puntaje  # noqa: F401
from app.servicios.publicacion.modelos import Publicacion, PublicacionArchivo  # noqa: F401
from app.servicios.requisitos.modelos import (  # noqa: F401
    ConceptoSuperficie, DocumentoSolicitud, GrupoPrioritario, Requisito, SolicitudGrupo,
    SuperficieSolicitud,
)
from app.servicios.resultados.modelos import ResultadoItem, ResultadoPublicado  # noqa: F401
from app.servicios.seguimiento.modelos import (  # noqa: F401
    DiaInhabil, DictamenTecnico, Notificacion, Poligono, Requerimiento, Visita,
)
from app.servicios.solicitudes.modelos import (  # noqa: F401
    Acuse, ContadorFolio, Folio, Recepcion, Solicitud,
)

__all__ = ["Base"]
