"""HU-MAF-04: prepara la composición forestal de referencia por municipio (sin red).

Fuentes:
1. data/validacion-anual/infys-sitios-publicos-2015-2020.csv: sitios INFyS 2015–2019 con la
   comunidad vegetal de la Serie VII de INEGI en el punto de muestreo. Se cuentan sitios; no
   se convierten en superficies.
2. Opcional (--infys): libro oficial INFyS_2015_2020_Mexico.xlsx de CONAFOR. Si contiene una
   hoja de arbolado con nombre científico, se cuentan árboles y sitios por especie y municipio.
   Se lee con la biblioteca estándar (zip + XML); no requiere openpyxl.

Salida: web/prototipo/dist/data/especies.json
Uso:    python scripts/preparar_especies.py [--infys RUTA\\INFyS_2015_2020_Mexico.xlsx]
"""
import argparse
from collections import defaultdict
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SITES = ROOT / 'data/validacion-anual/infys-sitios-publicos-2015-2020.csv'
CATALOG = ROOT / 'data/municipios/catalogo.json'
OUT = ROOT / 'web/prototipo/dist/data/especies.json'
INFYS_URL = 'https://idefor.cnf.gob.mx/documents/1078'
NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL_NS = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
EMPTY_NAMES = {'', 'nd', 'na', 'n/a', 'sin datos', 'sd', 'no identificado', 'desconocido', 'none', 'null', '0'}


def plain(text):
    return unicodedata.normalize('NFD', str(text)).encode('ascii', 'ignore').decode().lower()


def sentence(text):
    text = ' '.join(str(text).split())
    return text[:1].upper() + text[1:].lower() if text else text


def site_key(upm, site, year):
    return (str(upm).strip(), str(site).strip(), str(year).strip())


def load_sites(path=SITES):
    """Sitios accesibles con coordenadas válidas -> municipio (cvegeo) y comunidad vegetal."""
    sites = {}
    with open(path, encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            if row['SitioAccesible_C3'] != '1' or row['coordenadas_grados_y_acceso_validos'] != 'True':
                continue
            if not row['cve_municipio'].strip().isdigit():
                continue
            sites[site_key(row['UPMID'], row['Sitio_C3'], row['Anio_C3'])] = {
                'municipality': '15' + row['cve_municipio'].strip().zfill(3),
                'year': int(row['Anio_C3']), 'code': row['CVE_S7_C3'].strip(),
                'community': sentence(row['DESCRIP_S7_C3']), 'formation': sentence(row['Formacion_S7_C3'])}
    return sites


def communities_by_municipality(sites):
    result = defaultdict(lambda: defaultdict(lambda: {'sites': 0}))
    years = defaultdict(set)
    for info in sites.values():
        item = result[info['municipality']][info['code']]
        item.update(code=info['code'], name=info['community'], formation=info['formation'])
        item['sites'] += 1
        years[info['municipality']].add(info['year'])
    return {m: {'sites': sum(c['sites'] for c in items.values()), 'years': sorted(years[m]),
                'communities': sorted(items.values(), key=lambda c: (-c['sites'], c['name']))}
            for m, items in result.items()}


# ---------------------------------------------------------------- lectura de xlsx sin dependencias
def _column_index(reference):
    letters = re.match(r'[A-Z]+', reference).group()
    value = 0
    for letter in letters:
        value = value * 26 + ord(letter) - 64
    return value - 1


def _shared_strings(book):
    if 'xl/sharedStrings.xml' not in book.namelist():
        return []
    strings = []
    with book.open('xl/sharedStrings.xml') as handle:
        for _, node in ET.iterparse(handle):
            if node.tag == NS + 'si':
                strings.append(''.join(t.text or '' for t in node.iter(NS + 't')))
                node.clear()
    return strings


def _sheets(book):
    workbook = ET.fromstring(book.read('xl/workbook.xml'))
    rels = ET.fromstring(book.read('xl/_rels/workbook.xml.rels'))
    targets = {r.get('Id'): r.get('Target') for r in rels}
    for sheet in workbook.iter(NS + 'sheet'):
        target = targets[sheet.get(REL_NS + 'id')].lstrip('/')
        yield sheet.get('name'), target if target.startswith('xl/') else 'xl/' + target


def iter_rows(book, part, strings):
    with book.open(part) as handle:
        for _, node in ET.iterparse(handle):
            if node.tag != NS + 'row':
                continue
            values = {}
            for cell in node.iter(NS + 'c'):
                kind, raw = cell.get('t'), cell.find(NS + 'v')
                if kind == 'inlineStr':
                    value = ''.join(t.text or '' for t in cell.iter(NS + 't'))
                elif raw is None:
                    value = ''
                elif kind == 's':
                    value = strings[int(raw.text)]
                else:
                    value = raw.text or ''
                values[_column_index(cell.get('r'))] = value
            node.clear()
            yield [values.get(i, '') for i in range(max(values) + 1)] if values else []


def _find(header, *patterns, exclude=()):
    names = [plain(h).replace(' ', '') for h in header]
    for pattern in patterns:
        for i, name in enumerate(names):
            if re.search(pattern, name) and not any(re.search(e, name) for e in exclude):
                return i
    return None


def _clean_number(value):
    text = str(value).strip()
    return text[:-2] if text.endswith('.0') else text


def species_from_workbook(path, sites):
    """Devuelve ({municipio: [especies]}, metadatos). Sin hoja de arbolado -> sin especies."""
    meta = {'file': Path(path).name, 'sha256': hashlib.sha256(Path(path).read_bytes()).hexdigest(),
            'sheet': None, 'rows': 0, 'joined_rows': 0, 'unjoined_rows': 0, 'unidentified_rows': 0}
    found = defaultdict(lambda: defaultdict(lambda: {'trees': 0, 'sites': set()}))
    with zipfile.ZipFile(path) as book:
        strings = _shared_strings(book)
        for name, part in _sheets(book):
            rows = iter_rows(book, part, strings)
            header = next(rows, [])
            science = _find(header, r'nombrecientifico.*apg', r'nombrecientifico', r'nomcientifico', r'cientifico')
            upm = _find(header, r'^upmid$', r'upmid')
            site = _find(header, r'^sitio_?c3$', r'^sitio$', r'^sitio', exclude=(r'id', r'accesible'))
            year = _find(header, r'^anio_?c3$', r'^anio', r'^ano')
            if science is None or upm is None or site is None:
                continue
            meta['sheet'] = name
            family = _find(header, r'familia.*apg', r'^familia')
            for row in rows:
                if not any(row):
                    continue
                meta['rows'] += 1
                get = lambda i: row[i] if i is not None and i < len(row) else ''
                scientific = ' '.join(str(get(science)).split())
                if plain(scientific).strip() in EMPTY_NAMES:
                    meta['unidentified_rows'] += 1
                    continue
                key = site_key(_clean_number(get(upm)), _clean_number(get(site)), _clean_number(get(year)))
                info = sites.get(key) if year is not None else None
                if info is None:  # sin año: se acepta solo si el conglomerado y sitio son únicos
                    matches = [v for k, v in sites.items() if k[:2] == key[:2]]
                    info = matches[0] if len({m['municipality'] for m in matches}) == 1 and matches else None
                if info is None:
                    meta['unjoined_rows'] += 1
                    continue
                meta['joined_rows'] += 1
                item = found[info['municipality']][scientific]
                item['trees'] += 1
                item['sites'].add(key)
                if family is not None and get(family):
                    item['family'] = sentence(get(family))
            break
    result = {m: sorted(({'name': n, 'family': v.get('family'), 'trees': v['trees'], 'sites': len(v['sites'])}
                         for n, v in items.items()), key=lambda s: (-s['trees'], s['name']))
              for m, items in found.items()}
    return result, meta


def build(infys=None, sites_path=SITES, catalog_path=CATALOG):
    sites = load_sites(sites_path)
    catalog = json.loads(Path(catalog_path).read_text(encoding='utf-8'))['municipios']
    communities = communities_by_municipality(sites)
    species, meta = species_from_workbook(infys, sites) if infys else ({}, None)
    municipalities = {}
    for m in catalog:
        code = m['cvegeo']
        base = communities.get(code, {'sites': 0, 'years': [], 'communities': []})
        municipalities[code] = {**base, 'species': species.get(code, [])}
    return {
        'version': 'composicion-hu-maf-04-v1',
        'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'communitiesSource': {'label': 'INFyS 2015–2020 (CONAFOR), sitios accesibles; comunidad vegetal de la Serie VII de INEGI en el punto de muestreo',
                              'url': INFYS_URL, 'sites': len(sites), 'years': sorted({s['year'] for s in sites.values()})},
        'speciesSource': {'label': 'INFyS 2015–2020 (CONAFOR), registros de arbolado', 'url': INFYS_URL,
                          'loaded': bool(meta and meta['sheet'] and meta['joined_rows']), 'audit': meta},
        'municipalities': municipalities}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--infys', type=Path, help='Ruta del libro INFyS_2015_2020_Mexico.xlsx (opcional).')
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.infys and not args.infys.is_file():
        parser.error(f'No existe el archivo {args.infys}')
    data = build(args.infys)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    with_sites = sum(1 for m in data['municipalities'].values() if m['sites'])
    with_species = sum(1 for m in data['municipalities'].values() if m['species'])
    print(f"{args.out.name}: {args.out.stat().st_size:,} bytes")
    print(f'Municipios con sitios INFyS: {with_sites} de 125. Con especies: {with_species}.')
    audit = data['speciesSource']['audit']
    if args.infys and not data['speciesSource']['loaded']:
        print('Aviso: el libro no tiene una hoja de arbolado reconocible o ningún registro se unió a un sitio.')
    if audit:
        print(f"Hoja: {audit['sheet']} · filas {audit['rows']} · unidas {audit['joined_rows']} · "
              f"sin unir {audit['unjoined_rows']} · sin identificar {audit['unidentified_rows']}")


if __name__ == '__main__':
    main()
