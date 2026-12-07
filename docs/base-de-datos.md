# Base de datos (PostgreSQL 16)

Migraciones con Alembic (`backend/alembic/versions`). Se aplican solas al arrancar (`alembic upgrade head`).

```mermaid
erDiagram
    ROL ||--o{ USUARIO : tiene
    ROL }o--o{ PERMISO : roles_permisos
    REGION ||--o{ USUARIO : "delegación (opcional)"
    REGION ||--o{ MUNICIPIO : agrupa
    REGION ||--o{ EXPEDIENTE : atiende
    PROGRAMA ||--o{ EXPEDIENTE : de
    PROGRAMA ||--o{ PUBLICACION : tiene
    PUBLICACION ||--o{ PUBLICACION_ARCHIVO : tiene
    ARCHIVO ||--o{ PUBLICACION_ARCHIVO : asociado
    USUARIO ||--o{ PUBLICACION : crea_publica
    USUARIO ||--o{ BITACORA : genera
    USUARIO ||--o{ SOLICITUD : inicia
    SOLICITUD ||--o{ DOCUMENTO_SOLICITUD : checklist
    REQUISITO ||--o{ DOCUMENTO_SOLICITUD : define
    ARCHIVO ||--o{ DOCUMENTO_SOLICITUD : adjunto
    SOLICITUD ||--o{ SUPERFICIE_SOLICITUD : captura
    CONCEPTO_SUPERFICIE ||--o{ SUPERFICIE_SOLICITUD : catálogo
    SOLICITUD ||--o| FOLIO : recibe
    SOLICITUD ||--o| RECEPCION : revisa
    SOLICITUD ||--o| ACUSE : genera
```

- **Región = Delegación Regional Forestal** (9 regiones, I a IX). Domicilio, teléfono y horario están vacíos: *por confirmar*.
- **Municipios:** los proporcionados por el equipo; la lista no es exhaustiva.
- **Usuario:** nombre, apellido paterno y apellido materno opcional.
- **Publicación:** programa, título, vigencia (inicio/fin) y `publicada_en`. Puede tener varios archivos relacionados.
- **publicacion_archivos:** relación entre publicación y archivo con `tipo`, `etiqueta` y `orden`.
- **Bitácora:** acción, recurso, resultado (`exitoso`/`fallido`/`denegado`), detalle y usuario.

Para ver los datos: pgAdmin en <http://localhost:5050>.

Nueva migración tras cambiar un modelo:
```bash
docker compose exec backend alembic revision --autogenerate -m "descripcion"
docker compose exec backend alembic upgrade head
```
## Sprint 2

Las entidades nuevas son `solicitudes`, `requisitos`, `documentos_solicitud`, `recepciones`,
`folios` y `acuses`. `programas.solicitud_en_linea` controla los programas disponibles para
el asistente. Los archivos siguen centralizados en `archivos`; un acuse es un archivo inmutable
relacionado con una solicitud.

La migración `0005` añade a `requisitos` número, grupo y condiciones de programa/tipo de persona; agrega `conceptos_superficie` y `superficies_solicitud` para guardar hectáreas por clave; `contadores_folio` conserva el consecutivo anual bajo actualización atómica; y las tres marcas del checklist se guardan en `recepciones`. Los datos JSON `solicitudes.datos_501` y `datos_502` mantienen los campos del formulario con su estructura anidada.

Documentos de solicitud conservan metadatos en `archivos` y asociación en `documentos_solicitud`. El tamaño máximo predeterminado es 10 MB, configurable con `TAMANO_MAXIMO_DOCUMENTO_MB`; los documentos aceptan PDF/JPG/PNG. Los adjuntos de publicaciones mantienen la política de tipos propia del módulo de publicaciones.

### Ajustes de la revisión (migración `0006`)

- `programas.clave_corta` (CC, PS, RHF; SAH, MFS y PEG por confirmar).
- `solicitudes.prefolio` (único) y `solicitudes.publicacion_id` (convocatoria a la que aplica).
- `contadores_folio(programa_id, anio, tipo, consecutivo)`: `tipo` = `pre` (prefolio) o `folio`; incremento atómico por programa y año. `folios` agrega `programa_id` y su unicidad pasa a `(programa_id, anio, consecutivo)`; los folios globales de 5 dígitos existentes conservan su valor.
- `recepciones` ya no tiene `solicitud_completa`, `documentos_legibles` ni `corresponden_al_programa`. `documentos_solicitud` agrega `resultado` (`cumple`/`no_cumple`), `revisado_por_id` y `revisado_en`; la observación del ✗ usa `observacion`.
- `acuses.tipo` (`envio`/`recepcion`), único por `(solicitud_id, tipo)`.
- `grupos_prioritarios(nombre, orden, peso NULL, excluyente)` y `solicitud_grupos(solicitud_id, grupo_id)`: cada grupo marcado es un registro independiente.
- `expedientes.solicitud_id` (único), `publicacion_id` y `estado`; `expediente_documentos(expediente_id, archivo_id, origen presentado|generado, tipo, etiqueta)`.

```text
programas 1─* publicaciones 1─* solicitudes *─1 usuarios
solicitudes 1─1 folios · 1─* acuses(tipo) · 1─* documentos_solicitud(resultado) · *─* grupos_prioritarios
solicitudes 1─1 expedientes 1─* expediente_documentos *─1 archivos
```

## HU-08 a HU-11 (migración 0007)
- `dias_inhabiles(fecha, descripcion)`; `requerimientos(solicitud_id, faltantes JSON, mensaje, plazo_dias_habiles, fecha_limite, estado abierto|cumplido|vencido, creado_por_id, cerrado_en)`; `notificaciones(solicitud_id, destinatario, tipo, asunto, cuerpo, enviada, error)` (bandeja de salida de correos).
- `visitas(solicitud_id, fecha_programada, tecnico_id, programada_por_id, estado, causa_no_realizada, diagnostico JSON, evidencias JSON, cerrada_en, cerrada_por_id)`.
- `poligonos(solicitud_id único, vertices JSON, superficie_calculada_ha, superficie_declarada_ha, diferencia_porcentaje, elegible, motivo)`.
- `dictamenes_tecnicos(solicitud_id único, criterios JSON, resultado, fundamento, observaciones, restriccion, estado borrador|emitido, emitido_en, archivo_id)`.
- Estados nuevos: `solicitudes.estado` ∈ `desechada`, `no_procedente`, `dictaminada`; `expedientes.estado` ∈ `abierto`, `en_visita`, `en_espera`, `diagnosticado`, `poligono_registrado`, `no_elegible`, `dictaminado`.

## HU-12 a HU-16 (migración 0008)
- `personas_incumplidas(identificador, nombre, tipo incumplimiento|adeudo, motivo, vigente)`: catálogo ficticio que consulta HU-12.
- `dictamenes_juridicos(solicitud_id único, estado borrador|emitido, resultado procedente|no_procedente, motivo, marcas de impedimento, sancion_profepa, observaciones, archivo_id)`.
- `puntajes(solicitud_id único, total, detalle JSON, congelado)`; `priorizaciones(publicacion_id único, estado propuesta|enviada_comite|cerrada, presupuesto_total, cupos_maximos)`; `priorizacion_items(posicion, puntaje, monto, resultado_propuesto asignada|lista_espera, motivo, orden_lista_espera, presupuesto_restante)`.
- `integrantes_comite` (5 ficticios), `actas_comite(priorizacion_id único, numero_acuerdo, fecha_sesion, estado borrador|emitida, quorum_requerido, archivo_id)`, `votos_comite(acta_id, integrante_id)` y `acuerdos_comite(decision aprobada|lista_espera|no_aprobada, motivo, modifica_propuesta, orden_lista_espera, monto_aprobado)`.
- `resultados_publicados(publicacion_id único, acta_id, listados JSON, fecha_emision, publicado_en, archivo_id)` y `resultados_items(listado, folio, programa, nombre_censurado, fecha_solicitud, estado, orden_lista_espera)`: **nunca** guarda el nombre completo.
- `publicaciones` gana `presupuesto_total`, `cupos_maximos` y `tarifa_por_ha`; `solicitudes.monto_solicitado`. Estados nuevos de `solicitudes.estado`: `factible`, `aprobada`, `lista_espera`, `no_aprobada`.

## HU-17 a HU-26 (migraciones 0009 y 0010)
- `contratos(solicitud_id único, tipo, estado borrador|en_revision|observado|liberado|firma_cargada|firmado|vencido, superficie_ha, actividades, monto_total, observaciones_juridico, liberado_en, fecha_limite_firma, archivo_id, archivo_firmado_id, motivo_rechazo_firma, firmado_en, fecha_fin)`.
- `calculos_apoyo(solicitud_id único, superficie_considerada_ha, tope_aplicado, monto_total)` y `ministraciones(calculo_id, numero, porcentaje, monto, condicion firma_contrato|verificacion, estado programada|solicitada|pagada)`.
- `informes_finales(solicitud_id único, archivo_id, evidencias JSON, extemporaneo)` y `verificaciones_cumplimiento(solicitud_id, porcentaje_cumplimiento, minimo_requerido, cumple, minuta_archivo_id, pago_solicitado_en)`.
- `solicitudes_pago(ministracion_id único, solicitud_id, estado solicitada|pagada|vencida, fecha_limite_pago, oficio_archivo_id)`, `pagos(solicitud_pago_id único, fecha, monto, medio, referencia, con_retraso)` y `cierres_convocatoria(publicacion_id único, resumen JSON, archivo_id)`.
- Estados nuevos de `solicitudes.estado`: `contratada`, `baja`, `verificada`, `posible_incumplimiento`, `pagada`, `concluida` y `suspendida` (este último lo usa la entrega 2). Dinero en `Numeric(14,2)` con `Decimal`. `cuentas_bancarias`, incidencias y sustituciones llegan con la entrega 2.

## HU-19, HU-25 y HU-35 (migración 0011)
- `cuentas_bancarias(solicitud_id único, titular, banco, clabe, caratula_archivo_id, registrada_en, actualizada_en)`: la API solo la devuelve enmascarada.
- `incidencias(solicitud_id, causa, fecha_deteccion, descripcion, accion suspension|baja, estado vigente|levantada|superada, estado_previo, evidencias JSON, registrada_por_id, motivo_levantamiento, levantada_en)`.
- `sustituciones(baja_solicitud_id único, sustituta_solicitud_id único, monto_liberado, monto_aprobado, motivo, omitidas JSON, aplicada_por_id, aplicada_en)`: el acta del comité no se edita, el contrato de la sustituta toma de aquí su monto.
- `ministraciones.estado` y `solicitudes_pago.estado` ganan el valor `cancelada` (baja por HU-25).
