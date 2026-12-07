from app.modulos.seguimiento.rutas import router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu

DEFINICION = DefinicionModulo(
    clave="seguimiento",
    nombre="M03 Faltantes y plazos",
    historias=("HU-08",),
    routers=(router,),
    menu=(OpcionMenu("plazos", "Plazos", "/plazos", permiso="solicitudes.recibir"),),
    bloques_inicio=(BloqueInicio("plazos", "Seguimiento de plazos",
                                  "Consulta los días restantes de las solicitudes con documentos faltantes.",
                                  "/plazos", permiso="solicitudes.recibir"),),
)
