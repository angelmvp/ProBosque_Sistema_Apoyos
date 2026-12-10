# Checkpoints de la prueba manual por flujo

Dónde va la prueba manual del ciclo de vida de cada programa, para que cualquier sesión (persona o Claude) la retome sin repetir pasos. **Actualiza este archivo al terminar cada paso.**

- **Después de bajar cambios del frontend usa `docker compose up --build -d -V`** (se agregó `leaflet`; sin `-V` el contenedor conserva las dependencias viejas).
- Orden y usuarios: `ciclo-de-vida-cc_conUsuarios.html`, `ciclo-de-vida-ps_conUsuarios.html` y `ciclo-de-vida-rhf_conUsuarios.html` (esta carpeta).
- Pasos detallados: `docs/pruebas-manuales.md`, sección 4 (HU-04 a HU-26) y sección 5 (recorridos A y F).
- Manda el backlog `Backlog_PROBOSQUE_v5.xlsx` (Google Drive). Lo ya resuelto: `docs/decisiones.md`.
- Contraseña de todos los usuarios de prueba: `admin123`. La base se recorre desde cero (no se carga `flujo_demo`).
- Revisa el estado en la base después de cada paso: `docker compose exec -T db psql -U probosque -d probosque`.
- Al aplicar correcciones, no se corren pruebas automáticas: el equipo las revisa a mano.
- **Después de cada corrección, vuelve a montar los contenedores con `docker compose up --build -d`** (Claude lo hace al terminar el cambio) antes de probar en el navegador; si no, el frontend sigue con la versión anterior.

## Orden de trabajo por paso (una sesión de Claude por paso)

1. **Leer** `CLAUDE.md` y este archivo; si el paso tiene pantalla, comparar con su mockup (`mockupsIMG/Mockups_HTML/HUxx*.dc.html`) antes de dar los pasos.
2. **Probar:** la persona prueba en el navegador; Claude da los pasos y revisa la base.
3. **Corregir** lo que pida el profesor o el equipo: código, `docker compose up --build -d` y nota en `docs/decisiones.md` como decisión tomada (jerarquía: profesor > mockups del equipo > nosotros). Sin pytest ni `npm run tipos`: el equipo revisa a mano.
4. **Revisar la base** al terminar el paso y **actualizar este checkpoint** (renglón del paso, siguiente paso, solicitudes en la base y hallazgos).
5. **Commit y push** solo cuando la persona lo pida, en español y sin `Co-Authored-By`.
6. **Mini prompt:** Claude escribe el prompt para la siguiente sesión con el estado actual (plantilla abajo, con el paso que sigue).
7. **Nueva sesión de Claude** (`/clear`) con ese mini prompt.

Plantilla del mini prompt (cambia el paso y los datos):

```
Seguimos la prueba manual de <programa> en ProBosque. Lee primero CLAUDE.md y
docs/diagramas/checkpoints-pruebas.md (orden de trabajo, avance, hallazgos y pendientes).
Docker ya corre; si bajaste cambios usa `docker compose up --build -d -V`. Contraseña de todos: admin123.

<Lo que quedó del paso anterior.> Toca el paso <n>, <HU y qué se hace>, con <usuario> en <ruta>.
Antes de dar los pasos, compara la pantalla con el mockup <HUxx> (mockupsIMG/Mockups_HTML/HUxx*.dc.html).

Cómo trabajamos (sigue el «Orden de trabajo por paso» del checkpoint):
- Yo pruebo en el navegador; tú me das los pasos, revisas la base
  (docker compose exec -T db psql -U probosque -d probosque) y actualizas el checkpoint al terminar el paso.
- Después de cada corrección de código, reconstruye tú con `docker compose up --build -d`.
- No corras pytest ni npm run tipos: yo reviso a mano.
- Pantallas: sigue los mockups aprobados; no inventes diseño.
- Jerarquía: profesor > mockups del equipo > nosotros. Lo del profesor y lo que pida el equipo
  va en docs/decisiones.md como decisión tomada.
- Commit y push solo cuando te lo pida (sin Co-Authored-By). Al cerrar el paso, escribe el mini prompt
  para la siguiente sesión.
```

## Capturando Carbono (CC): en curso

Convocatoria id 1 publicada: $1,000,000, 3 cupos, $8,000/ha, vigente hasta 2027-03-06.

| # | HU | Usuario | Resultado esperado | Estado |
|---|----|---------|--------------------|--------|
| 1 | HU-02 | sin sesión | `/programas/capturando_carbono` | ✅ hecho |
| 2 | HU-04 a 06 | `solicitante` | solicitud `enviada` | ✅ hecho (solicitud id 1, `PRE-CC2026-01`, 5 ha, municipio **Almoloya de Juárez**, Región I Toluca) |
| — | correcciones HU-04/05 | — | CP SEPOMEX, CURP/INE, listas | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| — | correcciones de documentos HU-05/06 | — | solo los documentos que aplican, pregunta de representante legal, texto del documento 10 | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| — | corrección del profesor: solicitud llena | `solicitante` | en «Mis solicitudes» y en «Ver», descargar FO-PB-501-A y FO-PB-502 en Word con sus datos | 🔧 aplicada el 2026-12-09, **falta revisarla a mano** |
| — | correcciones de HU-07 | `delegacion.toluca`, `solicitante` | acuse de recepción desactivado (profesor), botones ✓/✗, formatos llenos, flechas del visor, aviso abajo y «Regresar a solicitudes» en `/recepcion/{id}` | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 3 | HU-07 | `delegacion.toluca` | `/recepcion`, todo ✓, «Generar folio» → `CC2026-01`, `recibida` (sin acuse de recepción) | ✅ hecho (2026-12-09): id 1 → folio `CC2026-01`, `recibida`, monto $40,000 (5 ha × $8,000), expediente id 4 con 4 documentos presentados y el acuse de envío; sin acuse de recepción |
| — | correcciones del equipo a HU-09 | `tecnico.campo` | contraseña `admin123` para todos, pantalla de diagnóstico según el mockup HU09b (sin fecha, catálogos, «No se realizó la visita» desplegable), JPG sin validación de firma, botón «Levantar el polígono» al cerrar, pantalla del polígono según el mockup HU10 y (profesor) vértices marcados en un mapa interactivo, municipio y zona cercana (localidad o código postal del predio) sombreados, borrar vértices (validación de zona apagada con `VALIDAR_ZONA_PREDIO=false`), estado «Realizada · falta polígono» en la cola | ✅ hecho (revisadas a mano por el equipo el 2026-12-09, con las 3 visitas y polígonos de CC) |
| — | corrección del profesor a HU-09 | `coordinador.tecnico` | sin programación manual: cola FIFO por folio, técnico asignado automáticamente, filtros por estado y técnico | ✅ hecho (revisada a mano por el equipo el 2026-12-09) |
| — | supuesto del equipo en HU-09 | `coordinador.tecnico` | botón «Reasignar» por visita en cola: pasa al otro técnico disponible; si no hay, sigue en cola | ✅ hecho (revisado a mano por el equipo el 2026-12-09) |
| 4 | HU-09 y 10 | `coordinador.tecnico`, técnico asignado (`tecnico.campo` o `tecnico.campo2`) | `/visitas` muestra la cola; diagnóstico, evidencia, cierre (`diagnosticado`) y polígono de 5 ha (`poligono_registrado`) | ✅ hecho (2026-12-09): las 3 visitas `realizada` y los 3 expedientes `poligono_registrado`. `CC2026-01` (`tecnico.campo`, 3 evidencias, 5.0738 ha, 1.48 %), `CC2026-02` (`tecnico.campo2`, 3 evidencias, 5.0622 ha, 1.24 %) y `CC2026-03` (`tecnico.campo`, 1 evidencia, 5.0368 ha, 0.74 %); polígonos elegibles. Las 3 ya están en la bandeja de `/dictamenes` con el expediente completo |
| — | correcciones del equipo a HU-11 | `tecnico.dictaminador` | pantalla ordenada como el mockup HU11; superficie y evidencia como Sí/No (no casillas); panel «Revisión del expediente» con comentarios de las revisiones a la izquierda y, a la derecha, mapa del polígono, tabla solicitud contra campo y visita con fotos; regla del otro pago ambiental junto al dictamen; pantalla más ancha (1600 px) | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 5 | HU-11 | `tecnico.dictaminador` | Procede → `dictaminada` | ✅ hecho (2026-12-09): `CC2026-01` procede, viabilidad completa (zona prioritaria, sin sobreposición, primera vez) → `dictaminada`. `CC2026-02` procede, zona prioritaria y sin sobreposición → `dictaminada`. `CC2026-03` se usó para probar la regla del otro pago ambiental: `no_procede` con la restricción registrada → solicitud `no_procedente` (sirve para el listado de no procedentes de HU-16). Los 3 expedientes en `dictaminado` con su PDF |
| — | correcciones del equipo a HU-12 | `unidad.juridica` | pantalla en dos tarjetas como el mockup HU12; las 4 acreditaciones del mockup además de los impedimentos (migración `0013`; «Procede» exige todas las que aplican); documentos legales del expediente con visor (35 % de alto, renglón clickeable); tabla «Dictámenes emitidos» en `/juridico` | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 6 | HU-12 | `unidad.juridica` | Procedente → `factible` | ✅ hecho (2026-12-09): `CC2026-01` procedente **con sanción PROFEPA** marcada → `factible`, puntaje 60. `CC2026-02` se usó para probar el camino `no_procedente` → solicitud `no_procedente`. Para tener solicitudes en la priorización, Claude creó 3 más con el escenario de demostración (por la API): `CC2026-04`, `CC2026-05` y `CC2026-06`, todas `factible` |
| — | pantallas de HU-13 a HU-16 como sus mockups | `direccion.restauracion`, `direccion.general` | antes de probar: `/priorizacion` (HU13), `/priorizacion/{id}` (HU14), `/comite/{id}` (HU15), `/comite/{id}/acuerdos` (HU15b), `/resultados/{id}` (HU16) y `/resultados` (HU16b) acomodadas como los mockups, sin cambiar la lógica (`docs/decisiones.md`, «Pantallas de priorización, comité y resultados…») | 🔧 aplicada el 2026-12-09, **se revisa a mano en los pasos 7 a 9** |
| — | HU-10.5 (corrección del profesor) | `delegacion.toluca`, `tecnico.campo`, `tecnico.campo2`, `tecnico.dictaminador` | la Delegación valida el polígono (zona y trazo) o lo devuelve con observaciones; solo validado pasa al dictamen técnico. Interruptor `VALIDACION_POLIGONO_ACTIVA=true`. Ver `docs/decisiones.md` («HU-10.5…») | 🔧 aplicada el 2026-12-09, **falta revisarla a mano** con las solicitudes de prueba id 8 `CC2026-07` e id 9 `CC2026-08` |
| 7 | HU-13 y 14 | `direccion.restauracion` | `/priorizacion`: calcular, propuesta, enviar | ✅ hecho (2026-12-10): puntajes recalculados `CC2026-04` 75, `CC2026-05` 65, `CC2026-01` 60 y `CC2026-06` 40; propuesta id 1 **`enviada_comite`** con 04, 05 y 01 `asignada` ($112,000, 3 de 3 cupos, quedan $888,000) y 06 `lista_espera` #1 por `cupo_agotado`; los 4 puntajes congelados. Las solicitudes siguen `factible` hasta el acta del comité. Pantallas HU13 y HU14 revisadas a mano |
| — | correcciones del equipo a HU-15 | `direccion.general` | en `/comite/{id}`, columna «Consultar» con «Ver solicitud» (pantalla de HU-07 en solo lectura) y «Ver expediente»; pantalla de 1600 px; PDF del acta con el formato de los listados oficiales de PROBOSQUE (hoja horizontal y tablas enmarcadas). Ver `docs/decisiones.md` («Corrección del equipo a HU-15…» y «Corrección del equipo al PDF del acta…») | ✅ hecho (revisadas a mano por el equipo el 2026-12-10) |
| 8 | HU-15 | `direccion.general` | `/comite`: acuerdos, votos, acta → `aprobada` | ✅ hecho (2026-12-10): acta `ACUERDO-CC-2026-001` **emitida**, sesión del 10/12/2026 con 3 de 5 presentes (quórum 3), 2 a favor y 1 en contra. `CC2026-04` ($40,000), `CC2026-05` ($32,000) y `CC2026-01` ($40,000) `aprobada`, $112,000 en total; `CC2026-06` `lista_espera` #1. Propuesta id 1 `cerrada`; el acta (archivo id 88) está en los 4 expedientes |
| — | correcciones del equipo y del profesor a HU-16 y HU-28 | `direccion.restauracion`, `solicitante`, sin sesión | PDF de resultados con el formato del listado oficial (solo solicitudes, nombre completo con `RESULTADOS_NOMBRE_COMPLETO`), vista previa del PDF antes de publicar, visor del PDF en `/resultados` con la tabla desplegable (la Dirección ve las dos), botón azul «Ver resultados publicados» en el portal y en la convocatoria, `/mi-resultado` como el mockup HU28 e interruptor `MI_RESULTADO_DETALLE_VISIBLE` (encendido). Ver `docs/decisiones.md` («Corrección del equipo al PDF de los listados de resultados…» y «Pantalla de HU-28…») | ✅ hecho (revisadas a mano por el equipo el 2026-12-10) |
| 9 | HU-16 | `direccion.restauracion` | `/resultados`: publicar | ✅ hecho (2026-12-10): resultados de la convocatoria 1 publicados con los 3 listados, fecha de emisión 10/12/2026, acta id 2 (`ACUERDO-CC-2026-001`), PDF archivo id 89. `resultados_items`: aprobadas `CC2026-01`, `04` y `05`; lista de espera `CC2026-06` #1; no procedentes `CC2026-02` y `03`, todas con el nombre censurado. Bitácora `resultados_publicados`. Consulta pública sin sesión revisada |
| 10 | HU-17 | `direccion.restauracion`, `unidad.juridica` | elabora y libera el contrato | ▶ siguiente: contratos de `CC2026-04`, `CC2026-05` y `CC2026-01` |
| — | correcciones del equipo a HU-18, HU-20 y HU-21 (revisión de la fase de cumplimiento) | `solicitante`, `delegacion.toluca` | HU-18: se quitó el campo «Fecha de firma» (vacío y de solo lectura) del registro del convenio firmado. HU-20: «Subir informe de actividades» se movió de «Mi contrato» al final de `/mi-resultado`. HU-21: en `/verificaciones/{id}` la Delegación ve el informe del beneficiario (PDF y evidencias). Ver `docs/decisiones.md` («Correcciones del equipo a HU-18, HU-20 y HU-21…») | 🔧 aplicada el 2026-12-10, **falta revisarla a mano** en los pasos 11, 13 y 14 |
| 11 | HU-18 (y 19) | `solicitante`, `delegacion.toluca` | firmado y validado → `contratada` (CLABE opcional) | pendiente |
| 12 | HU-22 | `finanzas` | `/apoyos`: con 5 ha o menos, un pago del 100 % | pendiente |
| 13 | HU-20 | `solicitante` | informe final con evidencia (solo CC) | pendiente |
| 14 | HU-21 | `delegacion.toluca` | `/verificaciones`, 70 % o más → `verificada` | pendiente |
| 15 | HU-23 y 24 | `direccion.restauracion`, `finanzas` | solicita y paga → `pagada` | pendiente |
| 16 | HU-26 y 28 | `direccion.restauracion`, `solicitante` | `/cierre` → `concluida`; `/mi-resultado` | pendiente |

**Solicitudes de prueba de HU-10.5 (2026-12-09):** Claude las creó con `Escenario` de `app/semillas/flujo_demo.py`, hasta el polígono levantado y **sin validar**. Son id 8 `PRE-CC2026-08` → `CC2026-07` (`solicitante6`, Toluca, 3 ha, `tecnico.campo`) e id 9 `PRE-CC2026-09` → `CC2026-08` (`solicitante2`, Toluca, 2 ha, `tecnico.campo2`). Las dos están `recibida`, con el expediente en `poligono_registrado` y la validación `pendiente`. No entran a la priorización del paso 7 porque no son `factible`. Los polígonos de las ids 1, 3, 4, 5, 6 y 7 se marcaron `validado` en la migración `0014`.

**Solicitudes en la base (CC), al cerrar el paso 9:** las mismas del paso 8, sin cambio de estado (publicar no cambia estados): id 5 `CC2026-04`, id 6 `CC2026-05` e id 1 `CC2026-01` en `aprobada`; id 7 `CC2026-06` en `lista_espera` #1; id 3 `CC2026-03` e id 4 `CC2026-02` en `no_procedente`; id 8 `CC2026-07` e id 9 `CC2026-08` en `recibida`. Resultados publicados (id 1) para la convocatoria 1.

**Al cerrar el paso 8:** id 5 `CC2026-04`, id 6 `CC2026-05` e id 1 `CC2026-01` en `aprobada`; id 7 `CC2026-06` en `lista_espera` #1; id 3 `CC2026-03` e id 4 `CC2026-02` en `no_procedente`; id 8 `CC2026-07` e id 9 `CC2026-08` en `recibida` (prueba de HU-10.5). Propuesta id 1 `cerrada` y acta `ACUERDO-CC-2026-001` emitida.

**Al cerrar el paso 7:** las mismas 4 `factible`, con la propuesta id 1 `enviada_comite` (04, 05 y 01 dentro del corte; 06 en lista de espera #1) y los puntajes congelados. Además, id 8 `CC2026-07` e id 9 `CC2026-08` en `recibida` (prueba de HU-10.5), fuera de la priorización.

**Al cerrar el paso 6:** 4 `factible` para la priorización: id 1 `CC2026-01` (`solicitante`, 5 ha, sanción PROFEPA → 60 puntos), id 5 `CC2026-04` (`solicitante3`, Toluca, 5 ha, viabilidad completa → 75), id 6 `CC2026-05` (`solicitante4`, Toluca, 4 ha, zona prioritaria y sin sobreposición → 65) e id 7 `CC2026-06` (`solicitante5`, Toluca, 3 ha, solo sin sobreposición → 40). Las ids 5 a 7 las creó Claude con `Escenario` de `app/semillas/flujo_demo.py` (enviada, recibida, visita, polígono, dictamen técnico y jurídico procedentes, con documentos PDF ficticios). No procedentes: id 3 `CC2026-03` (técnico, otro pago ambiental) e id 4 `CC2026-02` (jurídico). Monto de las 4: 17 ha × $8,000 = $136,000, dentro del presupuesto; con 3 cupos, la de menor puntaje (`CC2026-06`) queda en lista de espera.

**Antes del paso 6:** todas en la Región I Toluca. id 1 `PRE-CC2026-01` → `CC2026-01` (`solicitante`, recorrido principal) e id 4 `PRE-CC2026-04` → `CC2026-02` (`solicitante2`, Cuautitlán) están en `dictaminada`, listas para el dictamen jurídico. id 3 `PRE-CC2026-03` → `CC2026-03` (`solicitante`) quedó `no_procedente` por el otro pago ambiental (HU-11-CA-2). El folio sigue el orden de recepción, no el del prefolio. Puntaje esperado en HU-13 si el jurídico las deja sin sanción PROFEPA: `CC2026-02` 80 (15 superficie + 25 zona + 15 sobreposición + 15 PROFEPA + 10 grupo vulnerable) y `CC2026-01` 75 (15 + 25 + 15 + 5 primera vez + 15 PROFEPA); la 02 queda arriba.

Después: segunda vuelta con más de 5 ha (70 % al firmar y 30 % al verificar) y los caminos alternos (HU-08, 25 y 35).

**Hallazgos de CC:**
- Paso 2: el equipo pidió las correcciones de HU-04/05 descritas en `docs/decisiones.md` («Correcciones del equipo a HU-04 y HU-05…»). Ya se revisaron y quedaron bien.
- Al revisarlas, el equipo pidió correcciones a los documentos de los pasos 3 y 4: `docs/decisiones.md` («Correcciones del equipo a los documentos de la solicitud…»). Ya se revisaron y quedaron bien.
- Paso 3 de la solicitud: no avanzaba con «No, lo hago yo» porque pedía el FO-PB-502 sin mostrarlo. Corregido el 2026-12-09 y probado con la solicitud id 4, que ya se envió.
- **Hallazgo abierto:** si después de contestar el paso 3 se usa «Llenar con datos de prueba» en el paso 1 y se guarda, la respuesta del representante legal se borra, y el envío no la exige. Le pasó a la id 4: tiene cargado el documento 8, pero ya no se le aplica. Pendiente decidir si el envío debe exigir la respuesta.
- Solicitudes extra que dejó la revisión de correcciones (Almoloya de Juárez, 5 ha, propietario): id 3 `PRE-CC2026-03` de `solicitante` en `enviada` (la id 2 ya no existe). Id 4 `PRE-CC2026-04` de `solicitante2`, Cuautitlán, en `enviada`. El flujo principal sigue con la id 1; las otras sirven para juntar las 4 solicitudes de la priorización (HU-13 y 14).
- **Pendiente, no corregir aún:** en la consulta de convocatorias (HU-02), los archivos de ejemplo `Convocatoriaejemplo.pdf`, `reglas-de-operacion.docx` y `formato-anexo.xlsx` están dañados o no abren. Los crea la semilla de demostración (`backend/app/semillas/demo.py` con `pdf_demo.py`). Los formatos FO-PB-501-A y FO-PB-502 sí abren.
- Paso 3: correcciones del profesor a la recepción (HU-07): acuse de recepción desactivado con `ACUSE_RECEPCION_ACTIVO=false` (reversible), botón «✓ Cumple» que seguía en verde al pulsar «✗ No cumple», formatos llenos para la Delegación, flechas en el visor, aviso abajo y «Regresar a solicitudes». Ver `docs/decisiones.md` («Correcciones del profesor a la recepción, HU-07»). El filtro por estado de `/recepcion` ya existía: no se cambió.
- Paso 4: el profesor pidió que las visitas no se programen a mano: una cola FIFO por folio con el técnico asignado automáticamente, y en la tabla todas las solicitudes con folio y su técnico (`docs/decisiones.md`, «Corrección del profesor a las visitas técnicas, HU-09…»). Se agregó `tecnico.campo2`. Las 3 recibidas entran a la cola la primera vez que se abre `/visitas`. Lo esperado: `CC2026-01` → `tecnico.campo`, `CC2026-02` → `tecnico.campo2` y `CC2026-03` → `tecnico.campo`.
- Paso 4: el equipo pidió ordenar la pantalla del diagnóstico con el mockup HU09b, quitar la validación de firma de los JPG (fotos con extensión `.jpg` que no eran JPEG) y un botón «Levantar el polígono» al cerrar la visita. Ver `docs/decisiones.md` («Pantalla del diagnóstico…» y «Archivos JPG sin validación de firma»). La contraseña de todos los usuarios de prueba ahora es `admin123`. Después, el profesor pidió marcar los vértices del polígono en un mapa: Leaflet con imagen satelital, centrado en la localidad y el municipio de la solicitud (`docs/decisiones.md`, «Corrección del profesor al polígono, HU-10…»).
- Paso 4: al adjuntar una evidencia se borraba lo capturado en el diagnóstico que no se había guardado con «Guardar borrador». Corregido el 2026-12-09: adjuntar ya no toca el formulario, y «Cerrar visita» guarda el diagnóstico antes de cerrar. Después: máximo 3 evidencias por visita y botón «Borrar» en cada una. Revisado a mano con `CC2026-02` (2 evidencias borradas en la bitácora).
- Paso 4: al cerrar la visita de `CC2026-02` (que ya tenía polígono), el expediente regresó de `poligono_registrado` a `diagnosticado`. Corregido el 2026-12-09: el cierre ya no hace retroceder el expediente si el polígono existe. El dato de `CC2026-02` se corrigió con un `UPDATE` en la base de desarrollo. No afectaba al dictamen, que solo revisa la visita cerrada y el polígono.
- Paso 4: al guardar el polígono, el técnico ve la confirmación «Polígono levantado · En espera del dictamen técnico», con «Regresar al inicio» (`docs/decisiones.md`).
- Paso 4: el backend deja capturar el polígono aunque la visita no se haya cerrado (le pasó a `CC2026-02`). **Decisión del equipo: se deja así** mientras no se pida lo contrario (`docs/decisiones.md`). El dictamen (HU-11) exige la visita cerrada, así que hay que cerrar la visita 2 antes del paso 5.
- Paso 5: el equipo pidió que el dictaminador compare en la misma pantalla lo declarado con lo levantado (mapa del polígono, tabla, fotos de la visita y comentarios de la recepción y del diagnóstico), sin amontonarlo, y la regla del otro pago ambiental junto al dictamen. Ver `docs/decisiones.md` («Pantalla del dictamen técnico ordenada como el mockup HU11»). El detalle del dictamen ahora trae `contexto.declarado`, `contexto.recepcion` y la visita con técnico, cierre y evidencias.
- Paso 6: el equipo pidió la pantalla del dictamen jurídico como el mockup HU12, las 4 acreditaciones del mockup (los impedimentos se quedan), los documentos legales del expediente con un visor y una tabla de dictámenes emitidos en `/juridico`. Ver `docs/decisiones.md` («Pantalla del dictamen jurídico ordenada como el mockup HU12» y su subsección). Duda abierta para el área: «Sin controversia registrada sobre el predio» se parece al impedimento «El predio tiene litigio o conflicto»; se dejaron los dos.
- HU-10.5 (profesor): los 6 diagramas `ciclo-de-vida-*.html` ya tienen la caja «HU-10.5 · Validación del polígono» entre HU-10 y HU-11, la flecha «devuelto» de regreso a HU-10, la nota del interruptor y su renglón en la tabla de trazabilidad (2026-12-09).
- Paso 7: el equipo propuso ajustar a mano la propuesta (reordenar, meter una fuera de cupo si sobra presupuesto y separar la lista de insuficiencia presupuestal). **No se implementó:** queda como decisión pendiente para el profesor en `docs/decisiones.md` («Pendiente para el profesor: ajuste manual…»). Meter una fuera de cupo choca con HU-15-CA-4.
- Paso 8: el equipo pidió que el comité pueda revisar cada solicitud y su expediente antes de aprobar, no solo ver la lista: columna «Consultar» en `/comite/{id}`. Las consultas de la recepción aceptan ahora `solicitudes.recibir` **o** `comite.aprobar` (nueva dependencia `requiere_alguno`); las acciones siguen siendo solo de la Delegación.
- Paso 8: el PDF del acta salía en texto plano. Se rehízo con el formato de los listados oficiales de PROBOSQUE (referencia: «Solicitudes aprobadas Procarbono 2017») con el nuevo generador `app/servicios/archivos/pdf_documento.py`. El acta ya emitida se regeneró con los mismos datos (archivo id 88).
- Paso 8, duda del equipo: el comité vota **una vez por sesión, sobre el acta completa** (quórum: más de la mitad presentes; más votos a favor que en contra, no unanimidad), no solicitud por solicitud. Si el profesor pide votar cada solicitud, es un cambio con migración y fuera del mockup HU15.
- Paso 9: el PDF de los listados de HU-16 pasó al formato del listado oficial («Solicitudes aprobadas Procarbono 2017»): solo tablas de solicitudes, con Región, Folio, Régimen, Predio, Municipio, Nombre y Superficie, sin votos ni montos. Lleva el nombre completo (equipo) con el interruptor `RESULTADOS_NOMBRE_COMPLETO=true`. Esto se aparta de HU-16-CA-4 solo en el PDF; la tabla y el JSON públicos siguen censurados. La Dirección ve el PDF armado antes de publicar.
- Paso 9: el equipo pidió que el público vea el PDF (para buscarse) y no una tabla: visor en `/resultados` con la tabla tras «Ver tabla de resultados», y el botón azul «Ver resultados publicados» en el portal y en la convocatoria para que el solicitante se entere.
- Paso 9: `/mi-resultado` (HU-28) se acomodó como el mockup HU28. El profesor pidió poder ocultar el detalle del proceso: interruptor `MI_RESULTADO_DETALLE_VISIBLE`, que el equipo deja encendido. Los interruptores están ahora en el README y en `docs/estado-del-repo.md`.
- **Pendiente:** regenerar `docs/matriz-de-roles.xlsx`. `python scripts/generar_matriz_roles.py` necesita `fastapi` y `openpyxl` fuera de Docker; cambió la descripción del coordinador técnico.
- El catálogo de municipios de la solicitud solo trae 79 de los 125 (faltaba Cuautitlán). Para probar, Cuautitlán se agregó a la Región I Toluca de forma provisional: `docs/decisiones.md`.

## Plantaciones Sustentables (PS): sin empezar

## Restauración Hidrológico Forestal (RHF): sin empezar
