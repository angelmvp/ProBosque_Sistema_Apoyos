from app.modulos.visitas.rutas import DIAGNOSTICAR, PROGRAMAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="visitas",
    nombre="M04 Visitas técnicas",
    historias=("HU-09",),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar las visitas técnicas de su alcance"),
              PermisoDef(PROGRAMAR, "Programar visitas y asignar al técnico de campo"),
              PermisoDef(DIAGNOSTICAR, "Registrar el diagnóstico del predio y cerrar la visita")),
    menu=(OpcionMenu("visitas", "Visitas", "/visitas", permiso=VER),),
    bloques_inicio=(BloqueInicio("visitas", "Visitas técnicas",
                                  "Programa visitas de campo o registra el diagnóstico del predio.",
                                  "/visitas", permiso=VER),),
)
