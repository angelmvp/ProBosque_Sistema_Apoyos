"""El escenario de demostración (`python -m app.semillas.flujo_demo`) debe seguir funcionando.

Se corre contra la base de pruebas (nunca la de desarrollo) y comprueba los estados que deja en cada programa.
"""
from sqlalchemy import text

from app.nucleo import base_datos
from app.semillas import demo
from app.semillas.flujo_demo import Escenario, ejecutar


def _filas(sql: str) -> list:
    sesion = base_datos.nueva_sesion()
    try:
        return list(sesion.execute(text(sql)).all())
    finally:
        sesion.close()


def test_el_escenario_de_demostracion_deja_solicitudes_en_cada_etapa():
    sesion = base_datos.nueva_sesion()
    demo.cargar(sesion)
    sesion.commit()
    sesion.close()
    Escenario().ejecutar()
    estados = {(p, e): n for p, e, n in _filas(
        "SELECT pr.clave, s.estado, count(*) FROM solicitudes s JOIN programas pr ON pr.id = s.programa_id GROUP BY 1, 2")}
    cc, ps, rhf = "capturando_carbono", "plantaciones_sustentables", "restauracion_hidrologico_forestal"
    assert estados[(cc, "pagada")] == 1 and estados[(cc, "verificada")] == 1 and estados[(cc, "contratada")] == 1
    assert estados[(cc, "lista_espera")] == 1 and estados[(cc, "no_aprobada")] == 1
    assert estados[(cc, "no_procedente")] == 1
    assert estados[(ps, "contratada")] == 1 and estados[(ps, "aprobada")] == 2 and estados[(ps, "lista_espera")] == 2
    assert estados[(ps, "enviada")] == 1 and estados[(ps, "con_faltantes")] == 1
    assert estados[(ps, "dictaminada")] == 1 and estados[(ps, "recibida")] == 2
    assert estados[(rhf, "concluida")] == 3 and estados[(rhf, "lista_espera")] == 2
    assert estados[(rhf, "no_procedente")] == 1
    assert not any(e == "posible_incumplimiento" for _, e in estados)
    assert _filas("SELECT count(*) FROM resultados_publicados")[0][0] == 1  # solo Capturando Carbono publicó
    assert _filas("SELECT count(*) FROM actas_comite WHERE estado = 'emitida'")[0][0] == 3
    assert _filas("SELECT count(*) FROM cierres_convocatoria")[0][0] == 1  # solo RHF se cierra
    assert _filas("SELECT count(*) FROM contratos WHERE estado = 'firmado'")[0][0] == 7
    assert _filas("SELECT count(*) FROM cuentas_bancarias")[0][0] == 1  # HU-19: la CC contratada
    # Con solicitudes ya cargadas no se vuelve a ejecutar ni duplica nada.
    assert ejecutar() == 1
    assert _filas("SELECT count(*) FROM solicitudes")[0][0] == 24
