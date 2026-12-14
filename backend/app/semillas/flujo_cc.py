"""Capturando Carbono hasta los resultados publicados, sin tocar PS ni RHF ni los expedientes DEMO.

    docker compose exec backend python -m app.semillas.flujo_cc

Publica solo la convocatoria de Capturando Carbono (con presupuesto y tarifa) y la lista de personas incumplidas que
usa el escenario, y luego corre la parte de CC de `flujo_demo` por la API del sistema: seis solicitudes (tres
aprobadas, una en lista de espera, una no aprobada por el comité y una no procedente jurídica) con los resultados
publicados. Las aprobadas quedan pagada, verificada y contratada. Requiere una base sin solicitudes ni
convocatorias de CC; si no, se detiene sin tocar nada. Todo ficticio.
"""
import sys

from sqlalchemy import func, select

from app.nucleo import base_datos
from app.semillas import demo
from app.semillas.flujo_demo import Escenario
from app.servicios.catalogo.modelos import Programa
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.solicitudes.modelos import Solicitud

CLAVE = "capturando_carbono"


def ejecutar() -> int:
    sesion = base_datos.nueva_sesion()
    try:
        solicitudes = sesion.scalar(select(func.count()).select_from(Solicitud))
        convocatorias = sesion.scalar(select(func.count()).select_from(Publicacion).join(
            Programa, Programa.id == Publicacion.programa_id).where(Programa.clave == CLAVE))
        if solicitudes or convocatorias:
            print(f"No se ejecutó: hay {solicitudes} solicitudes y {convocatorias} convocatorias de CC. "
                  "Hace falta una base sin ellas.")
            return 1
        demo._publicaciones(sesion, solo={CLAVE})
        demo._personas_incumplidas(sesion)
        sesion.commit()
    finally:
        sesion.close()
    escenario = Escenario()
    try:
        escenario.capturando_carbono()
    finally:
        escenario._arranque.__exit__(None, None, None)
    print("Listo: Capturando Carbono con resultados publicados. Usuarios de prueba, contraseña admin123.")
    return 0


if __name__ == "__main__":
    sys.exit(ejecutar())
