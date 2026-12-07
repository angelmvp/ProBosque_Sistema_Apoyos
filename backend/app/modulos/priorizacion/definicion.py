from app.modulos.priorizacion.rutas import GESTIONAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="priorizacion",
    nombre="M06 Priorización",
    historias=("HU-13", "HU-14"),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar puntajes y propuestas de priorización"),
              PermisoDef(GESTIONAR, "Calcular puntajes, generar y enviar la propuesta al comité")),
    menu=(OpcionMenu("priorizacion", "Priorización", "/priorizacion", permiso=VER),),
    bloques_inicio=(BloqueInicio("priorizacion", "Priorización",
                                 "Revisa los puntajes y genera la propuesta con lista de espera.",
                                 "/priorizacion", permiso=VER),),
)
