"""HU-10: polígono georreferenciado del predio y validación de condiciones."""
import math
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos
from app.servicios.bitacora.servicio import registrar
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.seguimiento import expediente as exp
from app.servicios.seguimiento import zona as zonas
from app.servicios.seguimiento.modelos import Poligono
from app.servicios.solicitudes.modelos import Solicitud

RADIO_TIERRA_M = 6371008.8
# Superficie mínima por programa (ha). Solo RHF está definido en las reglas; el resto, por confirmar.
MINIMOS_HA = {"restauracion_hidrologico_forestal": 0.25}
TOLERANCIA_DECLARADA = 0.10  # diferencia aceptada contra la superficie declarada (por confirmar)
LIMITES_MEXICO = (14.0, 33.5, -119.0, -86.0)  # lat mín, lat máx, lon mín, lon máx


def parsear_coordenadas(texto: str) -> list[dict]:
    """Acepta renglones «lat,lon» (coma, punto y coma, tabulador o espacio). Ignora encabezados."""
    vertices = []
    for numero, renglon in enumerate(texto.splitlines(), start=1):
        renglon = renglon.strip()
        if not renglon:
            continue
        partes = [p for p in re.split(r"[,;\t ]+", renglon) if p]
        try:
            lat, lon = float(partes[0]), float(partes[1])
        except (ValueError, IndexError):
            if numero == 1:
                continue  # encabezado
            raise DatosInvalidos(f"El renglón {numero} no tiene el formato «latitud,longitud».")
        vertices.append({"lat": lat, "lon": lon})
    return vertices


def _limpiar(vertices: list[dict]) -> list[dict]:
    limpios = []
    for indice, v in enumerate(vertices, start=1):
        try:
            lat, lon = float(v["lat"]), float(v["lon"])
        except (KeyError, TypeError, ValueError):
            raise DatosInvalidos(f"El vértice {indice} no tiene latitud y longitud numéricas.")
        if not (LIMITES_MEXICO[0] <= lat <= LIMITES_MEXICO[1] and LIMITES_MEXICO[2] <= lon <= LIMITES_MEXICO[3]):
            raise DatosInvalidos(
                f"El vértice {indice} queda fuera de México. Revisa latitud (14 a 33.5) y longitud (-119 a -86).")
        limpios.append({"lat": lat, "lon": lon})
    if len(limpios) > 3 and limpios[0] == limpios[-1]:
        limpios.pop()  # polígono cerrado repetido
    if len(limpios) < 3:
        raise DatosInvalidos("Un polígono necesita al menos 3 vértices.")
    return limpios


def _xy(vertices: list[dict]) -> list[tuple[float, float]]:
    lat0 = math.radians(sum(v["lat"] for v in vertices) / len(vertices))
    return [(RADIO_TIERRA_M * math.radians(v["lon"]) * math.cos(lat0),
             RADIO_TIERRA_M * math.radians(v["lat"])) for v in vertices]


def superficie_ha(vertices: list[dict]) -> float:
    puntos = _xy(vertices)
    doble = sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(puntos, puntos[1:] + puntos[:1]))
    return abs(doble) / 2 / 10_000


def _cruza(a, b, c, d) -> bool:
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return orient(a, b, c) * orient(a, b, d) < 0 and orient(c, d, a) * orient(c, d, b) < 0


def _se_autointersecta(vertices: list[dict]) -> bool:
    puntos = _xy(vertices)
    n = len(puntos)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) in (1, n - 1):
                continue
            if _cruza(puntos[i], puntos[(i + 1) % n], puntos[j], puntos[(j + 1) % n]):
                return True
    return False


def _declarada_ha(solicitud: Solicitud) -> float | None:
    try:
        return float(str((solicitud.datos_501 or {}).get("superficie_total", "")).replace(",", "."))
    except ValueError:
        return None


def obtener(sesion: Session, solicitud_id: int) -> Poligono | None:
    return sesion.scalar(select(Poligono).where(Poligono.solicitud_id == solicitud_id))


def registrar_poligono(sesion: Session, solicitud: Solicitud, usuario: Usuario,
                       vertices: list[dict]) -> Poligono:
    if solicitud.estado != "recibida":
        raise Conflicto("Solo se captura el polígono de solicitudes con folio (recibidas).")
    expediente = exp.de_solicitud(sesion, solicitud)
    limpios = _limpiar(vertices)
    if _se_autointersecta(limpios):
        raise DatosInvalidos("El polígono se cruza consigo mismo. Revisa el orden de los vértices.")
    _validar_zona(solicitud, limpios)
    calculada = round(superficie_ha(limpios), 4)
    if calculada <= 0:
        raise DatosInvalidos("El polígono no tiene superficie.")
    declarada = _declarada_ha(solicitud)
    diferencia = round(abs(calculada - declarada) / declarada * 100, 2) if declarada else None
    minimo = MINIMOS_HA.get(solicitud.programa.clave)
    elegible, motivo = True, ""
    if minimo is not None and calculada < minimo:
        elegible = False
        motivo = (f"La superficie del polígono ({calculada:.4f} ha) es menor al mínimo de "
                  f"{minimo} ha del programa.")
    poligono = obtener(sesion, solicitud.id)
    if poligono is None:
        poligono = Poligono(solicitud_id=solicitud.id, capturado_por_id=usuario.id,
                            vertices=[], superficie_calculada_ha=0)
        sesion.add(poligono)
    poligono.vertices = limpios
    poligono.superficie_calculada_ha = calculada
    poligono.superficie_declarada_ha = declarada
    poligono.diferencia_porcentaje = diferencia
    poligono.elegible = elegible
    poligono.motivo = motivo
    poligono.capturado_por_id = usuario.id
    expediente.estado = "poligono_registrado" if elegible else "no_elegible"
    sesion.flush()
    registrar(sesion, accion="poligono_registrado" if elegible else "poligono_no_elegible",
              recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=f"{calculada} ha", usuario_id=usuario.id)
    return poligono


def _validar_zona(solicitud: Solicitud, vertices: list[dict]) -> None:
    """Con VALIDAR_ZONA_PREDIO activo, cada vértice debe caer en la zona sombreada del mapa.
    Si la zona no se pudo consultar (sin conexión o sin límite), no se bloquea la captura."""
    if not zonas.validar_zona_activa():
        return
    zona = zonas.zonas_de(solicitud.municipio.nombre, "")["municipio"]
    if not zona or not zona["geometria"]:
        return
    for indice, v in enumerate(vertices, start=1):
        if not zonas.contiene(zona["geometria"], v["lat"], v["lon"]):
            raise DatosInvalidos(f"El vértice {indice} queda fuera de la zona declarada en la solicitud "
                                 f"({zona['tipo']} {zona['nombre']}).")


def coincide_con_declarada(poligono: Poligono) -> bool:
    return poligono.diferencia_porcentaje is not None and \
        poligono.diferencia_porcentaje <= TOLERANCIA_DECLARADA * 100


def a_dict(poligono: Poligono) -> dict:
    return {"solicitud_id": poligono.solicitud_id, "vertices": poligono.vertices,
            "superficie_calculada_ha": poligono.superficie_calculada_ha,
            "superficie_declarada_ha": poligono.superficie_declarada_ha,
            "diferencia_porcentaje": poligono.diferencia_porcentaje,
            "coincide_con_declarada": coincide_con_declarada(poligono),
            "elegible": poligono.elegible, "motivo": poligono.motivo,
            "capturado_en": poligono.capturado_en}
