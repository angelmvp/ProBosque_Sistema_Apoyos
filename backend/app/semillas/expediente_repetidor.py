"""Demostración de una persona con dos expedientes en el mismo programa (refrendo). Se corre a voluntad:

    docker compose exec backend python -m app.semillas.expediente_repetidor

Sin tocar lo que ya hay: usa a `solicitante5` (Saúl) y el programa Restauración Hidrológico-Forestal.
1. Convocatoria anterior: Saúl hace su solicitud, pasa dictamen, comité, contrato, apoyo, pagos y verificación;
   la convocatoria se cierra y su solicitud queda **concluida** (entra al padrón y a los registros de refrendo).
2. Se vence esa convocatoria y se publica una nueva del mismo programa.
3. Saúl solicita de nuevo, declarando refrendo con el folio del apoyo anterior; la Delegación la recibe y queda con
   su visita técnica programada. Así se ven los dos expedientes de la misma persona.

Se detiene sin tocar nada si `solicitante5` ya tiene solicitudes o si la convocatoria vigente de RHF ya las tiene.
Todo ficticio. Maneja la API del propio sistema, como `flujo_demo`.
"""
import sys
from datetime import date, timedelta

from sqlalchemy import func, select, text

from app.nucleo import base_datos, tiempo
from app.semillas.demo import PRIORIZACION
from app.semillas.flujo_demo import PERSONAS, VIABILIDAD_ALTA, Escenario
from app.semillas.pdf_demo import generar_docx_minimo, generar_pdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import folio_de

PROGRAMA = "restauracion_hidrologico_forestal"
INDICE = 4  # solicitante5 (Saúl)


def _verificar_base() -> bool:
    sesion = base_datos.nueva_sesion()
    try:
        usuario = sesion.scalar(select(Usuario).where(Usuario.correo == f"{PERSONAS[INDICE][0]}@probosque.test"))
        propias = sesion.scalar(select(func.count()).select_from(Solicitud).where(
            Solicitud.solicitante_id == usuario.id))
        vigente = publicaciones.convocatoria_vigente(sesion, publicaciones.catalogo.programa_por_clave(sesion, PROGRAMA).id)
        en_convocatoria = sesion.scalar(select(func.count()).select_from(Solicitud).where(
            Solicitud.publicacion_id == vigente.id)) if vigente else 0
    finally:
        sesion.close()
    if vigente is None or propias or en_convocatoria:
        print("No se ejecutó: hace falta una convocatoria vigente de RHF sin solicitudes y que "
              f"{PERSONAS[INDICE][0]} no tenga solicitudes (hay {propias} de ella y {en_convocatoria} en la convocatoria).")
        return False
    return True


def _dar_antiguedad(publicacion_id: int, folio: str) -> str:
    """La convocatoria anterior pasa al año previo (el refrendo solo admite los tres años previos): vigencia,
    folio y registro de refrendo. Devuelve el folio con el año nuevo."""
    hoy = tiempo.fecha_hoy()
    anio, nuevo = hoy.year - 1, folio.replace(str(hoy.year), str(hoy.year - 1))
    sesion = base_datos.nueva_sesion()
    try:
        sesion.execute(text("update publicaciones set vigencia_inicio=:i, vigencia_fin=:f where id=:p"),
                       {"i": date(anio, 3, 1), "f": date(anio, 11, 30), "p": publicacion_id})
        for tabla, columna in (("folios", "valor"), ("expedientes", "folio"), ("registros_refrendo", "folio"),
                               ("resultados_items", "folio")):
            sesion.execute(text(f"update {tabla} set {columna}=:nuevo where {columna}=:viejo"),
                           {"nuevo": nuevo, "viejo": folio})
        sesion.execute(text("update solicitudes set prefolio=:nuevo where prefolio=:viejo"),
                       {"nuevo": f"PRE-{nuevo}", "viejo": f"PRE-{folio}"})
        sesion.execute(text("update expedientes set tramite=replace(tramite, :viejo, :nuevo)"),
                       {"nuevo": nuevo, "viejo": folio})
        sesion.execute(text("update registros_refrendo set anio=:a where folio=:nuevo"), {"a": anio, "nuevo": nuevo})
        sesion.commit()
    finally:
        sesion.close()
    return nuevo


def _convocatoria_nueva() -> int:
    """Publica la convocatoria nueva del mismo programa (la anterior ya quedó en el año previo: sin traslape)."""
    sesion = base_datos.nueva_sesion()
    try:
        direccion = sesion.scalar(select(Usuario).where(Usuario.correo == "direccion.general@probosque.test"))
        hoy = tiempo.fecha_hoy()
        presupuesto, tarifa = PRIORIZACION[PROGRAMA]
        titulo = "Convocatoria Restauración Hidrológico-Forestal, segunda emisión (ejemplo ficticio)"
        nueva = publicaciones.crear(
            sesion, usuario_id=direccion.id, programa_clave=PROGRAMA, titulo=titulo, vigencia_inicio=hoy,
            vigencia_fin=hoy + timedelta(days=120), nombre_pdf="ejemplo.pdf",
            contenido_pdf=generar_pdf(titulo, ["Documento de ejemplo generado por el sistema.",
                                               "Datos ficticios: no tienen validez oficial."]),
            publicar=False, presupuesto_total=presupuesto, tarifa_por_ha=tarifa)
        publicaciones.agregar_archivo(
            sesion, nueva, usuario_id=direccion.id, nombre_original="reglas-de-operacion.docx",
            contenido=generar_docx_minimo("Reglas de operación"), tipo="reglas_operacion",
            etiqueta="Reglas de operación")
        publicaciones.publicar_borrador(sesion, nueva.id, direccion.id)
        sesion.commit()
        return nueva.id
    finally:
        sesion.close()


def _folio(solicitud_id: int) -> str:
    sesion = base_datos.nueva_sesion()
    try:
        return folio_de(sesion, solicitud_id)
    finally:
        sesion.close()


def ejecutar() -> int:
    if not _verificar_base():
        return 1
    usuario = PERSONAS[INDICE][0]
    escenario = Escenario()
    try:
        print("1) Convocatoria anterior: ciclo completo hasta concluida")
        anterior = escenario.dictaminada(INDICE, PROGRAMA, 5, VIABILIDAD_ALTA)
        escenario.juridico(anterior, True)
        escenario.duenos[anterior] = usuario
        publicacion_id = escenario.propuesta_enviada(PROGRAMA)
        escenario.acta(publicacion_id)
        escenario.pagada(escenario.aprobadas(publicacion_id)[0], PROGRAMA)
        escenario.como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
        folio = _dar_antiguedad(publicacion_id, _folio(anterior))
        print(f"   solicitud {anterior} ({folio}): concluida; convocatoria {publicacion_id} cerrada (año previo)")

        print("2) Convocatoria nueva del mismo programa")
        nueva_id = _convocatoria_nueva()
        print(f"   publicación {nueva_id} vigente")

        print("3) La misma persona vuelve a solicitar (refrendo)")
        anio = tiempo.fecha_hoy().year - 1
        segunda = escenario.enviar(INDICE, PROGRAMA, 8, refrendo={
            "aplica": "si", "folios": [{"anio": anio, "folio": folio}]})
        escenario.recibir(segunda)
        print(f"   solicitud {segunda}: recibida, visita técnica programada, refrendo del folio {folio}")
    finally:
        escenario._arranque.__exit__(None, None, None)
    print(f"Listo. Entra como {usuario}@probosque.test (contraseña admin123) para ver sus dos expedientes.")
    return 0


if __name__ == "__main__":
    sys.exit(ejecutar())
