from app.modulos.estudios.rutas import REVISAR, SUBIR, VALIDAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="estudios", nombre="Estudio técnico por tercero (RHF)", historias=(), routers=(router,),
    permisos=(PermisoDef(VER, "Consultar los estudios técnicos por tercero de RHF"),
              PermisoDef(SUBIR, "Subir el estudio técnico por tercero de RHF"),
              PermisoDef(VALIDAR, "Validar el estudio técnico por tercero (Dirección) para mandarlo al técnico"),
              PermisoDef(REVISAR, "Revisar (aprobar o devolver) el estudio técnico por tercero")),
    menu=(OpcionMenu("estudios", "Estudio técnico RHF", "/estudio-tecnico-rhf", permiso=VER),),
    bloques_inicio=(BloqueInicio("estudios", "Estudio técnico RHF",
                                 "Sube el estudio técnico por tercero de RHF o revísalo si eres técnico.",
                                 "/estudio-tecnico-rhf", permiso=VER),),
)
