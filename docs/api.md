# API

Documentación interactiva: <http://localhost:8000/docs>. Errores: `{"codigo": "...", "mensaje": "..."}` con 401 (sin sesión), 403 (sin permiso), 404, 409 (conflicto), 422 (datos inválidos).

## Acceso (HU-01)
| Método y ruta | Descripción |
|---|---|
| `POST /api/auth/ingresar` | `{correo, contrasena}` → sesión (cookie) |
| `POST /api/auth/salir` | Cierra la sesión (204) |
| `GET /api/auth/yo` | Usuario, rol, región, permisos y menú filtrado |
| Perfil | `nombre`, `apellido_paterno`, `apellido_materno`, `nombre_completo`, correo, rol, región/delegación, permisos, menú y bloques |
| Inicio | `bloques` contiene solo las tarjetas permitidas para el rol |

## Portal público (HU-02, sin sesión)
| Ruta | Descripción |
|---|---|
| `GET /api/publico/regiones` · `/municipios?region_id=` | Catálogo para los filtros |
| `GET /api/publico/programas?q=&estado=` | Programas con su estado (`vigente`, `historica`, `sin_convocatoria`) |
| `GET /api/publico/programas/{clave}?municipio_id=` | Detalle: PDF, formatos y delegación del municipio |
| `GET /api/publico/delegacion?municipio_id=` | Delegación de un municipio |
| `GET /api/publico/publicaciones/{id}/pdf` | PDF (solo publicadas) |
| `GET /api/publico/formatos/{clave}` | Formato descargable |

## Publicaciones (HU-03, permiso `publicaciones.gestionar`)
| Ruta | Descripción |
|---|---|
| `GET /api/publicaciones` | Lista (incluye borradores) |
| `POST /api/publicaciones` | Form: `programa, titulo, vigencia_inicio, vigencia_fin, accion=borrador\|publicar, archivo` |
| `GET/PUT/DELETE /api/publicaciones/{id}` | Ver; editar y eliminar **solo borradores** (si no, 409) |
| `GET/DELETE/PATCH /api/publicaciones/{id}/archivos/{archivo_id}` | Descargar, quitar o cambiar tipo/etiqueta de un archivo de borrador |
| `POST /api/publicaciones/{id}/publicar` | Publica un borrador (necesita PDF) |
| `GET /api/publicaciones/{id}/pdf` | Visor de la convocatoria PDF, incluso de borradores |
| Públicos `/api/publico/publicaciones/{id}/archivos/{archivo_id}` | Sirve PDF en línea y DOCX/XLSX como descarga |

## Otros
`GET /api/expedientes` (alcance por permiso) · `GET /api/dictamenes` (`dictamenes.ver`) · `GET /api/salud`.
## Solicitudes y recepción (Sprint 2)

- `GET/POST /api/solicitudes`: lista solicitudes propias / crea borrador con `programa_id` y `municipio_id`. Exige convocatoria vigente (409) y un solo borrador por usuario (409 con `campos:[{campo:"borrador_id", mensaje:"<id>"}]`). La respuesta incluye `prefolio`, `convocatoria`, `anio_convocatoria` y `anios_refrendo`.
- `GET /api/solicitudes/borrador`: el borrador en curso (o `null`). `DELETE /api/solicitudes/{id}`: descarta un borrador (409 si ya no lo es).
- `GET/PUT /api/solicitudes/{id}`: consulta propia / guarda bloques parciales `datos_501`, `datos_502` y `aviso_privacidad`. El servidor limpia lo que no aplica (tipo de persona, PMF/certificado) y estampa fecha, lugar y nombre del 502.
- `GET /api/solicitudes/catalogos/programas` (con `convocatoria_vigente`), `/municipios`, `/conceptos?programa=&anio=`: opciones del asistente.
- `GET /api/solicitudes/configuracion`: `{autollenado}`. `POST /api/solicitudes/{id}/autollenar/{1..4}`: SOLO PRUEBAS, 404 si `HABILITAR_AUTOLLENADO` es false.
- `POST /api/solicitudes/{id}/pasos/{1..5}/validar`: valida el paso antes de avanzar.
- `GET /api/solicitudes/{id}/resumen`, `GET /api/solicitudes/{id}/requisitos`: estado de pasos y checklist (con `resultado` de la revisión).
- `POST /api/solicitudes/{id}/documentos`, `DELETE .../documentos/{requisito}`, `GET .../documentos/{requisito}/archivo`.
- `POST /api/solicitudes/{id}/enviar`: revalida, registra envío y genera el acuse de envío.
- `GET /api/solicitudes/{id}/acuse-envio` y `GET /api/solicitudes/{id}/acuse` (recepción): PDF en línea; con `?descargar=true` como descarga.
- `GET /api/recepcion/solicitudes?programa=&estado=&municipio=&fecha_desde=&fecha_hasta=`: bandeja de la región autenticada.
- `GET /api/recepcion/solicitudes/{id}`: datos 501/502, documentos con `resultado`, `puede_generar_folio` y `pendientes_revision`.
- `PUT /api/recepcion/solicitudes/{id}/documentos/{requisito}/revision`: `{resultado:"cumple"|"no_cumple", observacion}` (observación obligatoria con `no_cumple`).
- `POST /api/recepcion/solicitudes/{id}/recibir`: `{observacion}`. Con todos los obligatorios en ✓: folio, expediente y acuse; si no, `con_faltantes` sin folio ni acuse.
- `GET /api/recepcion/solicitudes/{id}/acuse/archivo`, `.../acuse-envio/archivo` (`?descargar=true`), `.../documentos/{requisito}/archivo`: vista en línea o descarga.
- `GET /api/expedientes`, `GET /api/expedientes/{id}` (solo lectura, con convocatoria y documentos) y `GET /api/expedientes/{id}/documentos/{doc}/archivo`.

### HU-08 a HU-11
- `GET /api/seguimiento/plazos` (Delegación): requerimientos con `dias_restantes` y `situacion` (`en_plazo|por_vencer|vencido|cumplido`). `POST /api/seguimiento/vencimientos`: desecha solicitudes con plazo vencido.
- `GET /api/seguimiento/solicitudes/{id}/requerimiento` y `POST .../reenviar` (persona solicitante). `GET /api/seguimiento/notificaciones`: mis correos.
- `GET|PUT /api/seguimiento/dias-inhabiles`, `DELETE .../{fecha}` (el cambio requiere `publicaciones.gestionar`).
- `GET /api/visitas`, `GET /api/visitas/programables`, `POST /api/visitas {solicitud_id,tecnico_id,fecha}`, `GET /api/visitas/{id}`, `PUT .../diagnostico`, `POST .../evidencias`, `GET .../evidencias/{archivo}`, `POST .../cerrar`, `POST .../no-realizada {causa}`.
- `GET /api/poligonos/pendientes`, `GET|PUT /api/poligonos/solicitudes/{id}` (`{vertices:[{lat,lon}]}`), `POST /api/poligonos/coordenadas` (archivo CSV/TXT → vértices).
- `GET /api/dictamenes` (bandeja), `GET /api/dictamenes/solicitudes/{id}`, `PUT .../borrador`, `POST .../emitir`, `GET .../archivo` (PDF; `?descargar=true`).

### HU-12 a HU-16 (Sprint 4)
- `GET /api/juridico/pendientes`, `GET|PUT /api/juridico/solicitudes/{id}`, `POST .../emitir`, `GET .../archivo` (`juridico.dictaminar` / `juridico.ver`).
- `GET /api/priorizacion/convocatorias`, `GET|POST .../{id}/puntajes`, `GET|POST .../{id}/propuesta`, `POST .../{id}/propuesta/enviar`, `GET|POST /api/priorizacion/solicitudes/{id}/puntaje`.
- `GET /api/comite/convocatorias`, `GET /api/comite/convocatorias/{id}` (con `listados` y dictámenes por solicitud), `PUT .../acuerdos`, `PUT .../votos`, `POST .../acta/emitir`, `GET .../acta/archivo`.
- `GET /api/resultados/convocatorias`, `GET /api/resultados/convocatorias/{id}`, `POST .../vista-previa` y `POST .../publicar` con `{listados: [...]}` (409 sin acta o si ya se publicó; 422 sin listados), `GET .../pdf` (`resultados.publicar`).
- Públicas, sin sesión: `GET /api/publico/resultados`, `GET /api/publico/resultados/{id}` (404 si no se ha publicado) y `GET .../pdf` (`?descargar=true`).

Todos los errores 422 incluyen `{"codigo":"datos_invalidos","mensaje":"...","campos":[{"campo":"...","mensaje":"..."}]}`. Las rutas privadas verifican propietario o región en backend.

### HU-17 a HU-26 (3 programas completos, entrega 1)
- Contratos: `GET /api/contratos` (bandeja y aprobadas sin contrato), `POST /api/contratos/solicitudes/{id}` (`{actividades: [claves]}`; la respuesta trae `actividades_opciones`), `PUT /api/contratos/{id}`, `POST .../enviar`, `POST .../liberar`, `POST .../observar {observaciones}`, `GET /api/contratos/{id}`, `GET .../archivo` y `.../archivo-firmado` (`contratos.ver`, `contratos.elaborar`, `contratos.revisar`).
- Firma: `GET /api/contratos/mio/{solicitud_id}` y `.../archivo` (persona dueña, solo con contrato liberado), `POST /api/contratos/{id}/firmado` (PDF), `POST .../validar-firma {aceptar, motivo}` y `POST /api/contratos/vencidos/procesar` (`contratos.validar_firma`, con alcance por región).
- Apoyos: `GET /api/apoyos/pendientes`, `POST|GET /api/apoyos/solicitudes/{id}` (`apoyos.calcular` / `apoyos.ver`). 409 si no está `contratada` o si el cálculo ya quedó fijo.
- Pagos: `GET /api/pagos` (por solicitar y solicitudes), `POST /api/pagos/ministraciones/{id}/solicitar` (`pagos.solicitar`), `POST /api/pagos/solicitudes/{id}/pagar {fecha, monto, medio:"cheque", referencia}` y `POST /api/pagos/vencidas/procesar` (`pagos.registrar`), `GET .../solicitudes/{id}` y `.../oficio` (`pagos.ver`).
- Informe final (solo CC): `POST|GET /api/solicitudes/{id}/informe-final` (multipart `informe` y `evidencias`; persona dueña).
- Verificación: `GET /api/cumplimiento/pendientes`, `POST /api/cumplimiento/solicitudes/{id}/verificacion {porcentaje_cumplimiento, observaciones}`, `GET .../solicitudes/{id}` y `.../minuta` (`cumplimiento.verificar`).
- Pagos, medios: `medio` puede ser `cheque` o `deposito` (este exige CLABE; 409 sin ella) y el pago se detiene (409) con la solicitud `suspendida`, `posible_incumplimiento` o en `baja`.
- Cierre: `GET /api/cierre/convocatorias`, `GET .../{id}`, `POST .../{id}/cerrar`, `GET .../{id}/archivo` (`cierre.ejecutar`). Cerrada, la convocatoria responde 409 a contratos, apoyos, pagos, informe y verificación.

### HU-19, HU-25, HU-28 y HU-35 (3 programas completos, entrega 2)
- CLABE: `GET|PUT /api/contratos/mio/{solicitud_id}/datos-bancarios` (multipart `titular`, `banco`, `clabe`, `caratula` opcional; solo con contrato firmado; la CLABE sale enmascarada; persona dueña).
- Incumplimientos: `GET /api/incidencias`, `GET .../solicitudes/{id}`, `POST .../solicitudes/{id}` (multipart `causa`, `fecha_deteccion`, `descripcion`, `accion` suspension|baja, `evidencias` obligatoria) y `POST .../{id}/levantar {motivo}` (`incidencias.ver` / `incidencias.registrar`).
- Sustitución: `GET /api/sustituciones`, `GET .../bajas/{id}` y `POST .../bajas/{id} {candidata_id?, motivo?}` (`sustituciones.ver` / `sustituciones.aplicar`). 409 sin candidatos, si no cabe o si ya se sustituyó; 422 si elige otra que no es la primera sin motivo.
- Consulta: `GET /api/solicitudes/resultado?folio=...` (persona solicitante; un folio ajeno responde 404 igual que uno inexistente).
