"""Importa los incendios forestales oficiales de CONAFOR (2017–2024) para el Estado de México.

Fuente: «Concentrado Nacional de Polígonos de Incendios Forestales», capas anuales publicadas por CONAFOR
en IDEFOR (https://idefor.cnf.gob.mx), servicio WFS público. Se piden solo atributos, sin geometrías.

Regla: se cuentan los incendios cuya vegetación afectada es forestal (bosque, selva o manglar), porque son
los que pueden explicar una pérdida de bosque. Se agrupan por municipio y año.

Salidas en data/origenes/:
- incendios-conafor.csv: mismo formato que registros.csv (origen «incendio»), una fila por municipio y año.
- incendios-conafor-detalle.csv: cada incendio forestal, para rastrear el origen de cada cifra.
- incendios-conafor-auditoria.json: capa, consulta, totales y municipios sin identificar por año.

Uso (requiere internet): python scripts/importar_incendios_conafor.py [--anios 2017-2024]
"""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlencode
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/origenes'
CATALOG = ROOT / 'data/municipios/catalogo.json'
WFS = 'https://idefor.cnf.gob.mx/geoserver/wfs'
LAYERS = {2017: 'incendios_2017_v1', 2018: 'incendios_2018_v1', 2019: '_2019_incendios_forestales',
          2020: '_2020_incendios_forestales', 2021: '_2021_incendios_forestales',
          2022: '_2022_incendios_forestales_wgs84', 2023: '_2023_incendios_forestales_wgs84',
          2024: '_2024_incendios_forestales'}
# Los nombres de los campos cambian entre años; se piden sin geometría.
FIELDS = {2017: ['ClaveInc', 'ClaveEdo', 'Estado', 'Municipio', 'Causa', 'CausaEsp', 'FechaInic', 'Tip_Veg', 'Arbor_ha', 'Area_ha']}
for y in (2018, 2019):
    FIELDS[y] = ['CLAVEINC', 'ESTADO', 'CLAVEMUN', 'MUNICIPIO', 'CAUSA', 'CAUSAESP', 'FECHAINIC', 'TIPVEG', 'ARBOR_HA', 'AREA_HA']
for y in (2020, 2021):
    FIELDS[y] = ['CLAVEINC', 'ESTADO', 'CLAVEMUN', 'MUNICIPIO', 'CAUSA', 'FECHAINIC', 'TIPVEG', 'ARBOR_HA', 'AREA_HA']
for y in (2022, 2023, 2024):
    FIELDS[y] = ['CLAVEINC', 'ESTADO', 'CLAVEMUN', 'MUNICIPIO', 'CAUSA', 'FECHAINIC', 'TIPVEG', 'AREA_HA']
FOREST = re.compile(r'bosque|selva|manglar', re.I)
CSV_FIELDS = ['municipio_cvegeo', 'anio', 'origen', 'superficie_ha', 'fuente', 'observaciones']


def plain(text):
    text = unicodedata.normalize('NFD', str(text or '')).encode('ascii', 'ignore').decode().lower()
    return ' '.join(re.sub(r'[^a-z0-9 ]', ' ', text).split())


def query_url(year):
    clause = "ClaveEdo = '15'" if year == 2017 else f"CLAVEINC LIKE '{year % 100:02d}-15-%'"
    return WFS + '?' + urlencode({'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
                                  'typeNames': f'geonode:{LAYERS[year]}', 'outputFormat': 'application/json',
                                  'propertyName': ','.join(FIELDS[year]), 'CQL_FILTER': clause})


def municipality_index(catalog_path=CATALOG):
    rows = json.loads(Path(catalog_path).read_text(encoding='utf-8'))['municipios']
    return {r['cvegeo']: r['nombre'] for r in rows}


def resolve(clavemun, name, index):
    """Clave municipal (2018+) o, si falta, nombre normalizado (2017). Devuelve cvegeo o None."""
    if clavemun not in (None, ''):
        try:
            code = f'15{int(float(clavemun)):03d}'
            if code in index:
                return code
        except (TypeError, ValueError):
            pass
    target = plain(name)
    if not target:
        return None
    by_name = {plain(n): c for c, n in index.items()}
    if target in by_name:
        return by_name[target]
    starts = [c for n, c in by_name.items() if n.startswith(target + ' ') or target.startswith(n + ' ')]
    return starts[0] if len(starts) == 1 else None


def normalize(props, year, index):
    get = lambda *keys: next((props[k] for k in keys if k in props and props[k] not in (None, '')), None)
    def number(*keys):
        try:
            return float(get(*keys))
        except (TypeError, ValueError):
            return None
    name = get('MUNICIPIO', 'Municipio')
    return {'year': year, 'clave': get('CLAVEINC', 'ClaveInc'), 'cvegeo': resolve(get('CLAVEMUN'), name, index),
            'municipio': name, 'causa': get('CAUSA', 'Causa') or 'Sin dato', 'causa_esp': get('CAUSAESP', 'CausaEsp'),
            'fecha': str(get('FECHAINIC', 'FechaInic') or '')[:10], 'vegetacion': get('TIPVEG', 'Tip_Veg') or '',
            'area_ha': number('AREA_HA', 'Area_ha'), 'arbolado_ha': number('ARBOR_HA', 'Arbor_ha')}


def aggregate(records):
    """Incendios en vegetación forestal por municipio y año."""
    groups = defaultdict(lambda: {'count': 0, 'area': 0.0, 'arbolado': 0.0, 'has_arbolado': False, 'causes': Counter()})
    for r in records:
        if not r['cvegeo'] or not FOREST.search(plain(r['vegetacion'])) or not (r['area_ha'] or 0) > 0:
            continue
        g = groups[(r['cvegeo'], r['year'])]
        g['count'] += 1; g['area'] += r['area_ha']; g['causes'][r['causa']] += 1
        if r['arbolado_ha'] is not None:
            g['arbolado'] += r['arbolado_ha']; g['has_arbolado'] = True
    rows = []
    for (code, year), g in sorted(groups.items()):
        causes = ', '.join(f'{c} {n}' for c, n in sorted(g['causes'].items(), key=lambda x: (-x[1], x[0]))[:3])
        notes = f"Causas principales: {causes}." + (f" Arbolado afectado: {g['arbolado']:.2f} ha." if g['has_arbolado'] else '')
        rows.append({'municipio_cvegeo': code, 'anio': year, 'origen': 'incendio', 'superficie_ha': f"{g['area']:.2f}",
                     'fuente': f"CONAFOR · Concentrado Nacional de Incendios Forestales {year} ({g['count']} incendio{'s' if g['count'] != 1 else ''} en vegetación forestal)",
                     'observaciones': notes})
    return rows


def fetch(url):
    request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
    with build_opener().open(request, timeout=120) as response:
        return json.loads(response.read().decode('utf-8'))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--anios', default='2017-2024', help='Rango, p. ej. 2017-2024 o 2021-2021.')
    start, end = map(int, parser.parse_args().anios.split('-'))
    index = municipality_index()
    records, audit = [], {'fuente': 'CONAFOR · Concentrado Nacional de Polígonos de Incendios Forestales (IDEFOR, WFS)',
                          'consultado': datetime.now(timezone.utc).isoformat(timespec='seconds'), 'anios': {}}
    for year in range(start, end + 1):
        if year not in LAYERS:
            print(f'{year}: CONAFOR no ha publicado la capa; se omite.'); continue
        data = fetch(query_url(year))
        rows = [normalize(f.get('properties', {}), year, index) for f in data.get('features', [])]
        forest = [r for r in rows if FOREST.search(plain(r['vegetacion']))]
        unresolved = sorted({str(r['municipio']) for r in rows if not r['cvegeo']})
        records += rows
        audit['anios'][str(year)] = {'capa': LAYERS[year], 'consulta': query_url(year), 'incendios': len(rows),
                                     'en_vegetacion_forestal': len(forest), 'municipios_sin_identificar': unresolved}
        print(f'{year}: {len(rows)} incendios en el Estado de México, {len(forest)} en vegetación forestal'
              + (f'; sin identificar: {", ".join(unresolved)}' if unresolved else ''))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = aggregate(records)
    with open(OUT / 'incendios-conafor.csv', 'w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS); writer.writeheader(); writer.writerows(rows)
    detail_fields = ['year', 'clave', 'cvegeo', 'municipio', 'causa', 'causa_esp', 'fecha', 'vegetacion', 'area_ha', 'arbolado_ha']
    with open(OUT / 'incendios-conafor-detalle.csv', 'w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=detail_fields); writer.writeheader()
        writer.writerows(r for r in records if FOREST.search(plain(r['vegetacion'])))
    (OUT / 'incendios-conafor-auditoria.json').write_text(json.dumps(audit, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'incendios-conafor.csv: {len(rows)} filas (municipio y año).')


if __name__ == '__main__':
    main()
