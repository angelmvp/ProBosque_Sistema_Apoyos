from app.modulos.cierre.rutas import CERRAR, router
from app.nucleo.modulos import BloqueInicio, DefinicionModulo, OpcionMenu, PermisoDef

DEFINICION = DefinicionModulo(
    clave="cierre",
    nombre="M12 Cierre del ejercicio",
    historias=("HU-26", "HU-30"),
    routers=(router,),
    permisos=(PermisoDef(CERRAR, "Cerrar el ejercicio de una convocatoria y consolidar sus resultados"),),
    menu=(OpcionMenu("cierre", "Cierre del ejercicio", "/cierre", permiso=CERRAR),
          OpcionMenu("padron", "Padrón de beneficiarias", "/padron", permiso=CERRAR)),
    bloques_inicio=(BloqueInicio("cierre", "Cierre del ejercicio",
                                 "Consolida los resultados y cierra la convocatoria.", "/cierre", permiso=CERRAR),),
)
