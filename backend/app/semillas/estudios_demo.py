"""Estudios técnicos de RHF de muestra, pendientes de validación de Dirección (todo ficticio).

    docker compose exec backend python -m app.semillas.estudios_demo

    docker compose exec backend python -m app.semillas.estudios_demo --forzar-contratada

Con `--forzar-contratada`, si no hay solicitudes de RHF con contrato firmado, pasa a «contratada» hasta 2 solicitudes
RHF ya recibidas (solo para la demo; no genera contrato ni apoyo).

Reaplica los roles (para que Dirección tenga `estudios.validar`) y, a cada solicitud de RHF con contrato firmado que
aún no tenga estudio, le agrega uno con PDF de muestra. No toca las que ya tienen.
"""
from datetime import date

from sqlalchemy import select

import app.modelos  # noqa: F401  (registra todos los modelos)
from app.nucleo import base_datos
from app.semillas import pdf_demo, roles
from app.servicios.archivos.almacenamiento import guardar_pdf
from app.servicios.estudios import servicio
from app.servicios.estudios.modelos import EstudioTecnico
from app.servicios.solicitudes.modelos import Solicitud

CONSULTORAS = ["Consultora Forestal del Valle, S.A. de C.V.", "Ingeniería Ambiental Nevado, S.C.",
               "Servicios Técnicos Forestales Otomí"]


def ejecutar(forzar: bool = False) -> None:
    sesion = base_datos.nueva_sesion()
    try:
        roles.cargar(sesion)
        if forzar:
            rhf = [s for s in sesion.scalars(select(Solicitud).order_by(Solicitud.id)) if s.programa.clave == servicio.RHF]
            if not any(s.estado in servicio.ESTADOS_PERMITIDOS for s in rhf):
                for s in [x for x in rhf if x.estado == "recibida"][:2]:
                    s.estado = "contratada"
        creados = 0
        for s in sesion.scalars(select(Solicitud).where(Solicitud.estado.in_(servicio.ESTADOS_PERMITIDOS))
                                .order_by(Solicitud.id)):
            if s.programa.clave != servicio.RHF or servicio.de_solicitud(sesion, s.id):
                continue
            nombre = CONSULTORAS[creados % len(CONSULTORAS)]
            pdf = pdf_demo.generar_pdf("Estudio técnico (muestra ficticia)", [
                f"Solicitud: {s.id}", f"Responsable: {nombre}", "Predio apto para restauración hidrológico-forestal.",
                "Obras: presas de gaviones, zanjas trinchera y reforestación con especies nativas."])
            archivo = guardar_pdf(sesion, f"estudio-tecnico-{s.id}.pdf", pdf)
            sesion.add(EstudioTecnico(
                solicitud_id=s.id, archivo_id=archivo.id, responsable=nombre, fecha_estudio=date.today(),
                resumen="Dato de prueba: predio apto; se recomiendan obras de conservación de suelo y reforestación.",
                subido_por_id=s.solicitante_id, estado="pendiente_direccion"))
            creados += 1
        sesion.commit()
    finally:
        sesion.close()
    print(f"Estudios de muestra creados: {creados}." if creados else
          "No se creó ninguno: no hay solicitudes de RHF con contrato firmado sin estudio.")


if __name__ == "__main__":
    import sys
    ejecutar("--forzar-contratada" in sys.argv)
