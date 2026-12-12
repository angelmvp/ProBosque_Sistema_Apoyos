"""HU-MAF-03: transiciones de cobertura (MapBiomas) y registros de incidentes para el origen probable de los cambios.

- Transiciones: API pública de MapBiomas México (sin cuenta), superficie en ha que pasó de cada clase a otra
  entre dos años, por municipio o para todo el estado. Se guardan en data/servidor/transiciones/ para
  consultarlas después sin conexión.
- Incidentes (opcional): data/origenes/registros.csv, capturado por PROBOSQUE. No se inventan registros.
El servidor no asigna causas: solo entrega datos validados; la interpretación (probable / requiere
revisión / no determinado) se calcula en la página con reglas explícitas.
"""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import threading
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from server.cartography import LEAVES, YEARS
from server.land_use_tiles import territory_index
from server.mapbiomas_keys import MapBiomasKeys

API = 'https://prd.plataforma.mapbiomas.org/api/v1/mexico/statistics/transitions/area'
STATE_ID, STATE_TERRITORY = '15', '37-2-15'
ORIGINS = {'incendio', 'tala', 'plaga', 'cambio_uso_agropecuario', 'urbanizacion', 'infraestructura',
           'reforestacion', 'regeneracion_natural', 'fenomeno_natural', 'otro'}
CSV_FIELDS = ['municipio_cvegeo', 'anio', 'origen', 'superficie_ha', 'fuente', 'observaciones']


class OriginError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def build_query(territory_id, start, end, keys=None):
    keys = keys or MapBiomasKeys.static().get()
    # Las transiciones usan el subtema de transiciones con la leyenda de cobertura (clases de origen y destino).
    params = [('tenantId', 'mapbiomas'), ('territoryId', territory_id), ('subthemeKey', keys['transitions']),
              ('legendKey', keys['legend']), ('year', str(start)), ('year', str(end))]
    params += [('fromPixelValue', str(c)) for c in sorted(LEAVES)] + [('toPixelValue', str(c)) for c in sorted(LEAVES)]
    return API + '?' + urlencode(params)


def validate_transitions(data, start, end):
    if not isinstance(data, dict) or data.get('unit') != 'ha' or data.get('statMethod') != 'sum':
        raise ValueError('Unidad o método no reconocidos.')
    stats = data.get('statistic')
    if not isinstance(stats, list) or len(stats) != 1 or stats[0].get('year') != [start, end]:
        raise ValueError('Periodo de transición inesperado.')
    items = []
    for item in stats[0].get('items', []):
        source, target, value = item.get('fromPixelValue'), item.get('toPixelValue'), item.get('value')
        if source not in LEAVES or target not in LEAVES or source == target:
            raise ValueError('Clase de transición no reconocida.')
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not value >= 0:
            raise ValueError('Superficie de transición inválida.')
        if value > 0:
            items.append({'from': source, 'to': target, 'ha': float(value)})
    area = data.get('territoryAreaHa')
    if not isinstance(area, (int, float)) or area <= 0 or sum(i['ha'] for i in items) > area + 0.01:
        raise ValueError('Las transiciones exceden la superficie del territorio.')
    return items, float(area)


class ChangeOrigins:
    def __init__(self, root, fetch=None, keys=None):
        root = Path(root)
        self.index = territory_index(root / 'data/mapbiomas-edomex/manifest.json')
        self.index[STATE_ID] = STATE_TERRITORY
        self.cache_dir = root / 'data/servidor/transiciones'
        # Registros capturados por PROBOSQUE y registros oficiales de incendios de CONAFOR (mismo formato).
        self.records_paths = [root / 'data/origenes/registros.csv', root / 'data/origenes/incendios-conafor.csv']
        self.fetch = fetch or self._fetch
        self.keys = keys or (MapBiomasKeys() if fetch is None else MapBiomasKeys.static())
        self.lock = threading.Lock()

    @staticmethod
    def _fetch(url):
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
        with build_opener().open(request, timeout=30) as response:
            return json.loads(response.read(2_000_000).decode('utf-8'))

    def _check(self, municipality, start, end):
        if municipality not in self.index:
            raise OriginError(422, 'municipio_invalido', 'Selecciona uno de los 125 municipios o todo el estado.')
        if not (str(start).isdigit() and str(end).isdigit()) or int(start) not in YEARS or int(end) not in YEARS:
            raise OriginError(422, 'anio_invalido', f'Las transiciones están disponibles para {min(YEARS)}–{max(YEARS)}.')
        start, end = int(start), int(end)
        if start >= end:
            raise OriginError(422, 'rango_invalido', 'El año inicial debe ser anterior al final.')
        return start, end

    def transitions(self, municipality, start, end):
        start, end = self._check(municipality, start, end)
        path = self.cache_dir / f'{municipality}-{start}-{end}.json'
        with self.lock:
            if path.is_file():
                try:
                    cached = json.loads(path.read_text(encoding='utf-8'))
                    if cached.get('territoryId') == self.index[municipality]:
                        return cached | {'cached': True}
                except (OSError, ValueError):
                    pass
        raw = None
        for attempt in (0, 1):
            try:
                raw = self.fetch(build_query(self.index[municipality], start, end, self.keys.get(refresh=attempt == 1)))
                break
            except HTTPError as exc:
                if attempt == 0 and exc.code in (400, 404): continue  # MapBiomas renombró sus temas: se redescubren
                raise OriginError(502, 'mapbiomas_rechazo', f'MapBiomas rechazó la consulta de transiciones (HTTP {exc.code}). Puede haber cambiado su plataforma.') from None
            except (URLError, TimeoutError, OSError, ValueError):
                raise OriginError(502, 'mapbiomas_sin_conexion', 'No se pudieron consultar las transiciones de MapBiomas. Revisa la conexión a internet.') from None
        try:
            items, area = validate_transitions(raw, start, end)
        except (ValueError, TypeError, AttributeError):
            raise OriginError(502, 'mapbiomas_respuesta', 'MapBiomas devolvió transiciones no reconocidas.') from None
        result = {'municipality': municipality, 'territoryId': self.index[municipality], 'from': start, 'to': end,
                  'territoryAreaHa': area, 'items': items,
                  'source': 'MapBiomas México · Colección 1 · transiciones de cobertura y uso de suelo',
                  'fetchedAt': datetime.now(timezone.utc).isoformat(timespec='seconds')}
        with self.lock:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
        return result | {'cached': False}

    def incidents(self, municipality, start, end):
        """Registros capturados (archivo opcional). Años en (inicio, fin]: el cambio ocurre después del año inicial."""
        start, end = self._check(municipality, start, end)
        files = [p for p in self.records_paths if p.is_file()]
        if not files:
            return {'available': False, 'files': [], 'rows': [], 'invalidRows': 0}
        rows, invalid = [], 0
        for path in files:
            with open(path, encoding='utf-8-sig', newline='') as handle:
                reader = csv.DictReader(handle)
                if [f.strip() for f in (reader.fieldnames or [])][:len(CSV_FIELDS)] != CSV_FIELDS:
                    raise OriginError(422, 'registros_invalidos', f'{path.name} no tiene las columnas esperadas: ' + ', '.join(CSV_FIELDS))
                for row in reader:
                    try:
                        code, year, origin = row['municipio_cvegeo'].strip(), int(row['anio']), row['origen'].strip().lower()
                        area = float(row['superficie_ha']) if row['superficie_ha'].strip() else None
                        if not re.fullmatch(r'15\d{3}', code) or code not in self.index or origin not in ORIGINS or (area is not None and area < 0):
                            raise ValueError
                    except (ValueError, KeyError, AttributeError):
                        invalid += 1
                        continue
                    if (municipality == STATE_ID or code == municipality) and start < year <= end:
                        rows.append({'municipality': code, 'year': year, 'origin': origin, 'areaHa': area, 'file': path.name,
                                     'source': (row.get('fuente') or '').strip(), 'notes': (row.get('observaciones') or '').strip()})
        return {'available': True, 'files': [p.name for p in files], 'invalidRows': invalid,
                'rows': sorted(rows, key=lambda r: (r['year'], r['municipality'], r['file']))}

    def origins(self, municipality, start, end):
        return {'transitions': self.transitions(municipality, start, end), 'incidents': self.incidents(municipality, start, end)}
