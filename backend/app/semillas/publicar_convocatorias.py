"""Publica las convocatorias de Capturando Carbono, Plantaciones Sustentables y Restauración Hidrológico-Forestal.

    docker compose exec backend python -m app.semillas.publicar_convocatorias

Solo las convocatorias (con PDF de muestra, reglas, formato, presupuesto y tarifa de `demo.PRIORIZACION`): no carga
solicitudes, expedientes DEMO ni personas incumplidas. Si un programa ya tiene una convocatoria, lo salta. Todo ficticio.
"""
from app.nucleo import base_datos
from app.semillas import demo

PROGRAMAS = {"capturando_carbono", "plantaciones_sustentables", "restauracion_hidrologico_forestal"}


def ejecutar() -> None:
    sesion = base_datos.nueva_sesion()
    try:
        demo._publicaciones(sesion, solo=PROGRAMAS)
        sesion.commit()
    finally:
        sesion.close()
    print("Convocatorias de CC, PS y RHF publicadas (las que ya existían se dejaron igual).")


if __name__ == "__main__":
    ejecutar()
