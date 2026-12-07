from app.modulos.juridico.rutas import DICTAMINAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="juridico",
    nombre="M05 Dictamen jurídico",
    historias=("HU-12",),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar la bandeja y los dictámenes jurídicos"),
              PermisoDef(DICTAMINAR, "Elaborar y emitir el dictamen jurídico")),
    menu=(OpcionMenu("juridico", "Dictamen jurídico", "/juridico", permiso=VER),),
    bloques_inicio=(BloqueInicio("juridico", "Dictamen jurídico",
                                 "Revisa impedimentos legales y emite el dictamen jurídico.",
                                 "/juridico", permiso=VER),),
)
