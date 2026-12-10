"""HU-10: zonas de la solicitud para el mapa del predio.

- Municipio: el límite del municipio de la solicitud, sombreado en el mapa (se puede ocultar).
- Zona cercana: un área más chica donde empezar a buscar el predio, con los datos de la solicitud:
  la localidad declarada (su límite o un radio alrededor de su punto) o, si no se encuentra, el código
  postal del predio. Solo se acepta si cae dentro del municipio, para no llevar al técnico a otro lado.

Las zonas se buscan en Nominatim (OpenStreetMap) solo con nombres de lugar y el código postal del
predio; no se envían datos personales. Si se activa VALIDAR_ZONA_PREDIO, el polígono capturado debe
quedar dentro del municipio.
"""
import json
import math
import urllib.parse
import urllib.request

from app.nucleo.configuracion import obtener_configuracion

URL_NOMINATIM = "https://nominatim.openstreetmap.org/search"
AGENTE = "ProBosque-sistema-apoyos/1.0"
ENTIDAD = "Estado de México"
# Radio (m) alrededor de un lugar que OpenStreetMap solo tiene como punto, según su tipo.
RADIOS_M = {"city": 4000, "town": 2500, "village": 1500, "suburb": 1200, "hamlet": 800,
            "neighbourhood": 600, "quarter": 800, "locality": 800, "isolated_dwelling": 400, "farm": 400}
RADIO_PREDETERMINADO_M = 1500
_cache: dict[str, list[dict]] = {}  # solo respuestas exitosas, para no repetir consultas


def validar_zona_activa() -> bool:
    """Interruptor VALIDAR_ZONA_PREDIO: por omisión apagado (pedido del equipo, como el acuse)."""
    return obtener_configuracion().validar_zona_predio


def _buscar(**parametros) -> list[dict]:
    parametros.update({"format": "json", "limit": 5, "countrycodes": "mx", "addressdetails": 0,
                       "polygon_geojson": 1, "polygon_threshold": 0.0005})
    consulta = urllib.parse.urlencode(sorted(parametros.items()))
    if consulta in _cache:
        return _cache[consulta]
    peticion = urllib.request.Request(f"{URL_NOMINATIM}?{consulta}",
                                      headers={"User-Agent": AGENTE, "Accept-Language": "es"})
    try:
        with urllib.request.urlopen(peticion, timeout=8) as respuesta:
            resultados = json.load(respuesta)
    except (OSError, ValueError):
        return []  # sin conexión: el mapa se queda sin zona y no se valida
    _cache[consulta] = resultados
    return resultados


def _tiene_area(resultado: dict) -> bool:
    return resultado.get("geojson", {}).get("type") in ("Polygon", "MultiPolygon")


def _circulo(lat: float, lon: float, radio_m: float, lados: int = 48) -> dict:
    """Polígono GeoJSON que aproxima un círculo de radio_m metros."""
    dlat = radio_m / 111_320
    dlon = radio_m / (111_320 * math.cos(math.radians(lat)))
    anillo = [[lon + dlon * math.cos(2 * math.pi * i / lados), lat + dlat * math.sin(2 * math.pi * i / lados)]
              for i in range(lados)]
    return {"type": "Polygon", "coordinates": [anillo + [anillo[0]]]}


def _rectangulo(caja: list[str]) -> dict:
    sur, norte, oeste, este = (float(v) for v in caja)
    return {"type": "Polygon", "coordinates": [[[oeste, sur], [este, sur], [este, norte], [oeste, norte], [oeste, sur]]]}


def _municipio(municipio: str) -> dict | None:
    resultados = _buscar(q=f"{municipio}, {ENTIDAD}, México")
    limite = next((r for r in resultados if r.get("class") == "boundary" and _tiene_area(r)), None) \
        or next((r for r in resultados if _tiene_area(r)), None)
    if limite:
        return {"tipo": "municipio", "nombre": municipio, "centro": [float(limite["lat"]), float(limite["lon"])],
                "geometria": limite["geojson"]}
    if resultados:
        return {"tipo": "municipio", "nombre": municipio,
                "centro": [float(resultados[0]["lat"]), float(resultados[0]["lon"])], "geometria": None}
    return None


def _dentro_de(municipio: dict | None, lat: float, lon: float) -> bool:
    # Sin límite del municipio no se puede comprobar: se acepta.
    return not municipio or not municipio["geometria"] or contiene(municipio["geometria"], lat, lon)


def _por_localidad(localidad: str, municipio_nombre: str, municipio: dict | None) -> dict | None:
    if not localidad.strip():
        return None
    resultados = _buscar(q=f"{localidad.strip()}, {municipio_nombre}, {ENTIDAD}")
    # Solo asentamientos (no oficinas, clínicas, etc. que se llamen igual) y dentro del municipio.
    lugares = [r for r in resultados
               if (r.get("class") in ("place", "boundary") or (r.get("class") == "landuse" and r.get("type") == "residential"))
               and r.get("type") not in ("county", "state", "country", "postcode")
               and _dentro_de(municipio, float(r["lat"]), float(r["lon"]))]
    if not lugares:
        return None
    conarea = next((r for r in lugares if _tiene_area(r)), None)
    if conarea:
        geometria = conarea["geojson"]
        detalle = "límite de la localidad"
    else:
        punto = lugares[0]
        radio = RADIOS_M.get(punto.get("type", ""), RADIO_PREDETERMINADO_M)
        geometria = _circulo(float(punto["lat"]), float(punto["lon"]), radio)
        detalle = f"radio de {radio / 1000:g} km alrededor de la localidad"
    elegido = conarea or lugares[0]
    return {"tipo": "localidad", "nombre": localidad.strip(), "detalle": detalle,
            "centro": [float(elegido["lat"]), float(elegido["lon"])], "geometria": geometria}


def _por_codigo_postal(codigo_postal: str, municipio: dict | None) -> dict | None:
    if not codigo_postal.strip():
        return None
    resultados = [r for r in _buscar(postalcode=codigo_postal.strip(), country="mx")
                  if r.get("boundingbox") and _dentro_de(municipio, float(r["lat"]), float(r["lon"]))]
    if not resultados:
        return None
    r = resultados[0]
    return {"tipo": "código postal", "nombre": codigo_postal.strip(), "detalle": "área aproximada del código postal",
            "centro": [float(r["lat"]), float(r["lon"])], "geometria": _rectangulo(r["boundingbox"])}


def zonas_de(municipio: str, localidad: str, codigo_postal: str = "") -> dict:
    """{"municipio": zona | None, "cercana": zona | None}. La cercana es la más precisa que se encuentre."""
    del_municipio = _municipio(municipio)
    cercana = _por_localidad(localidad, municipio, del_municipio) or _por_codigo_postal(codigo_postal, del_municipio)
    return {"municipio": del_municipio, "cercana": cercana}


def _en_anillo(lat: float, lon: float, anillo: list) -> bool:
    dentro = False
    for (x1, y1), (x2, y2) in zip(anillo, anillo[1:] + anillo[:1]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            dentro = not dentro
    return dentro


def contiene(geometria: dict, lat: float, lon: float) -> bool:
    """Punto dentro de un Polygon o MultiPolygon de GeoJSON (coordenadas [lon, lat]); respeta los huecos."""
    poligonos = [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    for anillos in poligonos:
        if anillos and _en_anillo(lat, lon, anillos[0]) and not any(_en_anillo(lat, lon, h) for h in anillos[1:]):
            return True
    return False
