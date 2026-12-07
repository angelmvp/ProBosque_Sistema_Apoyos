"""Registro de módulos. Para sumar un módulo: importar su DEFINICION y agregarla a la lista."""
from app.modulos.acceso.definicion import DEFINICION as ACCESO
from app.modulos.convocatorias.definicion import DEFINICION as CONVOCATORIAS
from app.modulos.dictamenes.definicion import DEFINICION as DICTAMENES
from app.modulos.expedientes.definicion import DEFINICION as EXPEDIENTES
from app.modulos.solicitudes.definicion import DEFINICION as SOLICITUDES
from app.modulos.recepcion.definicion import DEFINICION as RECEPCION
from app.modulos.seguimiento.definicion import DEFINICION as SEGUIMIENTO
from app.modulos.visitas.definicion import DEFINICION as VISITAS
from app.modulos.poligonos.definicion import DEFINICION as POLIGONOS
from app.modulos.juridico.definicion import DEFINICION as JURIDICO
from app.modulos.priorizacion.definicion import DEFINICION as PRIORIZACION
from app.modulos.comite.definicion import DEFINICION as COMITE
from app.modulos.resultados.definicion import DEFINICION as RESULTADOS

MODULOS = (ACCESO, CONVOCATORIAS, EXPEDIENTES, DICTAMENES, SOLICITUDES, RECEPCION,
           SEGUIMIENTO, VISITAS, POLIGONOS, JURIDICO, PRIORIZACION, COMITE, RESULTADOS)
