from app.modulos.apoyos.rutas import CALCULAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="apoyos",
    nombre="M09 Apoyos y ministraciones",
    historias=("HU-22",),
    routers=(router,),
    permisos=(PermisoDef(CALCULAR, "Calcular el apoyo y el calendario de ministraciones (Finanzas)"),
              PermisoDef(VER, "Consultar el cálculo de apoyo y las ministraciones")),
    menu=(OpcionMenu("apoyos", "Apoyos", "/apoyos", permiso=CALCULAR),),
    bloques_inicio=(BloqueInicio("apoyos", "Apoyos",
                                 "Calcula el monto del apoyo y el calendario de ministraciones.",
                                 "/apoyos", permiso=CALCULAR),),
)
