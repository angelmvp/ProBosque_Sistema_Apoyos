from app.modulos.poligonos.rutas import CAPTURAR, VALIDAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="poligonos",
    nombre="M04 Polígonos de predios",
    historias=("HU-10", "HU-10.5"),
    routers=(router,),
    permisos=(PermisoDef(CAPTURAR, "Capturar el polígono georreferenciado de un predio"),
              PermisoDef(VER, "Consultar polígonos de predios de su alcance"),
              PermisoDef(VALIDAR, "Validar el polígono levantado antes del dictamen técnico (HU-10.5)")),
    menu=(OpcionMenu("poligonos", "Polígonos", "/poligonos", permiso=VER),),
    bloques_inicio=(BloqueInicio("poligonos", "Polígonos de predios",
                                  "Captura o consulta el polígono georreferenciado del predio.",
                                  "/poligonos", permiso=VER),),
)
