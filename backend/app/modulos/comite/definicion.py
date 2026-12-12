from app.modulos.comite.rutas import APROBAR, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="comite",
    nombre="M07 Comité",
    historias=("HU-15",),
    routers=(router,),
    permisos=(PermisoDef(APROBAR, "Registrar acuerdos, asistencia y votos del comité y emitir el acta"),),
    menu=(OpcionMenu("comite", "Comité", "/comite", permiso=APROBAR),),
    bloques_inicio=(BloqueInicio("comite", "Comité",
                                 "Registra los acuerdos y los votos de la sesión y emite el acta.",
                                 "/comite", permiso=APROBAR),),
)
