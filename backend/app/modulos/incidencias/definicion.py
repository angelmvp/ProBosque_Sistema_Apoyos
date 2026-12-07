from app.modulos.incidencias.rutas import REGISTRAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="incidencias",
    nombre="M13 Incumplimientos y bajas",
    historias=("HU-25",),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar los casos de incumplimiento y las incidencias registradas"),
              PermisoDef(REGISTRAR, "Registrar suspensiones y bajas con evidencia, y levantar suspensiones")),
    menu=(OpcionMenu("incidencias", "Incumplimientos", "/incumplimientos", permiso=VER),),
    bloques_inicio=(BloqueInicio("incidencias", "Incumplimientos",
                                 "Registra suspensiones y bajas con su evidencia.", "/incumplimientos", permiso=VER),),
)
