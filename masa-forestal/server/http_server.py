"""Servidor exclusivamente local: API JSON y archivos públicos de la interfaz."""
import argparse
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
from pathlib import Path
import sys
from urllib.parse import parse_qs, unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.service import APIError, ForestService, encode
from server.land_use_tiles import LandUseTiles, TileError
from server.mapbiomas_keys import MapBiomasKeys
from server.change_origins import ChangeOrigins, OriginError
from server.fire_locations import FireLocations, FireError
from server.vegetation_map import VegetationMap, VegetationError
from server.tile_cache import MapTileCache, valid_tile
from server.composite_tiles import CompositeTiles
from server.cartography import YEARS as MAP_YEARS


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address, service, static):
        self.service = service
        # Un solo descubrimiento de los nombres de MapBiomas para mapas y transiciones.
        self.mapbiomas = MapBiomasKeys()
        self.tiles = LandUseTiles(ROOT / 'data/mapbiomas-edomex/manifest.json', keys=self.mapbiomas)
        self.origins = ChangeOrigins(ROOT, keys=self.mapbiomas)
        self.fires = FireLocations(ROOT)
        self.vegetation = VegetationMap(ROOT)
        self.map_tiles = MapTileCache(ROOT, self.tiles)
        self.composite = CompositeTiles(self.map_tiles)
        self.gzip_cache = {}
        self.static = Path(static).resolve()
        super().__init__(address, Handler)


class Handler(BaseHTTPRequestHandler):
    server_version = 'MasaForestalLocal/1.0'
    # HTTP/1.1: el navegador reutiliza la conexión para muchas teselas en lugar de abrir una por imagen.
    protocol_version = 'HTTP/1.1'
    sys_version = ''

    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def log_message(self, format, *args):
        # Request bodies, query strings, headers and credentials never go to logs.
        pass

    def send_bytes(self, status, data, content_type, cache='no-store', encoding=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        if encoding:
            self.send_header('Content-Encoding', encoding); self.send_header('Vary', 'Accept-Encoding')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', cache)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://earthengine.googleapis.com; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers()
        if self.command != 'HEAD':
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # el navegador canceló la consulta (cambió de vista o de periodo)

    def json_response(self, status, body):
        self.send_bytes(status, encode(body).encode('utf-8'), 'application/json; charset=utf-8')

    def check_origin(self, write=False):
        port = self.server.server_address[1]
        allowed = {f'127.0.0.1:{port}', f'localhost:{port}'}
        host = self.headers.get('Host', '')
        origin = self.headers.get('Origin')
        # Un enlace desde otro sitio (el portal ProBosque en :3000) llega como navegación de documento
        # "cross-site". Solo eso se permite; fetch/XHR y POST de otros orígenes siguen bloqueados.
        navegacion = (
            not write
            and self.command in ('GET', 'HEAD')
            and self.headers.get('Sec-Fetch-Mode') == 'navigate'
            and self.headers.get('Sec-Fetch-Dest') == 'document'
        )
        cruzado = self.headers.get('Sec-Fetch-Site') == 'cross-site' and not navegacion
        if host not in allowed or (origin and origin != 'http://' + host) or cruzado:
            raise APIError(403, 'origen_no_permitido', 'La API solo acepta solicitudes desde la aplicación local.')
        if write and self.headers.get('X-MAF-Request') != '1':
            raise APIError(403, 'solicitud_no_permitida', 'Usa la aplicación local para iniciar el procesamiento.')

    def dispatch(self):
        self.check_origin(write=self.command == 'POST')
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        service = self.server.service
        if self.command in ('GET', 'HEAD'):
            if path == '/api/estado':
                return self.json_response(200, service.status())
            if path == '/api/municipios':
                return self.json_response(200, {'municipalities': [{'id': key, 'name': m['nombre']} for key, m in service.municipalities.items()]})
            if path == '/api/historial':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if any(len(v) != 1 for v in query.values()):
                    raise APIError(422, 'parametro_duplicado', 'Cada filtro debe aparecer una sola vez.')
                return self.json_response(200, service.history({key: values[0] for key, values in query.items()}))
            if path.startswith('/api/teselas/'):
                # /api/teselas/<capa>/<año>/<z>/<x>/<y>.png · teselas de MapBiomas guardadas en disco (ver server/tile_cache.py)
                parts = path.removeprefix('/api/teselas/').removesuffix('.png').split('/')
                if len(parts) == 5 and parts[0] in ('uso', 'cambios'):
                    # Una sola imagen por zona, ya coloreada (ver server/composite_tiles.py).
                    hidden = frozenset(v for v in parse_qs(parsed.query).get('ocultas', [''])[0].split(',') if v)
                    tile = valid_tile(*parts[2:], (5, 14))
                    years = parts[1].split('-')
                    if tile is None or not all(y.isdigit() and int(y) in MAP_YEARS for y in years) or len(years) != (1 if parts[0] == 'uso' else 2) \
                            or (len(years) == 2 and int(years[0]) >= int(years[1])):
                        raise APIError(422, 'tesela_invalida', 'Tesela inválida.')
                    try:
                        data = self.server.composite.land_use(int(years[0]), *tile, hidden) if parts[0] == 'uso' else self.server.composite.change(int(years[0]), int(years[1]), *tile, hidden)
                    except TileError as exc:
                        raise APIError(exc.status, exc.code, exc.message) from None
                    return self.send_bytes(200, data, 'image/png', 'private, max-age=2592000, immutable')
                if len(parts) != 5:
                    raise APIError(404, 'ruta_inexistente', 'Usa /api/teselas/<capa>/<año>/<z>/<x>/<y>.png')
                try:
                    data, _ = self.server.map_tiles.get(*parts)
                except TileError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
                # La tesela de un año no cambia: el navegador la reutiliza 30 días sin volver a pedirla.
                kind = 'image/jpeg' if data[:2] == b'\xff\xd8' else 'image/png'  # Earth Engine entrega JPEG si no hay transparencia
                return self.send_bytes(200, data, kind, 'private, max-age=2592000, immutable')
            if path == '/api/cache':
                return self.json_response(200, {'mapas': self.server.map_tiles.cache.stats(), 'especies': self.server.vegetation.tile_cache.stats()})
            if path == '/api/vegetacion/tesela':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if not {'z', 'x', 'y'} <= set(query) <= {'z', 'x', 'y', 'keys'} or any(len(v) != 1 for v in query.values()):
                    raise APIError(422, 'parametros_invalidos', 'Indica z, x, y (y opcionalmente keys).')
                try:
                    data = self.server.vegetation.tile(query['z'][0], query['x'][0], query['y'][0], query.get('keys', [''])[0])
                except VegetationError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
                # Las teselas no cambian (fuente fija): el navegador las reutiliza al mover o acercar el mapa.
                return self.send_bytes(200, data, 'image/png', 'private, max-age=604800, immutable')
            if path == '/api/vegetacion':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if set(query) != {'municipality'} or len(query['municipality']) != 1:
                    raise APIError(422, 'parametros_invalidos', 'Indica municipality una sola vez.')
                try:
                    result = self.server.vegetation.summary(query['municipality'][0])
                except VegetationError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
                return self.json_response(200, {k: v for k, v in result.items() if k != 'fetchedAt'})
            if path == '/api/incendios':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if set(query) != {'municipality', 'from', 'to'} or any(len(v) != 1 for v in query.values()):
                    raise APIError(422, 'parametros_invalidos', 'Indica municipality, from y to una sola vez.')
                try:
                    return self.json_response(200, self.server.fires.fires(query['municipality'][0], query['from'][0], query['to'][0]))
                except FireError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
            if path == '/api/origenes':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if set(query) != {'municipality', 'from', 'to'} or any(len(v) != 1 for v in query.values()):
                    raise APIError(422, 'parametros_invalidos', 'Indica municipality, from y to una sola vez.')
                try:
                    result = self.server.origins.origins(query['municipality'][0], query['from'][0], query['to'][0])
                except OriginError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
                return self.json_response(200, result)
            if path == '/api/uso-suelo':
                query = parse_qs(parsed.query, keep_blank_values=True)
                if not {'municipality', 'year'} <= set(query) <= {'municipality', 'year', 'layer'} or any(len(v) != 1 for v in query.values()):
                    raise APIError(422, 'parametros_invalidos', 'Indica municipality y year (y opcionalmente layer) una sola vez.')
                try:
                    result = self.server.tiles.template(query['municipality'][0], query['year'][0], query.get('layer', ['cobertura'])[0])
                except TileError as exc:
                    raise APIError(exc.status, exc.code, exc.message) from None
                return self.json_response(200, {k: v for k, v in result.items() if k != 'fetchedAt'})
            if path.startswith('/api/trabajos/'):
                return self.json_response(200, service.public_job(path.removeprefix('/api/trabajos/')))
            if path == '/runtime.js':
                return self.send_bytes(200, b'window.MAF_RUNTIME = Object.freeze({mode:"local",apiBase:"/api"});\n', 'application/javascript; charset=utf-8')
            if path.startswith('/api/'):
                raise APIError(404, 'ruta_inexistente', 'No existe ese recurso de la API.')
            relative = 'index.html' if path == '/' else path.lstrip('/')
            # Explicit public asset list. No directory listings, symlinks, dotenv or databases.
            allowed = {'index.html', 'styles.css', 'app.js', 'domain.js', 'api-client.js', 'charts.js', 'data/municipios.json', 'data/piloto.json', 'data/especies.json'}
            candidate = self.server.static / relative
            if relative not in allowed or candidate.is_symlink() or not candidate.is_file() or not candidate.resolve().is_relative_to(self.server.static):
                raise APIError(404, 'archivo_no_encontrado', 'No existe ese archivo público.')
            mime = 'application/javascript' if candidate.suffix == '.js' else mimetypes.guess_type(str(candidate))[0] or 'application/octet-stream'
            data = candidate.read_bytes()
            # Archivos grandes (piloto.json ≈ 1.9 MB) comprimidos una vez por versión: ~10 veces menos datos.
            if len(data) > 2048 and 'gzip' in self.headers.get('Accept-Encoding', ''):
                key = (relative, candidate.stat().st_mtime_ns, len(data))
                packed = self.server.gzip_cache.get(key)
                if packed is None:
                    packed = gzip.compress(data, compresslevel=6)
                    self.server.gzip_cache = {k: v for k, v in self.server.gzip_cache.items() if k[0] != relative}
                    self.server.gzip_cache[key] = packed
                return self.send_bytes(200, packed, mime + '; charset=utf-8', encoding='gzip')
            return self.send_bytes(200, data, mime + '; charset=utf-8')
        if self.command == 'POST' and path == '/api/consultas':
            if self.headers.get('Content-Type', '').split(';')[0].strip().lower() != 'application/json':
                raise APIError(415, 'tipo_invalido', 'La solicitud debe usar application/json.')
            length = self.headers.get('Content-Length', '')
            if not length.isdigit() or not 0 < int(length) <= 4096:
                raise APIError(413, 'tamano_invalido', 'La solicitud excede el tamaño permitido o está vacía.')
            try:
                payload = json.loads(self.rfile.read(int(length)))
            except (ValueError, UnicodeError):
                raise APIError(400, 'json_invalido', 'La solicitud no contiene JSON válido.') from None
            job = service.start(payload)
            return self.json_response(200 if job['status'] == 'completado' else 202, job)
        raise APIError(405, 'metodo_no_permitido', 'Método o ruta no permitidos.')

    def handle_request(self):
        if self.command != 'GET':
            self.close_connection = True  # con cuerpo (POST) se cierra: nunca queda un cuerpo sin leer en la conexión
        try:
            self.dispatch()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return  # el navegador cerró la conexión: no hay a quién responder
        except APIError as exc:
            self.json_response(exc.status, {'error': {'code': exc.code, 'message': str(exc)}})
        except Exception:
            self.json_response(500, {'error': {'code': 'error_interno', 'message': 'El servidor no pudo completar la solicitud.'}})

    do_GET = handle_request
    do_HEAD = handle_request
    do_POST = handle_request
    do_OPTIONS = handle_request


def main():
    parser = argparse.ArgumentParser(description='Masa forestal: servidor local y API CDSE.')
    parser.add_argument('--port', type=int, default=4173)
    parser.add_argument('--host', default='127.0.0.1', help='Solo en Docker se usa 0.0.0.0.')
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error('Usa un puerto entre 1024 y 65535.')
    try:
        service = ForestService()
    except APIError as exc:
        parser.exit(1, str(exc) + '\n')
    try:
        server = LocalServer((args.host, args.port), service, ROOT / 'web/prototipo/dist')
    except OSError:
        service.close()
        parser.exit(1, f'No se pudo abrir el puerto {args.port}; revisa si hay otra instancia en ejecución.\n')
    print(f'Masa forestal local: http://127.0.0.1:{args.port}/', flush=True)
    print('API disponible. Credenciales: ' + ('configuradas.' if service.ready() else 'pendientes.'), flush=True)
    print('Ctrl+C para detener. Los resultados se guardan en SQLite.', flush=True)
    try:
        server.serve_forever(poll_interval=.2)
    except KeyboardInterrupt:
        print('\nCerrando el servidor; se completarán los trabajos que estén en curso.', flush=True)
    finally:
        server.server_close()
        service.close()


if __name__ == '__main__':
    main()
