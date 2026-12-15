from app.modulos.cumplimiento.rutas import VERIFICAR, VISITAR, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="cumplimiento",
    nombre="M11 Informe final y verificación",
    historias=("HU-20", "HU-21"),
    routers=(router,),
    permisos=(PermisoDef(VERIFICAR, "Consultar la visita y emitir la resolución y la minuta (Delegación)"),
              PermisoDef(VISITAR, "Registrar la visita de verificación, el reporte y la evidencia (técnico de campo)")),
    menu=(OpcionMenu("verificaciones", "Verificaciones", "/verificaciones", permiso=VERIFICAR),
          OpcionMenu("visitas_verificacion", "Visitas de verificación", "/verificaciones", permiso=VISITAR)),
    bloques_inicio=(BloqueInicio("verificaciones", "Verificaciones",
                                 "Verifica en campo a las personas beneficiarias y emite la minuta.",
                                 "/verificaciones", permiso=VERIFICAR),),
)
