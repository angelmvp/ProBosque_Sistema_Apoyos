from app.modulos.sustituciones.rutas import APLICAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="sustituciones",
    nombre="M14 Sustitución de beneficiarios",
    historias=("HU-35",),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar las bajas por sustituir y la lista de espera"),
              PermisoDef(APLICAR, "Reasignar el recurso de una baja a una candidata de la lista de espera")),
    menu=(OpcionMenu("sustituciones", "Sustituciones", "/sustituciones", permiso=VER),),
    bloques_inicio=(BloqueInicio("sustituciones", "Sustituciones",
                                 "Reasigna el recurso de una baja con la lista de espera.", "/sustituciones",
                                 permiso=VER),),
)
