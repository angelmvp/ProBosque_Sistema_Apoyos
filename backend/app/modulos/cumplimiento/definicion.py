from app.modulos.cumplimiento.rutas import VERIFICAR, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="cumplimiento",
    nombre="M11 Informe final y verificación",
    historias=("HU-20", "HU-21"),
    routers=(router,),
    permisos=(PermisoDef(VERIFICAR, "Verificar en campo el cumplimiento y emitir la minuta (Delegación)"),),
    menu=(OpcionMenu("verificaciones", "Verificaciones", "/verificaciones", permiso=VERIFICAR),),
    bloques_inicio=(BloqueInicio("verificaciones", "Verificaciones",
                                 "Verifica en campo a las personas beneficiarias y emite la minuta.",
                                 "/verificaciones", permiso=VERIFICAR),),
)
