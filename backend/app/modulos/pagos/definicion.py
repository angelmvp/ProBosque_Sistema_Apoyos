from app.modulos.pagos.rutas import REGISTRAR, SOLICITAR, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="pagos",
    nombre="M10 Pagos",
    historias=("HU-23", "HU-24"),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar las solicitudes de pago y los pagos"),
              PermisoDef(SOLICITAR, "Generar la solicitud de pago de una ministración (Dirección)"),
              PermisoDef(REGISTRAR, "Registrar el pago de una ministración (Finanzas)")),
    menu=(OpcionMenu("pagos", "Pagos", "/pagos", permiso=VER),),
    bloques_inicio=(BloqueInicio("pagos", "Pagos",
                                 "Solicita y registra el pago de las ministraciones.", "/pagos", permiso=VER),),
)
