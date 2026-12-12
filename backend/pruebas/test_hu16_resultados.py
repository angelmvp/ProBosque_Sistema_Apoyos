"""HU-16: publicación de resultados con listados elegidos, nombre censurado y consulta pública."""
import json

from app.servicios.resultados.servicio import censurar_nombre
from pruebas.ayudas import hasta_acta, hasta_factible, publicar_si_falta

NO_PROCEDENTE = {"resultado": "no_procedente", "motivo": "Tiene un adeudo vigente con PROBOSQUE."}


def _url(publicacion_id, sufijo=""):
    return f"/api/resultados/convocatorias/{publicacion_id}{sufijo}"


def _publico(publicacion_id, sufijo=""):
    return f"/api/publico/resultados/{publicacion_id}{sufijo}"


def _publicar(como, publicacion_id, listados=None):
    return como("direccion.restauracion").post(_url(publicacion_id, "/publicar"), json={"listados": listados})


def test_censurar_nombre_conserva_primera_y_ultima_letra():
    assert censurar_nombre("María López") == "M***a L***z"
    assert censurar_nombre("De la Cruz") == "D*** l*** C***z"
    assert censurar_nombre("") == ""


def test_hu16_ca1_los_listados_autorizados_aparecen_en_el_portal_con_fecha(como, cliente, pdf_valido):
    """HU-16-CA-1: con el acta emitida, al publicar los listados aparecen con su fecha de publicación."""
    publicacion_id, (a, b, c, d) = hasta_acta(como, pdf_valido)
    r = _publicar(como, publicacion_id)
    assert r.status_code == 200, r.text
    assert r.json()["publicado"] is True
    portal = cliente.get("/api/publico/resultados").json()["convocatorias"]
    assert [x["id"] for x in portal] == [publicacion_id]
    detalle = cliente.get(_publico(publicacion_id)).json()
    assert detalle["fecha_emision"] and detalle["publicado_en"]
    assert detalle["conteos"] == {"aprobados": 3, "lista_espera": 1, "no_procedentes": 0}
    espera = [i for i in detalle["items"] if i["listado"] == "lista_espera"]
    assert espera[0]["lugar_lista_espera"] == 1 and espera[0]["estado_texto"] == "Lista de espera"


def test_hu16_ca2_sin_acta_emitida_el_sistema_lo_impide(como, pdf_valido):
    """HU-16-CA-2: sin listados autorizados por el comité no se publica."""
    hasta_acta(como, pdf_valido)
    # Otra convocatoria sin propuesta ni acta.
    otra_id = publicar_si_falta(como, programa="plantaciones_sustentables", pdf=pdf_valido)["id"]
    r = _publicar(como, otra_id)
    assert r.status_code == 409
    assert "acta" in json.dumps(r.json(), ensure_ascii=False).lower()
    assert como("direccion.restauracion").post(_url(otra_id, "/vista-previa"), json={}).status_code == 409


def test_hu16_ca3_solo_salen_los_listados_elegidos(como, cliente, pdf_valido):
    """HU-16-CA-3."""
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    r = _publicar(como, publicacion_id, ["aprobados"])
    assert r.status_code == 200, r.text
    detalle = cliente.get(_publico(publicacion_id)).json()
    assert detalle["listados"] == ["aprobados"]
    assert {i["listado"] for i in detalle["items"]} == {"aprobados"}
    assert detalle["conteos"] == {"aprobados": 3, "lista_espera": 0, "no_procedentes": 0}


def test_hu16_ca4_ninguna_respuesta_publica_trae_nombre_completo_curp_montos_ni_motivos(como, cliente, pdf_valido):
    """HU-16-CA-4: el nombre va censurado y no hay CURP ni montos; los no procedentes salen sin motivo."""
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    hasta_factible(como, pdf_valido, usuario="solicitante5", dictamen_juridico=NO_PROCEDENTE,
                   curp="BBBB000000HDFCCC02")
    assert _publicar(como, publicacion_id).status_code == 200
    respuestas = [cliente.get("/api/publico/resultados"), cliente.get(_publico(publicacion_id))]
    detalle = respuestas[1].json()
    assert detalle["conteos"]["no_procedentes"] == 1
    for r in respuestas:
        cuerpo = r.json()
        cuerpo.pop("nota", None)  # el aviso de privacidad nombra lo que NO se publica
        texto = json.dumps(cuerpo, ensure_ascii=False).lower()
        for prohibido in ("sofía", "prueba ejemplo", "aaaa000000", "bbbb000000", "monto", "motivo", "adeudo",
                          "correo", "@probosque"):
            assert prohibido not in texto, prohibido
    assert all("***" in i["nombre"] for i in detalle["items"])
    assert all(set(i) == {"listado", "folio", "programa", "nombre", "fecha_solicitud", "estado", "estado_texto",
                          "lugar_lista_espera"} for i in detalle["items"])


def test_hu16_ca5_se_publica_una_sola_vez_y_no_se_edita(como, pdf_valido):
    """HU-16-CA-5."""
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    assert _publicar(como, publicacion_id, ["aprobados"]).status_code == 200
    assert _publicar(como, publicacion_id).status_code == 409
    direccion = como("direccion.restauracion")
    assert direccion.put(_url(publicacion_id, "/publicar"), json={"listados": ["aprobados"]}).status_code == 405
    assert direccion.delete(_url(publicacion_id)).status_code in (404, 405)


def test_hu16_ca6_se_consulta_sin_sesion_y_se_descarga_en_pdf(como, cliente, pdf_valido):
    """HU-16-CA-6."""
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    assert cliente.get(_publico(publicacion_id)).status_code == 404  # todavía no se publica
    assert cliente.get(_publico(publicacion_id, "/pdf")).status_code == 404
    _publicar(como, publicacion_id)
    assert cliente.get(_publico(publicacion_id)).status_code == 200
    r = cliente.get(_publico(publicacion_id, "/pdf"))
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content[:4] == b"%PDF"
    assert cliente.get(_publico(publicacion_id, "/pdf"), params={"descargar": True}).headers[
        "content-disposition"].startswith("attachment")


def test_hu16_listados_invalidos_y_vista_previa(como, pdf_valido):
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    direccion = como("direccion.restauracion")
    assert direccion.post(_url(publicacion_id, "/publicar"), json={"listados": []}).status_code == 422
    assert direccion.post(_url(publicacion_id, "/publicar"), json={"listados": ["otros"]}).status_code == 422
    previa = direccion.post(_url(publicacion_id, "/vista-previa"), json={"listados": ["lista_espera"]})
    assert previa.status_code == 200 and previa.json()["conteos"]["lista_espera"] == 1
    assert direccion.get(_url(publicacion_id)).json()["publicado"] is False  # la vista previa no publica


def test_hu16_permisos(como, cliente, pdf_valido):
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    assert cliente.post(_url(publicacion_id, "/publicar"), json={}).status_code == 401
    for usuario in ("solicitante", "unidad.juridica", "tecnico.dictaminador", "finanzas"):
        cliente_rol = como(usuario)
        assert cliente_rol.post(_url(publicacion_id, "/publicar"), json={}).status_code == 403, usuario
        assert cliente_rol.get("/api/resultados/convocatorias").status_code == 403, usuario
    assert como("direccion.general").get("/api/resultados/convocatorias").status_code == 200
    assert _publicar(como, publicacion_id).status_code == 200
