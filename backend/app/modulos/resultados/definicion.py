from app.modulos.resultados.rutas import PUBLICAR, router
from app.modulos.resultados.rutas_publicas import router as router_publico
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="resultados",
    nombre="M08 Publicación de resultados",
    historias=("HU-16",),
    routers=(router_publico, router),
    permisos=(PermisoDef(PUBLICAR, "Elegir y publicar los listados de resultados de una convocatoria"),),
    menu=(OpcionMenu("resultados", "Resultados", "/resultados", permiso=PUBLICAR),),
    bloques_inicio=(BloqueInicio("resultados", "Resultados",
                                 "Publica los listados autorizados por el comité.",
                                 "/resultados", permiso=PUBLICAR),),
)
