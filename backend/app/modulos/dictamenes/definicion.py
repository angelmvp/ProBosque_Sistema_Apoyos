from app.modulos.dictamenes.rutas import EMITIR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="dictamenes",
    nombre="M04 Dictámenes",
    historias=("HU-01", "HU-11"),
    routers=(router,),
    permisos=(PermisoDef(VER, "Abrir la bandeja de dictámenes"),
              PermisoDef(EMITIR, "Elaborar y emitir el dictamen técnico de elegibilidad")),
    menu=(OpcionMenu("dictamenes", "Dictámenes", "/dictamenes", permiso=VER),),
    bloques_inicio=(BloqueInicio("dictamenes", "Dictámenes",
                                 "Consulta la bandeja de dictámenes y emite el dictamen técnico.",
                                 "/dictamenes", permiso=VER),),
)
