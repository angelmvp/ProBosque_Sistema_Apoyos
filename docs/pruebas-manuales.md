# Pruebas manuales por historia de usuario

Guía para **ver y probar el sistema a mano**: para el equipo, para las demostraciones con el profesor y para que Claude pueda hacer una prueba visual (por ejemplo, meter datos y consultar las solicitudes de una convocatoria). Está ordenada por sprint e historia (HU); cada una indica **qué usuario** hace falta, **qué pantalla**, **qué datos de prueba** y **qué se debe ver**.

La numeración de sprints es la de las carpetas de `docs/` (ver [estado-del-repo.md](estado-del-repo.md); el Backlog v5 etiqueta distinto algunos sprints). Las pruebas automáticas de cada criterio de aceptación están en `backend/pruebas/`.

## 0. Antes de empezar

| Qué | Dónde |
|---|---|
| Sistema (portal) | <http://localhost:3000> |
| API con documentación interactiva | <http://localhost:8000/docs> |
| pgAdmin | <http://localhost:5050> (`admin@probosque.com` / `admin`; el servidor pide la contraseña `probosque`) |
| Masa forestal (módulo aparte) | <http://127.0.0.1:4173/> (ver su README) |

- Levantar: `docker compose up --build` (sin `.env`). Contraseña de **todos** los usuarios: `Probosque2026!`.
- Cada paso lo hace un usuario distinto: usa una ventana normal y una privada, o pulsa **Salir** (encabezado) entre pasos.
- **No uses `docker compose down -v` sin confirmarlo con el equipo: borra todos los datos.**
- Los correos no salen: se guardan en la bandeja de salida (tabla `notificaciones`, ver la sección 3).

## 1. Usuarios de prueba

| Usuario (`@probosque.test`) | Rol | Pantallas que ve (menú) |
|---|---|---|
| `solicitante` | Persona solicitante (Sofía) | Convocatorias (`/`), Mis solicitudes |
| `solicitante2` a `solicitante6` | Personas solicitantes de demostración (Sara, Sergio, Silvia, Saúl, Sonia) | Igual que `solicitante`; sirven para tener varias solicitudes por convocatoria |
| `delegacion.toluca` | Delegación Regional Forestal, Región I Toluca | Expedientes, Recepción, Plazos, Visitas, Polígonos |
| `coordinador.tecnico` | Coordinador técnico | Visitas (programar), Expedientes |
| `tecnico.campo` | Técnico de campo | Visitas, Polígonos, Expedientes |
| `tecnico.dictaminador` | Técnico dictaminador | Dictámenes, Visitas, Polígonos, Expedientes |
| `unidad.juridica` | Unidad Jurídica | Dictamen jurídico, Priorización (consulta) |
| `direccion.general` | Dirección General (también Secretaría Técnica del comité) | Publicaciones, Expedientes, Dictamen jurídico (consulta), Priorización, Comité, Resultados |
| `direccion.restauracion` | Dirección de Restauración y Fomento Forestal | Dictámenes (consulta), Expedientes, Dictamen jurídico (consulta), Priorización, Resultados |
| `finanzas` | Finanzas | Sin permisos todavía (se usará en el pago de los flujos completos) |

Acceso denegado: entra como `solicitante` y abre `/dictamenes`, `/juridico` o `/comite`; debe negarlo y quedar en la bitácora.

## 2. Datos de prueba reutilizables

**Ya cargados al levantar** (si `CARGAR_DATOS_DEMO` no es `false`):
- Convocatorias (todas ficticias): Capturando Carbono (presupuesto $1,000,000, 3 cupos, $8,000/ha), Plantaciones Sustentables ($800,000, 3 cupos, $6,000/ha), Restauración Hidrológico-Forestal ($1,200,000, 3 cupos, $10,000/ha) y Servicios Ambientales (concluida, histórica).
- 3 expedientes `DEMO-0001` a `DEMO-0003` (regiones I y II) para ver el alcance por delegación.
- Catálogo de personas incumplidas (para el dictamen jurídico): CURP `DEMO000101HMCINC01` (incumplimiento), `DEMO000202MMCADE02` (adeudo), `DEMO000303HMCINC03` (incumplimiento). `DEMO000404MMCADE04` ya no está vigente, así que **no** debe dar coincidencia.
- No hay solicitudes: las creas tú (secciones 4 y 5) o cargas el **atajo de la sección 2.1**.

**Para capturar a mano:**
- **Municipio:** elige **Toluca** (Región I) para que `delegacion.toluca` vea la solicitud.
- **Autollenado** (botón «Autollenar con datos de prueba» en los pasos 1 a 4 de la solicitud): rellena una persona ficticia con **5 ha**, CURP `PEGJ840315HMCRRN08`, y en los pasos 3 y 4 adjunta PDF de ejemplo. Se puede cambiar cualquier campo después.
- **Evidencia y documentos:** cualquier PDF, JPG o PNG de menos de 10 MB.
- **Polígono de ~5 ha en Toluca** (pega estas líneas en la carga de coordenadas, `lat,lon`, o captúralas una por una):
  ```
  19.290000,-99.650000
  19.290000,-99.647869
  19.292011,-99.647869
  19.292011,-99.650000
  ```
  Para ~2 ha usa `19.29,-99.65 · 19.29,-99.648653 · 19.291272,-99.648653 · 19.291272,-99.65`. Un cuadro de 0.2 ha (`19.29,-99.65 · 19.29,-99.649574 · 19.290402,-99.649574 · 19.290402,-99.65`) sirve para ver el caso «no elegible» de RHF (mínimo 0.25 ha).
- **Variar el puntaje** (HU-13): en el dictamen técnico las casillas de viabilidad (`zona prioritaria`, `sin sobreposición`, `primera vez`) suben el puntaje; varía las hectáreas (el monto es hectáreas × tarifa).

### 2.1 Atajo: cargar el escenario de demostración

Un comando deja **24 solicitudes ficticias ya en cada etapa**, sin teclear nada (tarda unos 30 segundos):

```bash
docker compose exec backend python -m app.semillas.flujo_demo
```

No inserta datos directos: maneja la API del propio sistema con los usuarios de prueba, igual que una persona en las pantallas. Se corre **a voluntad** (no al arrancar). Usa las semillas de demostración y exige una base **sin solicitudes**: si ya hay, se detiene sin tocar nada. Para repetirlo hay que reiniciar los datos (`docker compose down -v`, que borra todo: confírmalo antes).

| Programa | Hasta dónde llega | Qué verás |
|---|---|---|
| Capturando Carbono (6 solicitudes) | **Resultados publicados** | `/resultados` público con 3 aprobadas, 1 en lista de espera por presupuesto, 1 no aprobada por el comité y 1 no procedente; acta emitida en `/comite` |
| Plantaciones Sustentables (6 + 6) | **Acta emitida, sin publicar** | `/resultados` de Dirección con «Por publicar»; 3 aprobadas, 2 en lista de espera por cupo y 1 no procedente. Además 6 solicitudes en etapas anteriores: enviada, con faltantes, recibida (2, una con visita programada), dictaminada por el técnico (pendiente de jurídico) y no procedente técnica |
| Restauración Hidrológico-Forestal (6) | **Propuesta enviada al comité** | `/comite` con la sesión pendiente: falta registrar acuerdos y votos y emitir el acta |

**Qué historias cubre** (de HU-04 a HU-16; cada una se dispara por la API, sin inserts directos):

| HU | Qué deja el escenario | Casos que **no** cubre (pruébalos a mano) |
|---|---|---|
| 04, 05, 06 | Solicitudes creadas, con documentos y enviadas, de 6 personas en 3 programas | Borradores a medias y validaciones con error |
| 07 | Recibidas con folio y acuse | — |
| 08 | Una solicitud con faltantes y plazo abierto (Plantaciones Sustentables) | Reenvío por la persona solicitante y vencimiento del plazo |
| 09 | Visitas cerradas con diagnóstico y evidencia, y una visita solo programada | Visita «no realizada» y reprogramación |
| 10 | Polígono de cada solicitud | Polígono no elegible (por ejemplo, 0.2 ha en Restauración) |
| 11 | Dictamen técnico «Procede» y uno «No procede» (otro pago ambiental) | — |
| 12 | Jurídico «Procedente» y «No procedente» (CURP del catálogo de incumplidos) | — |
| 13 | Puntajes con valores distintos | — |
| 14 | Propuestas con cupo, presupuesto y lista de espera | Lista de espera por presupuesto en Plantaciones y Restauración (tienen tope de hectáreas) |
| 15 | Acta emitida en Capturando Carbono y Plantaciones, con una decisión cambiada por el comité en Capturando Carbono | Comité pendiente en Restauración (queda sin sesión a propósito) |
| 16 | Resultados publicados solo en Capturando Carbono | Plantaciones queda «por publicar» a propósito |

No toca HU-01 (solo inicia sesión con los usuarios que ya existen) ni HU-02 y HU-03 (usa las convocatorias que carga `demo.py`). Sprint 5 y flujos completos no existen todavía; cuando se construyan, el escenario se extiende.

Cada solicitud es de una persona distinta (`solicitante` a `solicitante6`, municipio Toluca) con puntajes variados. Con esto puedes mostrar cualquier pantalla de HU-04 a HU-16 sin armar datos: la bandeja de `delegacion.toluca`, `/plazos`, `/visitas`, `/juridico`, `/priorizacion`, `/comite` y `/resultados`.

Para ver **el flujo completo a mano** (por ejemplo en una demo con el profesor), no lo cargues: usa los recorridos de la sección 5 con una base limpia. La lista de espera por presupuesto solo sale en Capturando Carbono porque PS y RHF tienen un tope de hectáreas.

La prueba `pruebas/test_flujo_demo.py` ejecuta este escenario contra la base de pruebas para que no se rompa.

## 3. Consultar datos sin pantallas (para Claude y para depurar)

Contar y ver solicitudes por convocatoria (en pgAdmin, o en la terminal):

```bash
docker compose exec db psql -U probosque -d probosque -c "SELECT s.id, COALESCE(f.valor,'(sin folio)') AS folio, s.estado, pr.nombre AS programa, p.titulo FROM solicitudes s JOIN publicaciones p ON p.id=s.publicacion_id JOIN programas pr ON pr.id=p.programa_id LEFT JOIN folios f ON f.solicitud_id=s.id ORDER BY s.id;"
```

Correos que «se enviaron»: `SELECT destinatario, asunto, tipo, creada_en FROM notificaciones ORDER BY id DESC;`

Por la API, con una sesión (la cookie viaja en el archivo):

```bash
curl -c cookies.txt -X POST http://localhost:8000/api/auth/ingresar -H "Content-Type: application/json" \
  -d '{"correo":"direccion.general@probosque.test","contrasena":"Probosque2026!"}'
curl -b cookies.txt http://localhost:8000/api/publicaciones          # convocatorias (id, estado)
curl -b cookies.txt http://localhost:8000/api/expedientes            # expedientes visibles para ese rol
curl http://localhost:8000/api/publico/resultados                    # resultados publicados (sin sesión)
```

La documentación interactiva (`/docs`) permite probar cada ruta. Para dejar datos armados sin teclear, las pruebas automáticas ya recorren todo el flujo (`docker compose exec backend pytest -q pruebas/test_flujo_sprint4y5.py`), pero usan una base aparte (`probosque_pruebas`) y no dejan datos en la de desarrollo.

## 4. Recorrido por historia

### Sprint 1

**HU-01 · Acceso por rol** · usuario: cada uno de la sección 1 · `/ingresar`, `/inicio`, `/perfil`
- Ingresa con cada usuario: el menú y los bloques de inicio deben ser los de su fila; `/perfil` muestra su rol y región.
- Con `solicitante` abre `/dictamenes` → acceso denegado. Datos: ninguno.

**HU-02 · Portal de convocatorias** · sin sesión · `/` y `/programas/{clave}`
- En `/` busca por nombre y filtra por estado (vigente, histórica, sin convocatoria). Abre `/programas/capturando_carbono`: visor de la convocatoria, documentos etiquetados y formatos `.docx` descargables.
- Agrega `?municipio=<id>` (o elige municipio en la pantalla) para ver la Delegación que atiende.
- Datos: las convocatorias demo; claves de programa: `capturando_carbono`, `plantaciones_sustentables`, `restauracion_hidrologico_forestal`, `servicios_ambientales_hidrologicos` (histórica), `manejo_forestal_sustentable` y `guardabosques` (sin convocatoria).

**HU-03 · Publicaciones** · `direccion.general` · `/admin/publicaciones`
- «Nueva»: programa **sin convocatoria vigente** (por ejemplo `manejo_forestal_sustentable`), título, vigencia, un PDF como convocatoria, más archivos etiquetados (PDF/DOCX/XLSX). Guarda como borrador, edítalo y publícalo; aparece en el portal.
- Una publicada ya no se edita ni se elimina. Publicar otra con vigencia traslapada en el mismo programa → 409.
- Para programas con priorización captura **presupuesto, cupos y tarifa por ha** (los usa HU-14). Datos: un PDF cualquiera.

### Sprint 2

**HU-04 · Asistente de solicitud** · `solicitante` · `/solicitudes`, `/solicitudes/nueva`, `/solicitudes/{id}/paso/{1..5}`
- Elige un programa con convocatoria vigente y municipio **Toluca**. Se crea un borrador con prefolio `PRE-CC2026-01`. Pasos 1 (Solicitud Única) y 2 (Registro de Información): usa **Autollenar**.
- Prueba validaciones: deja la suma de conceptos distinta a la superficie total, o una CURP inválida → errores por campo. Solo un borrador por usuario (el segundo intento da 409 con enlace al borrador). Datos: autollenado (sección 2).

**HU-05 · Documentos de identidad** · `solicitante` · paso 3
- Autollenar adjunta PDF de ejemplo. Prueba sustituir un documento, subir un `.docx` o un archivo de más de 10 MB → debe rechazarlos con explicación.

**HU-06 · Propiedad, requisitos y envío** · `solicitante` · pasos 4 y 5
- Con documentos completos, el botón de envío se habilita; sin ellos queda bloqueado y lista los pendientes. Al enviar: acuse de envío (PDF) en `/solicitudes/{id}/confirmacion`. Datos: autollenado.

**HU-07 · Recepción regional y acuse** · `delegacion.toluca` · `/recepcion`, `/recepcion/{id}`
- Abre la solicitud enviada, marca cada documento ✓ «Cumple» y pulsa **Generar folio y acuse**: folio `CC2026-01`, expediente y acuse de recepción (PDF). La Delegación solo ve su región: `delegacion.toluca` no ve solicitudes de municipios de la Región II.
- Con algún ✗ queda `con_faltantes`, sin folio (sigue en HU-08). Expedientes: `/expedientes`.

### Sprint 3

**HU-08 · Faltantes y plazo** · `delegacion.toluca` (registra) y `solicitante` (repone) · `/recepcion/{id}`, `/plazos`, `/solicitudes/{id}/confirmacion`
- En una solicitud enviada marca un documento ✗ «No cumple» con observación y registra los faltantes: queda `con_faltantes`, se crea el requerimiento (10 días hábiles) y se guarda el correo en `notificaciones`.
- `solicitante`: ve «Documentos por corregir», repone solo el documento rechazado y pulsa **Reenviar solicitud**. `delegacion.toluca`: revisa de nuevo. En `/plazos`: En plazo / Por vencer / Vencido.
- **Vencimiento (CA-2):** fuerza la fecha con `UPDATE requerimientos SET fecha_limite = current_date - 1 WHERE estado = 'abierto';` y abre `/plazos`: la solicitud queda `desechada`.
- Días inhábiles: `direccion.general` los administra (`PUT /api/seguimiento/dias-inhabiles`, desde `/docs`).

**HU-09 · Visita técnica y diagnóstico** · `coordinador.tecnico` (programa), `tecnico.campo` (diagnostica) · `/visitas`, `/visitas/{id}`
- Requiere una solicitud **con folio** (HU-07). `coordinador.tecnico`: programa visita con un técnico y fecha de hoy en adelante.
- `tecnico.campo`: abre la visita, captura cobertura y accesibilidad, sube una imagen como evidencia y **Cerrar visita** → PDF del diagnóstico en el expediente (`diagnosticado`).
- Caso «no se realizó»: registra la causa en una visita nueva; el expediente queda `en_espera` y la solicitud reaparece para reprogramar. Datos: una imagen JPG/PNG.

**HU-10 · Polígono** · `tecnico.campo` · `/poligonos`, `/poligonos/{solicitud}`
- Captura los vértices de la sección 2 (5 ha). Debe guardarse con su superficie y marcar «coincide con la declarada» (el autollenado declara 5 ha); el expediente pasa a `poligono_registrado`.
- Prueba: 2 vértices (error), coordenadas fuera de México (error), líneas que se cruzan (error). En **Restauración Hidrológico-Forestal** el cuadro de 0.2 ha se guarda como **no elegible**. También funciona la carga de un archivo CSV/TXT.

**HU-11 · Dictamen técnico** · `tecnico.dictaminador` · `/dictamenes`, `/dictamenes/{id}`
- Requiere folio, visita cerrada y polígono. Se ven solos «superficie coincide» y «evidencia fotográfica». Marca zona elegible y vegetación acorde, elige **Procede**, escribe el fundamento y emite: PDF en el expediente y estado `dictaminada`.
- Casillas de viabilidad (se usan en el puntaje): zona prioritaria, sin sobreposición y primera vez.
- Marca «el predio ya recibe otro pago por servicios ambientales»: el resultado se fuerza a **No procede** y la solicitud queda `no_procedente`.
- `direccion.restauracion` consulta la bandeja.

### Sprint 4

Necesitan solicitudes **dictaminadas** (sección 5, recorrido A). Para ver priorización y lista de espera, que sean **al menos 4 solicitudes de la misma convocatoria** (CC tiene 3 cupos).

**HU-12 · Dictamen jurídico** · `unidad.juridica` · `/juridico`, `/juridico/{id}`
- La bandeja muestra solo solicitudes `dictaminada`. Abre una: se ve el dictamen técnico previo. Elige **Procedente**, escribe el motivo y emite: PDF, estado `factible` y correo.
- **No procedente:** captura la CURP `DEMO000202MMCADE02` (o `DEMO000101HMCINC01`) en el Registro de Información (paso 2) **antes de enviar**. Jurídica muestra la coincidencia con el catálogo de incumplidos y el resultado se fuerza a no procedente, con motivo obligatorio.
- La sanción PROFEPA solo se aclara en el aviso, no cambia el resultado.

**HU-13 · Puntaje** · `direccion.restauracion` o `direccion.general` · dentro de `/priorizacion/{convocatoria}`
- Las solicitudes `factible` traen su puntaje (tabla de 100 puntos con valores de referencia). «Ver criterios» desglosa dato, origen y puntos. `unidad.juridica` también puede consultarlo.
- Para variar el puntaje: cambia las casillas de viabilidad en HU-11 o las hectáreas.

**HU-14 · Priorización y lista de espera** · `direccion.restauracion` o `direccion.general` · `/priorizacion`, `/priorizacion/{id}`
- **Calcular prioridad** → **Generar propuesta**: lista por puntaje con el corte por presupuesto y cupos (lo que no cabe pasa a «Lista de espera» con motivo). **Enviar a aprobación** congela los puntajes.
- Datos: la convocatoria debe tener presupuesto, cupos y tarifa (las demo ya los traen). Para ver la lista de espera **por presupuesto**, publica una convocatoria con presupuesto bajo.

**HU-15 · Comité** · `direccion.general` · `/comite`, `/comite/{id}`
- Pon la fecha de sesión y guarda los acuerdos (cambiar lo propuesto exige motivo). Marca presentes y votos de los 5 integrantes (ficticios) y guarda: quórum = más de la mitad presentes, y más votos a favor que en contra.
- Revisa los listados (aprobados, lista de espera, no procedentes con su motivo) y pulsa **Emitir acta y autorizar publicación de listados**: acta con número `ACUERDO-CC-2026-001` y PDF; las solicitudes pasan a `aprobada`, `lista_espera` o `no_aprobada`; el solicitante recibe correo. Con la acta emitida, nada se edita.
- Prueba de falla: guarda solo 2 presentes → 422 «no hay quórum».

**HU-16 · Publicación de resultados** · `direccion.restauracion` o `direccion.general` (publica); cualquiera sin sesión (consulta) · `/resultados`, `/resultados/{id}`
- «Por publicar» → **Revisar y publicar**: elige listados, **Vista previa** y **Publicar resultados**. Solo con acta emitida; una sola vez.
- En ventana privada, `/resultados` muestra los resultados con nombre censurado (`S***a P***a E***o`), sin CURP, montos ni motivos, y el PDF se abre y descarga.

### Masa forestal (módulo independiente)

Se corre aparte: `masa-forestal/.venv/Scripts/python.exe masa-forestal/server/http_server.py` y se abre <http://127.0.0.1:4173/>. Ver `masa-forestal/README.md`.

### 3 programas completos · entrega 1 (HU-17 a HU-26)

Con el escenario de demostración (`docker compose exec backend python -m app.semillas.flujo_demo`, base sin solicitudes) ya hay solicitudes en cada etapa. Contraseña `Probosque2026!`.

| Qué probar | Con quién | Dónde |
|---|---|---|
| Elaborar contrato de una aprobada, enviarlo | `direccion.general` o `direccion.restauracion` | `/contratos` |
| Observar y liberar el contrato | `unidad.juridica` | `/contratos/{id}` |
| Descargar, subir el firmado | `solicitante` (dueña) | `/solicitudes/{id}/contrato` |
| Aceptar o rechazar la firma; procesar vencidos | `delegacion.toluca` | `/contratos/{id}` |
| Calcular apoyo y ver ministraciones | `finanzas` | `/apoyos` |
| Solicitar el pago de una ministración | `direccion.restauracion` | `/pagos` |
| Registrar el pago con cheque | `finanzas` | `/pagos` |
| Informe final (solo CC) | `solicitante` | `/solicitudes/{id}/contrato` |
| Verificar en campo (probar 69 % y 100 %) | `delegacion.toluca` | `/verificaciones` |
| Cierre del ejercicio (bloqueos y cierre) | `direccion.general` | `/cierre` |

Comprueba también el acceso denegado (por ejemplo `/pagos` con `solicitante`) y que en la convocatoria cerrada de RHF ya no se puede operar.

### 3 programas completos · entrega 2 (HU-19, 25, 28 y 35)

> **Estado:** estas pruebas manuales **todavía no se han hecho** (solo hay pruebas automáticas). La rama estable es `main`; `3ProgramasCompletos` no lo es hasta cerrar este recorrido.

Con el mismo escenario de demostración. La solicitud de Capturando Carbono `contratada` ya trae su CLABE; la persona en lista de espera de esa convocatoria sirve para la sustitución. Para no gastar los datos de la demo, repite los pasos 3 y 4 con una base limpia o con solicitudes nuevas.

| Qué probar | Con quién | Dónde |
|---|---|---|
| Registrar o corregir la CLABE (probar 17 dígitos y un dígito verificador incorrecto) | `solicitante` (dueña, contrato firmado) | `/solicitudes/{id}/datos-bancarios` |
| Pagar por depósito (sin CLABE responde error) | `finanzas` | `/pagos` |
| Registrar una suspensión o baja con evidencia (sin evidencia se rechaza) | `unidad.juridica` | `/incumplimientos` |
| Levantar una suspensión con motivo | `unidad.juridica` | `/incumplimientos/{id}` |
| Sustituir una baja con la lista de espera | `direccion.general` o `direccion.restauracion` | `/sustituciones` |
| Consultar el resultado por folio propio, ajeno e inexistente | `solicitante` | `/mi-resultado` |

Comprueba que un folio ajeno responde igual que uno inexistente, que con la solicitud suspendida `/pagos` ya no deja pagar, y que `/cierre` queda bloqueado mientras haya una suspensión sin resolver.

## 5. Recorridos completos (con datos listos)

**A. De la solicitud a los resultados (una persona)** — tarda unos 15 minutos. Con el atajo de la sección 2.1 ya está hecho para 18 solicitudes.
1. `solicitante`: crea la solicitud en Capturando Carbono, Toluca, autollenado en los pasos 1 a 4, envía (HU-04 a 06).
2. `delegacion.toluca`: todo ✓, genera folio y acuse (HU-07).
3. `coordinador.tecnico`: programa la visita. `tecnico.campo`: diagnóstico, evidencia, cierra; captura el polígono de 5 ha (HU-09, 10).
4. `tecnico.dictaminador`: dictamen técnico «Procede» con las casillas de viabilidad (HU-11).
5. `unidad.juridica`: dictamen jurídico «Procedente» (HU-12).
6. `direccion.restauracion`: calcula, genera la propuesta y la envía (HU-13, 14).
7. `direccion.general`: acuerdos, votos y acta (HU-15).
8. `direccion.restauracion`: publica los resultados (HU-16). Sin sesión, revisa `/resultados`.

**B. Con lista de espera:** repite A con `solicitante2`, `solicitante3` y `solicitante4` (misma convocatoria de Capturando Carbono; cambia las hectáreas y las casillas de viabilidad para tener puntajes distintos). Con 3 cupos, la cuarta queda en lista de espera.

**C. Con un no procedente jurídico:** en una de las solicitudes captura la CURP `DEMO000202MMCADE02` antes de enviar. Aparece en el listado «No procedentes» del comité (con motivo) y, sin motivo, en el público.

**D. Faltantes y vencimiento:** a una solicitud nueva ponle un ✗ en la recepción (HU-08), repone los documentos o fuerza el vencimiento con el `UPDATE` de la sección 4.

**E. Acceso denegado:** con cada rol abre una pantalla que no es suya (por ejemplo `/comite` con `unidad.juridica`).
