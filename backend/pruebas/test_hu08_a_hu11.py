"""HU-08 a HU-11: faltantes con plazo, visitas y diagnóstico, polígono y dictamen técnico."""
import io
import math
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.nucleo import base_datos
from app.servicios.catalogo.modelos import Programa
from app.servicios.solicitudes.modelos import Solicitud
from pruebas.ayudas import borrador, enviar, revisar_todo, validar_poligono

FOTO = b"\x89PNG\r\n\x1a\n" + b"0" * 64
LAT, LON = 19.29, -99.65


def cuadro(hectareas: float, lat=LAT, lon=LON):
    """Vértices de un cuadrado de la superficie pedida (≈)."""
    lado = math.sqrt(hectareas * 10_000)
    dlat = lado / 111_195
    dlon = lado / (111_195 * math.cos(math.radians(lat)))
    return [{"lat": lat, "lon": lon}, {"lat": lat, "lon": lon + dlon},
            {"lat": lat + dlat, "lon": lon + dlon}, {"lat": lat + dlat, "lon": lon}]


def _recibida(como, pdf, programa="capturando_carbono"):
    cliente, solicitud_id = borrador(como, programa)
    enviar(cliente, solicitud_id, pdf)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    r = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})
    assert r.status_code == 200, r.text
    return cliente, solicitud_id


def _con_faltante(como, pdf):
    """Solicitud enviada donde la Delegación rechaza un documento (✗) y registra faltantes."""
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    r = delegacion.put(f"/api/recepcion/solicitudes/{solicitud_id}/documentos/identificacion/revision",
                       json={"resultado": "no_cumple", "observacion": "Ilegible"})
    assert r.status_code == 200, r.text
    r = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={"observacion": "Reponer"})
    assert r.status_code == 200 and r.json()["estado"] == "con_faltantes", r.text
    return cliente, delegacion, solicitud_id


def _subir(cliente, solicitud_id, requisito, pdf):
    return cliente.post(f"/api/solicitudes/{solicitud_id}/documentos", data={"requisito": requisito},
                        files={"archivo": ("nuevo.pdf", io.BytesIO(pdf), "application/pdf")})


# ===================== HU-08 =====================

def test_dias_habiles_omiten_fines_de_semana_e_inhabiles():
    from app.servicios.seguimiento.plazos import dias_habiles_restantes, sumar_dias_habiles
    viernes = date(2026, 12, 4)
    assert sumar_dias_habiles(viernes, 1, set()) == date(2026, 12, 7)  # lunes
    assert sumar_dias_habiles(viernes, 1, {date(2026, 12, 7)}) == date(2026, 12, 8)
    assert sumar_dias_habiles(viernes, 10, set()) == date(2026, 12, 18)
    assert dias_habiles_restantes(viernes, date(2026, 12, 8), set()) == 2
    assert dias_habiles_restantes(date(2026, 12, 9), date(2026, 12, 8), set()) == -1


def test_hu08_ca1_faltantes_con_fecha_limite_y_correo(como, pdf_valido):
    cliente, delegacion, solicitud_id = _con_faltante(como, pdf_valido)
    detalle = cliente.get(f"/api/seguimiento/solicitudes/{solicitud_id}/requerimiento").json()
    req = detalle["requerimiento"]
    assert req["estado"] == "abierto" and req["plazo_dias_habiles"] == 10
    assert [f["clave"] for f in req["faltantes"]] == ["identificacion"]
    assert req["faltantes"][0]["motivo"] == "Ilegible"
    assert date.fromisoformat(req["fecha_limite"]) > date.today()
    assert date.fromisoformat(req["fecha_limite"]).weekday() < 5  # cae en día hábil
    avisos = cliente.get("/api/seguimiento/notificaciones").json()
    aviso = next(a for a in avisos if a["tipo"] == "faltantes")
    assert "Identificación" in aviso["cuerpo"] or "identificación" in aviso["cuerpo"].lower()
    assert req["fecha_limite"][8:10] in aviso["cuerpo"]
    assert aviso["cuerpo"].count("/") >= 2  # trae la fecha límite dd/mm/aaaa


def test_hu08_el_calendario_de_inhabiles_mueve_la_fecha_limite(como, pdf_valido):
    director = como("direccion.general")
    for dia in range(1, 40):
        fecha = date.today() + timedelta(days=dia)
        if fecha.weekday() < 5:
            assert director.put("/api/seguimiento/dias-inhabiles",
                                json={"fecha": fecha.isoformat(), "descripcion": "Puente"}).status_code == 200
    cliente, _, solicitud_id = _con_faltante(como, pdf_valido)
    req = cliente.get(f"/api/seguimiento/solicitudes/{solicitud_id}/requerimiento").json()["requerimiento"]
    # todos los días hábiles próximos están bloqueados: la fecha límite se va más allá de 40 días
    assert date.fromisoformat(req["fecha_limite"]) > date.today() + timedelta(days=39)


def test_hu08_reponer_documentos_y_reenviar(como, pdf_valido):
    cliente, delegacion, solicitud_id = _con_faltante(como, pdf_valido)
    # sin reponer no se puede reenviar
    r = cliente.post(f"/api/seguimiento/solicitudes/{solicitud_id}/reenviar")
    assert r.status_code == 422
    # un documento ya aceptado (✓) no se puede cambiar
    assert _subir(cliente, solicitud_id, "curp", pdf_valido).status_code == 409
    assert _subir(cliente, solicitud_id, "identificacion", pdf_valido).status_code == 200
    r = cliente.post(f"/api/seguimiento/solicitudes/{solicitud_id}/reenviar")
    assert r.status_code == 200 and r.json()["estado_solicitud"] == "enviada"
    detalle = delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}").json()
    ident = next(d for d in detalle["documentos"] if d["clave"] == "identificacion")
    assert ident["resultado"] is None  # el documento nuevo vuelve a revisarse
    assert detalle["requerimiento"]["estado"] == "cumplido"
    # la delegación revisa y ya puede dar folio
    revisar_todo(delegacion, solicitud_id)
    r = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})
    assert r.json()["estado"] == "recibida" and r.json()["folio"]


def test_hu08_ca2_plazo_vencido_desecha_la_solicitud(como, pdf_valido, monkeypatch):
    cliente, delegacion, solicitud_id = _con_faltante(como, pdf_valido)
    fila = delegacion.get("/api/seguimiento/plazos").json()[0]
    assert fila["situacion"] in {"en_plazo", "por_vencer"} and fila["dias_restantes"] >= 1
    limite = date.fromisoformat(fila["fecha_limite"])
    from app.servicios.seguimiento import requerimientos
    monkeypatch.setattr(requerimientos, "fecha_hoy", lambda: limite + timedelta(days=1))
    r = delegacion.post("/api/seguimiento/vencimientos")
    assert r.status_code == 200 and r.json()["desechadas"][0]["estado"] == "desechada"
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "desechada"
    assert _subir(cliente, solicitud_id, "identificacion", pdf_valido).status_code == 409
    assert cliente.post(f"/api/seguimiento/solicitudes/{solicitud_id}/reenviar").status_code == 409
    assert delegacion.get("/api/seguimiento/plazos").json()[0]["situacion"] == "vencido"
    assert any(a["tipo"] == "vencimiento" for a in cliente.get("/api/seguimiento/notificaciones").json())


def test_hu08_el_vencimiento_se_aplica_al_consultar_aunque_nadie_lo_procese(como, pdf_valido, monkeypatch):
    cliente, delegacion, solicitud_id = _con_faltante(como, pdf_valido)
    limite = date.fromisoformat(
        cliente.get(f"/api/seguimiento/solicitudes/{solicitud_id}/requerimiento").json()["requerimiento"]["fecha_limite"])
    from app.servicios.seguimiento import requerimientos
    monkeypatch.setattr(requerimientos, "fecha_hoy", lambda: limite + timedelta(days=3))
    estado = cliente.get(f"/api/seguimiento/solicitudes/{solicitud_id}/requerimiento").json()
    assert estado["estado_solicitud"] == "desechada" and estado["requerimiento"]["situacion"] == "vencido"


def test_hu08_permisos(como, pdf_valido):
    cliente, delegacion, solicitud_id = _con_faltante(como, pdf_valido)
    assert cliente.get("/api/seguimiento/plazos").status_code == 403
    assert delegacion.get(f"/api/seguimiento/solicitudes/{solicitud_id}/requerimiento").status_code == 403
    assert delegacion.put("/api/seguimiento/dias-inhabiles",
                          json={"fecha": "2026-12-25"}).status_code == 403


# ===================== HU-09 =====================
# Corrección del profesor: la visita no se programa a mano. Al generar el folio, la solicitud entra
# sola a una cola FIFO (orden de folio) con la persona técnica de campo menos cargada.

def _visita_de(como, solicitud_id):
    return next(v for v in como("coordinador.tecnico").get("/api/visitas").json()
                if v["solicitud_id"] == solicitud_id and v["estado"] == "programada")


def test_hu09_ca1_asignacion_automatica_diagnostico_y_expediente(como, pdf_valido):
    """HU-09-CA-1: con el folio, la visita se asigna sola; el técnico diagnostica y lo liga al expediente."""
    cliente, solicitud_id = _recibida(como, pdf_valido)
    visita = _visita_de(como, solicitud_id)
    assert visita["lugar_en_cola"] == 1 and visita["tecnico_correo"].startswith("tecnico.campo")
    assert any(a["tipo"] == "visita" for a in cliente.get("/api/seguimiento/notificaciones").json())
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "en_visita"
    tecnico = como(visita["tecnico_correo"].split("@")[0])
    assert [v["id"] for v in tecnico.get("/api/visitas").json()] == [visita["id"]]
    # sin diagnóstico ni evidencia no se puede cerrar
    assert tecnico.post(f"/api/visitas/{visita['id']}/cerrar").status_code == 422
    r = tecnico.put(f"/api/visitas/{visita['id']}/diagnostico", json={
        "cobertura": "Media", "accesibilidad": "Buena", "observaciones": "Sin novedad"})
    assert r.status_code == 200
    r = tecnico.post(f"/api/visitas/{visita['id']}/evidencias",
                     files={"archivo": ("foto.png", io.BytesIO(FOTO), "image/png")})
    assert r.status_code == 200 and len(r.json()["evidencias"]) == 1
    r = tecnico.post(f"/api/visitas/{visita['id']}/cerrar")
    assert r.status_code == 200 and r.json()["estado"] == "realizada" and r.json()["cerrada_en"]
    expedientes = como("direccion.general").get("/api/expedientes").json()
    detalle = como("direccion.general").get(f"/api/expedientes/{expedientes[0]['id']}").json()
    tipos = [d["tipo"] for d in detalle["documentos"]]
    assert "diagnostico_visita" in tipos and "evidencia_visita" in tipos
    assert expedientes[0]["estado"] == "diagnosticado"
    # una visita cerrada ya no se modifica ni sale de la cola
    assert tecnico.put(f"/api/visitas/{visita['id']}/diagnostico",
                       json={"cobertura": "Densa"}).status_code == 409
    cerrada = next(v for v in como("coordinador.tecnico").get("/api/visitas").json() if v["id"] == visita["id"])
    assert cerrada["lugar_en_cola"] is None


def test_hu09_cola_fifo_reparte_entre_tecnicos_y_sin_programacion_manual(como, pdf_valido):
    _, primera = _recibida(como, pdf_valido)
    cliente, segunda = borrador(como, usuario="solicitante2")
    enviar(cliente, segunda, pdf_valido)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, segunda)
    assert delegacion.post(f"/api/recepcion/solicitudes/{segunda}/recibir", json={}).status_code == 200
    cola = como("coordinador.tecnico").get("/api/visitas").json()
    assert [(v["solicitud_id"], v["lugar_en_cola"]) for v in cola] == [(primera, 1), (segunda, 2)]
    assert cola[0]["tecnico_id"] != cola[1]["tecnico_id"]  # se turnan entre técnicos
    # cada técnico ve solo las suyas
    for visita in cola:
        propias = como(visita["tecnico_correo"].split("@")[0]).get("/api/visitas").json()
        assert [v["id"] for v in propias] == [visita["id"]]
    # ya no existe la programación manual
    assert como("coordinador.tecnico").post("/api/visitas", json={}).status_code == 405
    assert len(como("coordinador.tecnico").get("/api/visitas/tecnicos").json()) >= 2


def test_hu09_sin_folio_no_entra_a_la_cola(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    assert como("coordinador.tecnico").get("/api/visitas").json() == []


def test_hu09_ca2_visita_no_realizada_regresa_sola_a_la_cola(como, pdf_valido):
    """HU-09-CA-2: se registra la causa y la solicitud vuelve a la cola sin programarla a mano."""
    cliente, solicitud_id = _recibida(como, pdf_valido)
    visita = _visita_de(como, solicitud_id)
    tecnico = como(visita["tecnico_correo"].split("@")[0])
    assert tecnico.post(f"/api/visitas/{visita['id']}/no-realizada", json={"causa": " "}).status_code == 422
    r = tecnico.post(f"/api/visitas/{visita['id']}/no-realizada", json={"causa": "Lluvia intensa"})
    assert r.status_code == 200 and r.json()["estado"] == "no_realizada"
    nueva = _visita_de(como, solicitud_id)
    assert nueva["id"] != visita["id"] and nueva["lugar_en_cola"] == 1
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "en_visita"


def test_hu09_reasignar_pasa_la_visita_a_otro_tecnico_sin_perder_su_lugar(como, pdf_valido):
    """Supuesto del equipo: si el técnico falta, la Coordinación reasigna la visita a otro disponible."""
    cliente, solicitud_id = _recibida(como, pdf_valido)
    visita = _visita_de(como, solicitud_id)
    coordinador = como("coordinador.tecnico")
    r = coordinador.post(f"/api/visitas/{visita['id']}/reasignar")
    assert r.status_code == 200 and r.json()["reasignada"] is True
    nueva = r.json()["visita"]
    assert nueva["id"] == visita["id"] and nueva["tecnico_id"] != visita["tecnico_id"]
    assert nueva["lugar_en_cola"] == visita["lugar_en_cola"]
    # el técnico anterior ya no la ve; solo la Coordinación reasigna
    assert como(visita["tecnico_correo"].split("@")[0]).get(f"/api/visitas/{visita['id']}").status_code == 403
    assert como(nueva["tecnico_correo"].split("@")[0]).post(
        f"/api/visitas/{visita['id']}/reasignar").status_code == 403
    # sin otro técnico activo, la visita sigue en cola con el mismo
    sesion = base_datos.nueva_sesion()
    from app.servicios.autenticacion.modelos import Usuario
    otro = sesion.scalar(select(Usuario).where(Usuario.id == visita["tecnico_id"]))
    otro.activo = False
    sesion.commit()
    sesion.close()
    r = coordinador.post(f"/api/visitas/{visita['id']}/reasignar")
    assert r.status_code == 200 and r.json()["reasignada"] is False
    assert r.json()["visita"]["tecnico_id"] == nueva["tecnico_id"]


def test_hu09_permisos_y_alcance(como, pdf_valido):
    cliente, solicitud_id = _recibida(como, pdf_valido)
    visita = _visita_de(como, solicitud_id)
    assert cliente.get("/api/visitas").status_code == 403
    assert como("coordinador.tecnico").put(f"/api/visitas/{visita['id']}/diagnostico",
                                           json={}).status_code == 403
    # la delegación de la solicitud puede diagnosticar
    r = como("delegacion.toluca").put(f"/api/visitas/{visita['id']}/diagnostico",
                                      json={"cobertura": "Baja", "accesibilidad": "Regular"})
    assert r.status_code == 200
    asignado = visita["tecnico_correo"].split("@")[0]
    otro = "tecnico.campo2" if asignado == "tecnico.campo" else "tecnico.campo"
    assert como(asignado).put(f"/api/visitas/{visita['id']}/diagnostico",
                              json={"cobertura": "Inventada"}).status_code == 422
    assert como(otro).get(f"/api/visitas/{visita['id']}").status_code == 403


# ===================== HU-10 =====================

def test_hu10_ca1_guarda_poligono_y_superficie(como, pdf_valido):
    cliente, solicitud_id = _recibida(como, pdf_valido)
    tecnico = como("tecnico.campo")
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(5)})
    assert r.status_code == 200, r.text
    datos = r.json()
    assert abs(datos["superficie_calculada_ha"] - 5) < 0.05
    assert datos["elegible"] is True and datos["coincide_con_declarada"] is True
    assert tecnico.get(f"/api/poligonos/solicitudes/{solicitud_id}").json()["poligono"]["elegible"]
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "poligono_registrado"
    # se puede corregir (actualiza, no duplica)
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(4)})
    assert abs(r.json()["superficie_calculada_ha"] - 4) < 0.05 and r.json()["coincide_con_declarada"] is False


def test_hu10_ca2_menos_de_un_cuarto_de_hectarea_en_rhf_no_es_elegible(como, pdf_valido):
    cliente, solicitud_id = _recibida(como, pdf_valido)
    sesion = base_datos.nueva_sesion()
    rhf = sesion.scalar(select(Programa).where(Programa.clave == "restauracion_hidrologico_forestal"))
    sesion.get(Solicitud, solicitud_id).programa_id = rhf.id
    sesion.commit()
    sesion.close()
    tecnico = como("tecnico.campo")
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(0.2)})
    assert r.status_code == 200
    assert r.json()["elegible"] is False and "0.25" in r.json()["motivo"]
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "no_elegible"
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(0.3)})
    assert r.json()["elegible"] is True


def test_hu10_validaciones_del_poligono(como, pdf_valido):
    cliente, solicitud_id = _recibida(como, pdf_valido)
    tecnico = como("tecnico.campo")
    url = f"/api/poligonos/solicitudes/{solicitud_id}"
    assert tecnico.put(url, json={"vertices": cuadro(5)[:2]}).status_code == 422
    assert tecnico.put(url, json={"vertices": [{"lat": 40.0, "lon": -99.0}] * 3}).status_code == 422
    corbata = [cuadro(5)[0], cuadro(5)[2], cuadro(5)[1], cuadro(5)[3]]
    r = tecnico.put(url, json={"vertices": corbata})
    assert r.status_code == 422 and "cruza" in r.json()["mensaje"]
    assert tecnico.get(url).json()["poligono"] is None


def test_hu10_carga_de_archivo_de_coordenadas(como, pdf_valido):
    tecnico = como("tecnico.campo")
    texto = "lat,lon\n19.29,-99.65\n19.29;-99.64\n19.30\t-99.64\n"
    r = tecnico.post("/api/poligonos/coordenadas",
                     files={"archivo": ("pred.csv", io.BytesIO(texto.encode()), "text/csv")})
    assert r.status_code == 200 and len(r.json()["vertices"]) == 3
    r = tecnico.post("/api/poligonos/coordenadas",
                     files={"archivo": ("mal.csv", io.BytesIO(b"19.29,-99.65\nabc,def\n"), "text/csv")})
    assert r.status_code == 422


def test_hu10_requiere_folio_y_permiso(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    tecnico = como("tecnico.campo")
    assert tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}",
                       json={"vertices": cuadro(5)}).status_code == 409
    assert cliente.put(f"/api/poligonos/solicitudes/{solicitud_id}",
                       json={"vertices": cuadro(5)}).status_code == 403
    assert como("coordinador.tecnico").get("/api/poligonos/pendientes").status_code == 403


# ===================== HU-10.5 (corrección del profesor) =====================

VALIDAR = {"decision": "validar", "zona_correcta": True, "trazo_correcto": True}


def test_hu10_5_ca1_la_delegacion_valida_el_poligono_antes_del_dictamen(como, pdf_valido):
    """HU-10.5-CA-1: el polígono levantado espera la validación de la Delegación (zona y trazo); sin ella
    el dictamen técnico no se emite y, al validarlo, pasa al dictaminador."""
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, validar=False)
    dictaminador = como("tecnico.dictaminador")
    ctx = dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]
    assert not ctx["expediente_completo"] and any("Delegación" in p for p in ctx["pendientes"])
    assert dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS).status_code == 409
    delegacion = como("delegacion.toluca")
    fila = next(f for f in delegacion.get("/api/poligonos/pendientes").json() if f["solicitud_id"] == solicitud_id)
    assert fila["poligono"]["validacion"] == "pendiente"
    url = f"/api/poligonos/solicitudes/{solicitud_id}/validacion"
    # los dos puntos son obligatorios para validar
    r = delegacion.post(url, json={**VALIDAR, "trazo_correcto": False})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "trazo_correcto"
    r = delegacion.post(url, json=VALIDAR)
    assert r.status_code == 200, r.text
    validacion = r.json()["validacion"]
    assert validacion["estado"] == "validado" and validacion["validado_por"] and validacion["validado_en"]
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "poligono_validado"
    assert dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]["expediente_completo"]
    assert dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS).status_code == 200
    # ya dictaminada, no se vuelve a validar
    assert delegacion.post(url, json=VALIDAR).status_code == 409


def test_hu10_5_ca2_la_delegacion_devuelve_el_poligono_al_tecnico(como, pdf_valido):
    """HU-10.5-CA-2: la Delegación devuelve el polígono con observaciones; el técnico lo corrige y vuelve
    a esperar la validación."""
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, validar=False)
    delegacion = como("delegacion.toluca")
    url = f"/api/poligonos/solicitudes/{solicitud_id}/validacion"
    assert delegacion.post(url, json={"decision": "devolver"}).status_code == 422  # sin observaciones
    r = delegacion.post(url, json={"decision": "devolver", "zona_correcta": True,
                                   "observaciones": "El trazo incluye el camino vecinal del lado norte."})
    assert r.status_code == 200 and r.json()["validacion"]["estado"] == "devuelto"
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "poligono_devuelto"
    ctx = como("tecnico.dictaminador").get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]
    assert any("devolvió" in p for p in ctx["pendientes"])
    tecnico = como(_visita_de(como, solicitud_id)["tecnico_correo"].split("@")[0])
    datos = tecnico.get(f"/api/poligonos/solicitudes/{solicitud_id}").json()["poligono"]
    assert "camino vecinal" in datos["validacion"]["observaciones"]
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(5)})
    assert r.status_code == 200 and r.json()["validacion"]["estado"] == "pendiente"
    assert como("direccion.general").get("/api/expedientes").json()[0]["estado"] == "poligono_registrado"


def test_hu10_5_ca3_desactivada_el_poligono_pasa_directo_al_dictamen(como, pdf_valido, monkeypatch):
    """HU-10.5-CA-3: con VALIDACION_POLIGONO_ACTIVA=false no se pide la validación de la Delegación."""
    from app.nucleo.configuracion import obtener_configuracion
    monkeypatch.setattr(obtener_configuracion(), "validacion_poligono_activa", False)
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, validar=False)
    dictaminador = como("tecnico.dictaminador")
    assert dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]["expediente_completo"]
    assert como("delegacion.toluca").post(f"/api/poligonos/solicitudes/{solicitud_id}/validacion",
                                          json=VALIDAR).status_code == 409
    assert dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS).status_code == 200


def test_hu10_5_ca4_la_delegacion_consulta_datos_documentos_y_expediente(como, pdf_valido):
    """HU-10.5-CA-4: quien valida ve lo registrado, la identificación y los documentos del predio y llega al
    expediente; quien no valida no recibe esos datos."""
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, validar=False)
    delegacion = como("delegacion.toluca")
    datos = delegacion.get(f"/api/poligonos/solicitudes/{solicitud_id}").json()
    assert datos["expediente_id"] and datos["registro"]["curp"] and datos["registro"]["domicilio"]
    documentos = {d["clave"]: d for d in datos["documentos"]}
    assert {"identificacion", "propiedad"} <= set(documentos) and "curp" not in documentos
    assert delegacion.get(documentos["identificacion"]["url_archivo"]).status_code == 200
    tecnico = como("tecnico.campo")
    assert "registro" not in tecnico.get(f"/api/poligonos/solicitudes/{solicitud_id}").json()
    assert tecnico.get(documentos["identificacion"]["url_archivo"]).status_code == 403


def test_hu10_5_solo_la_delegacion_valida(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, validar=False)
    url = f"/api/poligonos/solicitudes/{solicitud_id}/validacion"
    for usuario in ("tecnico.campo", "tecnico.dictaminador", "coordinador.tecnico"):
        assert como(usuario).post(url, json=VALIDAR).status_code == 403


# ===================== HU-11 =====================

def _expediente_completo(como, pdf, hectareas=5, validar=True):
    cliente, solicitud_id = _recibida(como, pdf)
    visita = _visita_de(como, solicitud_id)
    visita_id = visita["id"]
    tecnico = como(visita["tecnico_correo"].split("@")[0])
    tecnico.put(f"/api/visitas/{visita_id}/diagnostico", json={"cobertura": "Media", "accesibilidad": "Buena"})
    tecnico.post(f"/api/visitas/{visita_id}/evidencias",
                 files={"archivo": ("foto.png", io.BytesIO(FOTO), "image/png")})
    assert tecnico.post(f"/api/visitas/{visita_id}/cerrar").status_code == 200
    assert tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}",
                       json={"vertices": cuadro(hectareas)}).status_code == 200
    if validar:
        validar_poligono(como, solicitud_id)
    return cliente, solicitud_id


BUENOS = {"criterios": {"zona_elegible": True, "vegetacion_acorde": True},
          "resultado": "procede", "fundamento": "Cumple los criterios técnicos de las reglas de operación."}


def test_hu11_ca1_emite_dictamen_con_resultado_fundamento_y_fecha(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido)
    dictaminador = como("tecnico.dictaminador")
    ctx = dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]
    assert ctx["expediente_completo"] and ctx["automaticos"] == {
        "superficie_coincide": True, "evidencia_fotografica": True}
    r = dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS)
    assert r.status_code == 200, r.text
    dictamen = r.json()["dictamen"]
    assert dictamen["estado"] == "emitido" and dictamen["resultado"] == "procede"
    assert dictamen["fundamento"] and dictamen["emitido_en"]
    pdf = dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}/archivo")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert pdf.headers["content-disposition"].startswith("inline")
    expediente = como("direccion.general").get("/api/expedientes").json()[0]
    assert expediente["estado"] == "dictaminado"
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "dictaminada"
    # inmutable
    assert dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir",
                             json=BUENOS).status_code == 409
    fila = como("direccion.restauracion").get("/api/dictamenes").json()["dictamenes"][0]
    assert fila["estado"] == "emitido" and fila["resultado"] == "procede"


def test_hu11_ca2_si_ya_recibe_otro_pago_ambiental_resultado_no_favorable(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido)
    dictaminador = como("tecnico.dictaminador")
    entrada = {**BUENOS, "criterios": {**BUENOS["criterios"], "recibe_otro_pago_ambiental": True}}
    r = dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=entrada)
    assert r.status_code == 200, r.text
    dictamen = r.json()["dictamen"]
    assert dictamen["resultado"] == "no_procede"  # aunque se eligió «procede»
    assert "servicios ambientales" in dictamen["restriccion"]


def test_hu11_no_emite_con_expediente_incompleto(como, pdf_valido):
    cliente, solicitud_id = _recibida(como, pdf_valido)
    dictaminador = como("tecnico.dictaminador")
    ctx = dictaminador.get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()["contexto"]
    assert not ctx["expediente_completo"] and len(ctx["pendientes"]) == 2
    r = dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS)
    assert r.status_code == 409 and "visita" in r.json()["mensaje"]


def test_hu11_validaciones_de_resultado_y_fundamento(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido, hectareas=5)
    dictaminador = como("tecnico.dictaminador")
    url = f"/api/dictamenes/solicitudes/{solicitud_id}/emitir"
    assert dictaminador.post(url, json={**BUENOS, "fundamento": ""}).status_code == 422
    assert dictaminador.post(url, json={**BUENOS, "resultado": ""}).status_code == 422
    # no procede si falla un criterio
    r = dictaminador.post(url, json={**BUENOS, "criterios": {"zona_elegible": False,
                                                            "vegetacion_acorde": True}})
    assert r.status_code == 422 and "zona elegible" in r.json()["campos"][0]["mensaje"].lower()
    # sí puede emitirse como «no procede» con fundamento
    r = dictaminador.post(url, json={**BUENOS, "resultado": "no_procede",
                                     "criterios": {"zona_elegible": False, "vegetacion_acorde": True}})
    assert r.status_code == 200 and r.json()["dictamen"]["resultado"] == "no_procede"


def test_hu11_borrador_y_permisos(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido)
    dictaminador = como("tecnico.dictaminador")
    r = dictaminador.put(f"/api/dictamenes/solicitudes/{solicitud_id}/borrador", json={
        "criterios": {"zona_elegible": True}, "observaciones": "Pendiente de revisar vegetación"})
    assert r.status_code == 200 and r.json()["dictamen"]["estado"] == "borrador"
    assert como("direccion.restauracion").get(f"/api/dictamenes/solicitudes/{solicitud_id}").status_code == 200
    # la Dirección consulta pero no emite; el solicitante no entra
    assert como("direccion.restauracion").post(
        f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS).status_code == 403
    assert cliente.get("/api/dictamenes").status_code == 403
