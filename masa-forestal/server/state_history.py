"""Totales estatales completos a partir de la misma cartografía municipal."""
import hashlib
import json
import math

from server.cartography import SOURCE

STATE_ID = '15'


def state_record(bundle, municipalities, period):
    expected = sorted(municipalities)
    groups = bundle.get('municipalities', {}) if bundle else {}
    rows = []
    missing = []
    for code in expected:
        matches = [r for r in groups.get(code, {}).get('records', []) if r.get('period') == period]
        row = matches[0] if len(matches) == 1 else None
        if (not row or code in bundle.get('errors', {}) or row.get('municipality') != code
                or row.get('source') != SOURCE or row.get('status') != 'cartografia_publica'
                or not isinstance(row.get('forestHa'), (int, float)) or not math.isfinite(row['forestHa'])
                or row['forestHa'] < 0 or not row.get('sourceFingerprint')):
            missing.append(code)
        else:
            rows.append(row)
    result = {'municipality': STATE_ID, 'period': period, 'scope': 'estado', 'source': SOURCE,
              'sourceLabel': 'MapBiomas México · Colección 1 · suma municipal',
              'forestValidated': False, 'temporalGapfill': True, 'coveragePct': None,
              'forestHa': None, 'referenceAreaHa': None, 'mappedCoveragePct': None,
              'forestClasses': [], 'expectedMunicipalities': 125, 'includedMunicipalities': len(rows),
              'missingMunicipalities': missing, 'status': 'cartografia_parcial',
              'reason': f'Total estatal no disponible: {len(rows)} de 125 municipios con cartografía completa y comparable. No se presenta una suma parcial como total.'}
    compatible = len({r.get('geometryVersion') for r in rows}) == 1
    if len(expected) != 125 or missing or len(rows) != 125 or not compatible or '-B' in period:
        return result
    # Include every municipal source in the identity so a changed source prevents comparisons.
    identity = [(r['municipality'], r['sourceFingerprint']) for r in rows]
    area = math.fsum(r['referenceAreaHa'] for r in rows)
    classes = rows[0]['forestClasses']
    class_codes = {c['code'] for c in classes}
    if any({c['code'] for c in r['forestClasses']} != class_codes for r in rows):
        return result
    result.update(forestHa=math.fsum(r['forestHa'] for r in rows), referenceAreaHa=area,
                  mappedCoveragePct=math.fsum(r['referenceAreaHa'] * r['mappedCoveragePct'] / 100 for r in rows) / area * 100,
                  sourceFingerprint=hashlib.sha256(json.dumps(identity).encode()).hexdigest(),
                  geometryVersion='Suma de 125 municipios · ' + rows[0]['geometryVersion'],
                  sourceUpdatedAt=min(r['sourceUpdatedAt'] for r in rows),
                  forestClasses=[{'code': c['code'], 'name': c['name'],
                                  'ha': math.fsum(next(item['ha'] for item in r['forestClasses'] if item['code'] == c['code']) for r in rows)} for c in classes],
                  landUseHa=({code: math.fsum(r['landUseHa'][code] for r in rows) for code in rows[0]['landUseHa']}
                             if all(r.get('landUseHa') and set(r['landUseHa']) == set(rows[0]['landUseHa']) for r in rows) else None),
                  status='cartografia_publica',
                  reason='Suma de las superficies cartografiadas de los 125 municipios del Estado de México, para el mismo año y colección MapBiomas. Incluye relleno temporal de la fuente; exactitud local sin evaluar.')
    return result
