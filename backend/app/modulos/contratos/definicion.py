from app.modulos.contratos.rutas import ELABORAR, REVISAR, VALIDAR_FIRMA, VER, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="contratos",
    nombre="M08 Contratos y firma",
    historias=("HU-17", "HU-18", "HU-19"),
    routers=(router,),
    permisos=(PermisoDef(VER, "Consultar la bandeja de contratos"),
              PermisoDef(ELABORAR, "Elaborar el contrato de una solicitud aprobada y enviarlo a revisión"),
              PermisoDef(REVISAR, "Liberar u observar el contrato (Unidad Jurídica)"),
              PermisoDef(VALIDAR_FIRMA, "Validar el contrato firmado y procesar plazos de firma vencidos")),
    menu=(OpcionMenu("contratos", "Contratos", "/contratos", permiso=VER),),
    bloques_inicio=(BloqueInicio("contratos", "Contratos",
                                 "Elabora, revisa y valida la firma de los contratos de apoyo.",
                                 "/contratos", permiso=VER),),
)
