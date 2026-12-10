"""Sprint 4, punto b): migración 0008, modelos, semillas, monto (6.2) y datos de la convocatoria."""
import os
import subprocess
import sys
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url

from app.nucleo import base_datos
from app.semillas import comite, demo, roles
from app.servicios.apoyos.calculo import calcular_monto, superficie_apoyable
from app.servicios.comite.modelos import IntegranteComite
from app.servicios.juridico.modelos import PersonaIncumplida
from app.servicios.autenticacion.modelos import Rol, Usuario
from app.servicios.publicacion.modelos import Publicacion
from pruebas.ayudas import borrador, enviar, publicar_si_falta, revisar_todo

PRIORIZACION = {"presupuesto_total": "1000000", "cupos_maximos": 3, "tarifa_por_ha": "8000"}


# ---------- migración ----------

def test_migraciones_desde_base_vacia_coinciden_con_los_modelos():
    """`alembic upgrade head` desde una base vacía; lo que agrega la 0008 coincide con los modelos."""
    base = make_url(os.environ["URL_BASE_DATOS"])
    nombre = "probosque_migracion_completa"
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as con:
        con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        con.execute(text(f'CREATE DATABASE "{nombre}"'))
    entorno = {**os.environ, "URL_BASE_DATOS": base.set(database=nombre).render_as_string(hide_password=False)}
    try:
        r = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=entorno,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        from alembic.autogenerate import compare_metadata
        from alembic.migration import MigrationContext
        from app.modelos import Base
        motor = create_engine(entorno["URL_BASE_DATOS"])
        with motor.connect() as con:
            diferencias = compare_metadata(MigrationContext.configure(con), Base.metadata)
        motor.dispose()
        # Hay diferencias heredadas de migraciones anteriores (no son de esta). Aquí se exige que
        # nada de lo que agrega la 0008 difiera de los modelos.
        propias = {"personas_incumplidas", "dictamenes_juridicos", "puntajes", "priorizaciones",
                   "priorizacion_items", "integrantes_comite", "actas_comite", "votos_comite",
                   "acuerdos_comite", "resultados_publicados", "resultados_items"}
        columnas_nuevas = {("publicaciones", "presupuesto_total"), ("publicaciones", "cupos_maximos"),
                           ("publicaciones", "tarifa_por_ha"), ("solicitudes", "monto_solicitado")}
        for diferencia in diferencias:
            for operacion in (diferencia if isinstance(diferencia, list) else [diferencia]):
                texto = repr(operacion)
                assert not any(f"'{t}'" in texto or f"<{t}>" in texto for t in propias), texto
                assert not any(t in texto and c in texto for t, c in columnas_nuevas), texto
    finally:
        with admin.connect() as con:
            con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        admin.dispose()


# ---------- semillas ----------

@pytest.mark.parametrize("usuario", [
    "unidad.juridica", "finanzas", "solicitante2", "solicitante3", "solicitante4", "solicitante5",
    "solicitante6", "solicitante", "delegacion.toluca", "direccion.general", "direccion.restauracion",
    "coordinador.tecnico", "tecnico.campo", "tecnico.campo2", "tecnico.dictaminador"])
def test_todos_los_usuarios_de_demostracion_inician_sesion(como, usuario):
    assert como(usuario).get("/api/auth/yo").status_code == 200


def test_roles_nuevos_existen():
    sesion = base_datos.nueva_sesion()
    claves = {r.clave for r in sesion.scalars(select(Rol))}
    sesion.close()
    assert {"unidad_juridica", "finanzas"} <= claves


def test_semillas_corridas_dos_veces_no_duplican():
    sesion = base_datos.nueva_sesion()
    try:
        def conteos():
            return (sesion.scalar(select(func.count()).select_from(Usuario)),
                    sesion.scalar(select(func.count()).select_from(Rol)),
                    sesion.scalar(select(func.count()).select_from(IntegranteComite)),
                    sesion.scalar(select(func.count()).select_from(PersonaIncumplida)),
                    sesion.scalar(select(func.count()).select_from(Publicacion)))
        for _ in range(2):
            roles.cargar(sesion)
            comite.cargar(sesion)
            demo.cargar(sesion)
            sesion.flush()
            if _ == 0:
                primera = conteos()
        assert conteos() == primera
        total_integrantes, personas = primera[2], primera[3]
        assert total_integrantes == 5 and personas == 4
        assert sesion.scalar(select(func.count()).select_from(IntegranteComite).where(
            IntegranteComite.ficticio.is_(True))) == 5
        # las convocatorias vigentes de los tres programas traen presupuesto, cupos y tarifa
        vigentes = [p for p in sesion.scalars(select(Publicacion)) if p.presupuesto_total is not None]
        assert {p.programa.clave for p in vigentes} == {
            "capturando_carbono", "plantaciones_sustentables", "restauracion_hidrologico_forestal"}
        assert all(p.cupos_maximos == 3 and p.tarifa_por_ha > 0 for p in vigentes)
    finally:
        sesion.rollback()
        sesion.close()


# ---------- datos de la convocatoria (HU-03) ----------

def test_la_convocatoria_guarda_presupuesto_cupos_y_tarifa(como):
    publicacion = publicar_si_falta(como, "capturando_carbono", priorizacion=PRIORIZACION)
    assert Decimal(publicacion["presupuesto_total"]) == Decimal("1000000.00")
    assert publicacion["cupos_maximos"] == 3 and Decimal(publicacion["tarifa_por_ha"]) == Decimal("8000.00")
    leida = como("direccion.general").get(f"/api/publicaciones/{publicacion['id']}").json()
    assert leida["cupos_maximos"] == 3


def test_la_convocatoria_sin_datos_de_priorizacion_los_deja_nulos(como):
    publicacion = publicar_si_falta(como, "capturando_carbono")
    assert publicacion["presupuesto_total"] is None and publicacion["cupos_maximos"] is None


def test_la_convocatoria_rechaza_valores_negativos(como):
    import io
    from datetime import timedelta
    from app.nucleo.tiempo import fecha_hoy
    from app.semillas.pdf_demo import generar_pdf
    hoy = fecha_hoy()
    r = como("direccion.general").post("/api/publicaciones", data={
        "programa": "capturando_carbono", "titulo": "Negativa", "accion": "borrador",
        "vigencia_inicio": hoy.isoformat(), "vigencia_fin": (hoy + timedelta(days=5)).isoformat(),
        "cupos_maximos": "-1"}, files={"archivo": ("c.pdf", io.BytesIO(generar_pdf("x", ["x"])), "application/pdf")})
    assert r.status_code == 422


# ---------- monto (6.2) ----------

@pytest.mark.parametrize("ha,clave,esperado,tope", [
    ("5", "capturando_carbono", "40000.00", False),
    ("200", "capturando_carbono", "1600000.00", False),
    ("250", "capturando_carbono", "1600000.00", True),
    ("50", "plantaciones_sustentables", "400000.00", False),
    ("51", "restauracion_hidrologico_forestal", "400000.00", True),
    ("0", "capturando_carbono", "0.00", False),
])
def test_calcular_monto_con_topes_por_programa(ha, clave, esperado, tope):
    monto, considerada, aplicado = calcular_monto(Decimal(ha), clave, Decimal("8000"))
    assert monto == Decimal(esperado) and aplicado is tope
    assert considerada == (Decimal("200") if clave == "capturando_carbono" and tope else
                           Decimal("50") if tope else Decimal(ha))


def test_calcular_monto_redondea_half_up_y_usa_decimal():
    monto, _, _ = calcular_monto(Decimal("0.333"), "capturando_carbono", Decimal("8000.15"))
    assert monto == Decimal("2664.05") and isinstance(monto, Decimal)  # 2664.0499... -> 2664.05
    assert calcular_monto(Decimal("0.005"), "capturando_carbono", Decimal("1"))[0] == Decimal("0.01")


def test_calcular_monto_rechaza_negativos():
    from app.nucleo.excepciones import DatosInvalidos
    with pytest.raises(DatosInvalidos):
        calcular_monto(Decimal("-1"), "capturando_carbono", Decimal("1"))


def test_la_recepcion_fija_el_monto_solicitado(como, pdf_valido):
    """HU-07: al recibir, `monto_solicitado` = hectáreas × tarifa de la convocatoria."""
    cliente, solicitud_id = borrador(como, priorizacion=PRIORIZACION)
    enviar(cliente, solicitud_id, pdf_valido)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    assert delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={}).status_code == 200
    from app.servicios.solicitudes.modelos import Solicitud
    sesion = base_datos.nueva_sesion()
    solicitud = sesion.get(Solicitud, solicitud_id)
    assert solicitud.monto_solicitado == Decimal("40000.00")  # 5 ha × $8,000
    assert superficie_apoyable(sesion, solicitud) == Decimal("5")
    sesion.close()


def test_sin_tarifa_el_monto_solicitado_queda_nulo(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})
    from app.servicios.solicitudes.modelos import Solicitud
    sesion = base_datos.nueva_sesion()
    assert sesion.get(Solicitud, solicitud_id).monto_solicitado is None
    sesion.close()


def test_superficie_apoyable_excluye_los_antecedentes_de_anios_previos(como):
    from app.servicios.solicitudes.modelos import Solicitud
    cliente, solicitud_id = borrador(como, "restauracion_hidrologico_forestal")
    sesion = base_datos.nueva_sesion()
    solicitud = sesion.get(Solicitud, solicitud_id)
    from app.servicios.requisitos.servicio import asegurar_catalogo, guardar_superficies
    asegurar_catalogo(sesion)
    guardar_superficies(sesion, solicitud_id, {"superficies": {
        "rhf_modalidad_uno": "3", "rhf_bosques_agua": "2", "rhf_preservacion_2024": "4"}},
        "restauracion_hidrologico_forestal")
    sesion.flush()
    assert superficie_apoyable(sesion, solicitud) == Decimal("5.000")
    sesion.rollback()
    sesion.close()
