"""Nombres vigentes de los mapas de MapBiomas México (tema de cobertura, transiciones y leyenda).

MapBiomas renombra a veces sus temas en la plataforma (p. ej. «coverage_lclu» pasó a
«coverage-copy-w8f1s6_coverage-6r9buk»). Con nombres fijos, el servidor dejaba de recibir mapas
(«Subtheme not found») y la página mostraba solo franjas. Aquí se descubren los nombres desde la
API pública (/themes y /legends), se guardan unas horas y, si MapBiomas rechaza una consulta,
se vuelven a descubrir.
"""
import json
import re
import threading
import time
from urllib.parse import urlencode
from urllib.request import Request, build_opener

BASE = 'https://prd.plataforma.mapbiomas.org/api/v1/mexico'
LEGACY = {'coverage': 'coverage_lclu', 'transitions': 'coverage_lclu_transitions', 'legend': 'default', 'source': 'nombres anteriores'}
TTL_SECONDS = 6 * 3600
COVERAGE = re.compile(r'^coverage(_lclu)?(-[a-z0-9]+)?$')
TRANSITIONS = re.compile(r'^(coverage_lclu_)?transitions(-[a-z0-9]+)?$')


def last_segment(key):
    return str(key).split('_')[-1] if '_' in str(key) and not str(key).startswith('coverage_lclu') else str(key)


def pick_keys(themes, legends_for):
    """Elige el subtema de cobertura, el de transiciones y la leyenda de cobertura."""
    coverage = transitions = None
    for theme in themes or []:
        subs = [s.get('key') for s in theme.get('subthemes') or [] if s.get('visibility', 'public') == 'public' and s.get('key')]
        cov = next((k for k in subs if COVERAGE.match(last_segment(k))), None)
        if not cov: continue
        tr = next((k for k in subs if k != cov and k.startswith(cov) and TRANSITIONS.match(last_segment(k))), None) \
            or next((k for k in subs if TRANSITIONS.match(last_segment(k))), None)
        coverage, transitions = cov, tr
        break
    if not coverage or not transitions:
        raise ValueError('No se encontraron los temas de cobertura y transiciones.')
    legends = [l.get('key') for l in legends_for(coverage) if l.get('key')]
    legend = next((k for k in legends if k == 'default'), None) or next((k for k in legends if k.startswith('coverage')), None) or (legends[0] if legends else None)
    if not legend:
        raise ValueError('No se encontró la leyenda de cobertura.')
    return {'coverage': coverage, 'transitions': transitions, 'legend': legend, 'source': 'descubiertos en MapBiomas'}


class MapBiomasKeys:
    def __init__(self, fetch=None, clock=time.time, discover=True):
        self.fetch = fetch or self._fetch
        self.clock, self.discover = clock, discover
        self.lock = threading.Lock()
        self.current, self.checked = (None, 0.0)

    @classmethod
    def static(cls, keys=None):
        keys_obj = cls(discover=False)
        keys_obj.current = dict(keys or LEGACY)
        return keys_obj

    @staticmethod
    def _fetch(url):
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
        with build_opener().open(request, timeout=15) as response:
            return json.loads(response.read(2_000_000).decode('utf-8'))

    def get(self, refresh=False):
        with self.lock:
            if not self.discover:
                return dict(self.current or LEGACY)
            if self.current and not refresh and self.clock() - self.checked < TTL_SECONDS:
                return dict(self.current)
            started = time.monotonic()
            try:
                themes = self.fetch(f'{BASE}/themes?' + urlencode({'tenantId': 'mapbiomas'})).get('themes')
                keys = pick_keys(themes, lambda sub: self.fetch(f'{BASE}/legends?' + urlencode({'tenantId': 'mapbiomas', 'subthemeKey': sub})).get('legends') or [])
                print(f"[MapBiomas {time.strftime('%H:%M:%S')}] nombres vigentes ({time.monotonic() - started:.1f} s): {keys['coverage']} · {keys['legend']}", flush=True)
            except Exception as exc:  # sin red o respuesta inesperada: se conservan los últimos nombres conocidos
                print(f"[MapBiomas {time.strftime('%H:%M:%S')}] no se pudieron consultar los nombres ({exc}); se usan los anteriores", flush=True)
                keys = self.current or dict(LEGACY)
            self.current, self.checked = keys, self.clock()
            return dict(keys)
