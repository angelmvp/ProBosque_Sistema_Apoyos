# Checkpoints de la prueba manual por flujo

Dónde va la prueba manual del ciclo de vida de cada programa, para que cualquier sesión (persona o Claude) la retome sin repetir pasos. **Actualiza este archivo al terminar cada paso.**

- **Después de bajar cambios del frontend usa `docker compose up --build -d -V`** (se agregó `leaflet`; sin `-V` el contenedor conserva las dependencias viejas).
- Orden y usuarios: `ciclo-de-vida-cc_conUsuarios.html`, `ciclo-de-vida-ps_conUsuarios.html` y `ciclo-de-vida-rhf_conUsuarios.html` (esta carpeta). Opcionales, en el segundo entorno: `ciclo-de-vida-sah_conUsuarios.html` y `ciclo-de-vida-mfs_conUsuarios.html`, con los pasos numerados.
- Pasos detallados: `docs/pruebas-manuales.md`, sección 4 (HU-04 a HU-26) y sección 5 (recorridos A y F).
- Manda el backlog `Backlog_PROBOSQUE_v5.xlsx` (Google Drive). Lo ya resuelto: `docs/decisiones.md`.
- Contraseña de todos los usuarios de prueba: `admin123`. La base se recorre desde cero (no se carga `flujo_demo`).
- Revisa el estado en la base después de cada paso: `docker compose exec -T db psql -U probosque -d probosque`.
- Al aplicar correcciones, no se corren pruebas automáticas: el equipo las revisa a mano.
- **Después de cada corrección, vuelve a montar los contenedores con `docker compose up --build -d`** (Claude lo hace al terminar el cambio) antes de probar en el navegador; si no, el frontend sigue con la versión anterior.

## Orden de trabajo por paso (una sesión de Claude por paso)

**Desde el paso 11 de CC (2026-12-10):** la persona prueba en el navegador **solo la solicitud original** (`solicitante`, `CC2026-01`) y a los usuarios del área. Lo que les toca a las solicitudes que acompañan (`solicitante3`, `solicitante4`…) lo hace Claude por la API (`POST /api/auth/ingresar` y la ruta del paso) y lo revisa en la base. Solo se prueban los caminos alternos si se piden.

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

## Scripts del proyecto

Misma lista del README (si cambia una, cambia la otra).

Todo se corre con Docker, sin instalar Python. «Solo» = no hay que hacer nada; «A mano» = se lanza cuando se necesita.

| Script | Para qué | Cómo se corre | ¿Solo o a mano? |
|---|---|---|---|
| `entrada.sh` | Arranque del backend: espera la base, migra, carga semillas y levanta la API | `docker compose up` | Solo |
| `semillas` | Catálogos, roles, usuarios de prueba y comité | `docker compose up` | Solo, en cada arranque |
| `server/http_server.py` | Servidor de masa forestal (servicio `masa-forestal`) | `docker compose up` | Solo |
| `acompanantes` | Menú de demostración: siguiente paso de `solicitante2` a `4` | `docker compose exec backend python -m app.semillas.acompanantes ps` (o `cc`, `rhf`) | A mano |
| `flujo_demo` | Deja solicitudes ya armadas en cada etapa. Pide datos demo y una base sin solicitudes | `docker compose exec backend python -m app.semillas.flujo_demo` | A mano |
| `generar_matriz_roles.py` | Regenera `docs/matriz-de-roles.xlsx` (PowerShell, desde la raíz) | `docker compose run --rm --no-deps -v "${PWD}:/repo" backend sh -c "pip install -q openpyxl && python /repo/scripts/generar_matriz_roles.py"` | A mano, al cambiar roles |
| `preparar_especies.py` | Masa forestal: regenera la composición forestal por municipio | `docker compose exec masa-forestal python scripts/preparar_especies.py` | A mano; el servidor usa el resultado ya generado |
| `importar_incendios_conafor.py` | Masa forestal: regenera los incendios de CONAFOR (requiere internet) | `docker compose exec masa-forestal python scripts/importar_incendios_conafor.py` | A mano; el servidor también reutiliza su código |
| `cdse_piloto.py` | Masa forestal: cliente de Copernicus (CDSE) y pruebas de conexión | `docker compose exec masa-forestal python scripts/cdse_piloto.py inventario-publico` (o `comprobar-acceso`, `comprobar-calidad`, con credenciales) | El servidor usa su código; los comandos, a mano |
| `calidad_temporal.py` | Masa forestal: auditoría temporal de calidad de imagen (requiere credenciales CDSE) | `docker compose exec masa-forestal python scripts/calidad_temporal.py` | El servidor usa su código; la auditoría, a mano |

`masa-forestal/iniciar-web.ps1` solo sirve para correr masa forestal **sin** Docker; con Docker no se usa (mismo puerto).

## Prueba manual de PS (desde el 2026-12-13): en curso

Orden del diagrama `ciclo-de-vida-ps_conUsuarios.html`. Misma metodología por paso: la persona prueba en el navegador **la solicitud original** (`solicitante`, 5 ha); Claude hace por la API las acompañantes (`solicitante2` a `4`) y revisa la base.

El equipo pidió borrar las convocatorias y solicitudes de las pruebas anteriores. **Los ids, folios y convocatorias que cuentan las secciones de abajo ya no están en la base**; quedan como historial. Se conservaron usuarios, catálogos, refrendos, incumplidos y comité. Respaldo: `backend/almacenamiento/respaldo-antes-borrar-pruebas-2026-12-13.dump`.

- Para reconstruir: `CARGAR_DATOS_DEMO=false docker compose up --build -d`. Sin la variable, la semilla vuelve a crear las convocatorias de ejemplo.
- Convocatoria de PS **id 5**: 13 al **20 de diciembre de 2026**, $160,000, $10,000/ha, tope 150 ha. Tres solicitudes de 5 ha caben; la cuarta va a lista de espera.
- Datos y archivos de prueba: `Downloads/Documentos Para el sistema PROBOSQUE` (`datos-de-prueba.txt`).
- **Acompañantes para la demostración (2026-12-14):** `docker compose exec backend python -m app.semillas.acompanantes ps` (o `cc`, `rhf`) abre un menú con el siguiente paso de `solicitante2` a `4`; nada avanza solo (ver README). PS: ids 91 a 93, `PS2026-02` a `04`, con visita, polígono validado y dictamen técnico «Procede» (2026-12-14). El menú ya se probó en vivo hasta HU-11.

| # | HU | Usuario | Resultado esperado | Estado |
|---|----|---------|--------------------|--------|
| 1 | HU-03 | `direccion.general` | convocatoria publicada con sus PDF | ✅ hecho (2026-12-13) |
| — | correcciones a HU-03 | `direccion.general` | botones de la lista en una fila; archivos que se suman, «Guardar borrador» sin salir y visor PDF a la derecha | 🔧 aplicadas el 2026-12-13; la convocatoria se publicó con ellas. El equipo falta confirmarlas |
| — | corrección a HU-04 | `solicitante` | en «Iniciar solicitud de apoyo», «Municipio» se encimaba con la lista de «Programa»; rótulos arriba de cada lista | 🔧 aplicada el 2026-12-13, verificada con captura |
| 2 | HU-02 | sin sesión | `/programas/plantaciones_sustentables` con la convocatoria y los formatos | ❓ sin confirmar por el equipo |
| 3 | HU-04 a 06 | `solicitante` | solicitud `enviada` con acuse | ✅ hecho (2026-12-14): **`PRE-PS2026-03`, id 90**, `enviada`, 5 ha, Almoloya de Juárez |
| — | correcciones al paso 3 | `solicitante` | autollenado con los datos de la cuenta; INE por defecto; registro de plantación también en PS con mantenimiento navideño; acuse en dos columnas; 501-A y 502 en PDF de 2 hojas; firmas de muestra en los documentos generados | 🔧 aplicadas el 2026-12-14. Revisados en PDF solo 501-A, 502, acuse de envío y contrato de ejemplo: **mirar cada documento al llegar a su paso** |
| — | formatos llenos en PDF (pedido del equipo) | `delegacion.toluca`, expediente | 501-A y 502 en PDF desde `/recepcion/{id}` y en «Documentos generados» del expediente | ✅ aplicado y confirmado por el equipo el 2026-12-14 |
| 4 | HU-07 y 08 | `delegacion.toluca` | folio `PS2026-01`, `recibida` (con faltantes: `con_faltantes`) | ✅ hecho (2026-12-14): id 90 → `PS2026-01`, recibida a mano. Las ids 91 a 93 → `PS2026-02` a `04`, recibidas por la API. HU-08 (faltantes) no se probó |
| 5 | HU-09 | `coordinador.tecnico`, técnico asignado | visita y diagnóstico, `diagnosticado` | ✅ hecho: visita de `PS2026-01` cerrada con evidencias. `PS2026-02` a `04` siguen en la cola de visitas |
| 6 | HU-10 y 10.5 | técnico, `delegacion.toluca` | polígono levantado y validado | ✅ hecho (2026-12-14): los 4 polígonos `validado` (`PS2026-02` a `04` con el menú de acompañantes). 🔧 2026-12-14 (profesor): la pantalla trae los datos registrados, visor de identificación y documentos del predio y «Ver expediente»; **falta confirmar la revisión a mano** (se puede ver en `/poligonos/90`). Sirve para los 3 programas |
| — | corrección del profesor a HU-11 y HU-12 | `tecnico.dictaminador`, `unidad.juridica` | «Fundamento legal» automático según el programa en pantalla y en el PDF; cuadro de fundamento escrito a mano apagado (`FUNDAMENTO_MANUAL_ACTIVO=false`, pedido del equipo). Ver `docs/decisiones.md` («Fundamento legal en los dictámenes…») | 🔧 aplicada el 2026-12-14. Técnico ✅ revisado en el paso 7; jurídico ✅ revisado en el paso 8. Los artículos, por validar con la Unidad Jurídica |
| 7 | HU-11 | `tecnico.dictaminador` | `dictaminada` | ✅ hecho (2026-12-14): `PS2026-01` «Procede» con las 3 casillas de viabilidad, PDF (archivo 336) con fundamento legal y minuta. `PS2026-02` a `04` «Procede» sin viabilidad, con el menú de acompañantes |
| 8 | HU-12 | `unidad.juridica` | `factible` | ✅ hecho (2026-12-14): los 4 dictámenes «Procede» con las 4 acreditaciones; `PS2026-01` en el navegador (PDF archivo 344 y minuta 345), `PS2026-02` a `04` con el menú de acompañantes. Las 4 `factible` con puntaje: `PS2026-01` 60 (se emitió **con sanción PROFEPA marcada**, -15) y las otras 30 |
| — | corrección recibida a HU-14 | `direccion.restauracion` | «Presupuesto disponible» capturable en la propuesta, con «Recalcular corte» (`MONTO_CORTE_EDITABLE=true`) | 🔧 aplicada el 2026-12-14, **falta revisarla a mano** en el paso 9 |
| 9 | HU-13 y 14 | `direccion.restauracion` | propuesta con corte por presupuesto y lista de espera | ✅ hecho (2026-12-14): propuesta id 4 `enviada_comite`, corte de $160,000: `PS2026-01` a `03` dentro y `04` en lista de espera. El campo capturable de HU-14 falta confirmarlo |
| — | correcciones recibidas a HU-15 | `direccion.general` | la sesión admite hoy o una fecha futura, no una pasada; cinco vocales con nombre y Gabriela como «Dirección General» (quórum 4 de 6). Un cuadro de motivo por cada solicitud rechazada o pasada a espera; las aprobadas no llevan. Montos de la propuesta y de lo aprobado a la vista. Pruebas ajustadas, sin correr | 🔧 aplicadas el 2026-12-14, **revisar en el paso 10** |
| 10 | HU-15 | `direccion.general` | acta, `aprobada` | ✅ hecho (2026-12-14): acta `ACUERDO-PS-2026-004` (archivo 352), sesión del 14, 6 presentes (4 a favor, 1 en contra, 1 abstención). `aprobada`: `PS2026-01`, `03` y `04` (ids 90, 92 y 93), $50,000 cada una. `lista_espera` #1: `PS2026-02` (id 91), decidida en la sesión con un motivo de prueba que quedó en el acta |
| 11 | HU-16 y 28 | `direccion.restauracion`, `solicitante` | resultados publicados y `/mi-resultado` | ✅ hecho (2026-12-14): resultados de la convocatoria 5 publicados (archivo 360), por `direccion.general`, no por `direccion.restauracion`; se publica una sola vez. Aprobadas `PS2026-01`, `03` y `04`; `PS2026-02` en lista de espera |
| — | corrección del equipo a HU-17 | `direccion.restauracion` | actividades compactas, «Otras actividades», fecha en el contrato y «Regenerar borrador» bajo el visor | ✅ aplicada y vista por el equipo el 2026-12-14 |
| 12 | HU-17 | `direccion.restauracion`, `unidad.juridica` | contrato liberado | ✅ hecho (2026-12-14): `PS2026-01` (contrato id 22) `liberado`, plazo de firma al 2026-12-28. Los de `PS2026-03` y `04` (ids 23 y 24) también quedaron `liberado` (2026-12-14), con el mismo plazo |
| 13 | HU-18 y 19 | `solicitante`, `delegacion.toluca` | firmado y validado, `contratada`; CLABE | ✅ hecho (2026-12-14): `PS2026-01`, `03` y `04` (ids 90, 92 y 93) con contrato `firmado` y solicitud `contratada`. `PS2026-01` con cuenta bancaria y carátula. Las de `03` y `04` no tienen CLABE: sin ella no se les paga por depósito |
| — | pedido del equipo a HU-19 | `solicitante`, `delegacion.toluca` | cambiar la cuenta bancaria deja la minuta «Cambio de cuenta bancaria» en el expediente, con la CLABE enmascarada | ✅ aplicada y probada por el equipo el 2026-12-14 (`PS2026-01`, archivo 386) |
| 14 | HU-22 | `finanzas` | 70 % al firmar y 30 % al verificar | ✅ hecho (2026-12-14, base recargada con datos nuevos: ids 36, 38 y 39): las 3 con $30,000 (70 % $21,000 y 30 % $9,000). La 36 en el navegador; `PS2026-03` y `04` por la API |
| 15 | HU-23 y 24 | `direccion.restauracion`, `finanzas` | 1.ª ministración (70 %) pagada | ✅ hecho (2026-12-14): las 3 primeras ministraciones (ids 20, 16 y 18, de las solicitudes 36, 38 y 39) están `pagada`, $21,000 cada una por `deposito`, sin retraso. Solicitudes de pago ids 10, 9 y 11, con oficio (archivos 462, 461 y 463). Pagadas en un solo lote de nómina (`NOM-20261214-152310`, por `finanzas`), con referencia automática. 🔧 la columna «Ministración» de `/pagos` mostraba `70.00 %`; el backend ahora manda `70` y `30` (`servicios/pagos/servicio.py`). Recepción confirmada con el botón nuevo «Confirmar que recibí el pago» de `/mis-pagos`, con visor del acuse en PDF y aviso «Confirma que recibiste tu pago» en las notificaciones (B1): la 36 en el navegador y la 38 por la API; **la 39 (`solicitante4`) queda sin confirmar para ver el aviso**. La 2.ª ministración (30 %) sigue `programada` en las 3. La 37 sigue en `lista_espera` |
| 16 | HU-21 | técnico y `delegacion.toluca` | 100 % plantado, `verificada` (dos etapas) | ▶ en curso (2026-12-14). Solicitudes 36, 38 y 39 `contratada` con el 70 % pagado. 🔧 pedido del equipo: la visita del técnico muestra las actividades del contrato y pide 1 a 3 fotos (ver `docs/decisiones.md`); **falta probarla**: etapa 1 de la 36 con `tecnico.campo` y etapa 2 con `delegacion.toluca`. Las visitas de la 38 y 39 ya están registradas (100 %, **sin fotos**, de antes del cambio); falta la resolución de la Delegación de ambas |
| 17 | HU-23 y 24 | `direccion.restauracion`, `finanzas` | 30 % pagado, `pagada` | |
| 18 | HU-26 | `direccion.restauracion` | cierre, `concluida` y padrón | |
| — | HU-25 y 35 | `unidad.juridica`, `direccion.general` | camino alterno: incumplimiento y sustitución | si se pide |

## Presentación al profesor de PS y RHF (2026-12-14): terminada

La base se recargó antes de presentar (ids nuevas; las ids de la tabla de PS de arriba ya no existen). Estado que dejó la presentación, revisado en la base:

| id | Prefolio | Programa | Usuario | Estado final | Notas |
|----|----------|----------|---------|--------------|-------|
| 2 | `PRE-PS2026-02` | PS | `solicitante` | `aprobada` | contrato id 1 en `borrador` |
| 3 | `PRE-PS2026-03` | PS | `solicitante2` | `aprobada` | contrato id 2 en `borrador` |
| 4 | `PRE-PS2026-04` | PS | `solicitante3` | `lista_espera` | |
| 5 | `PRE-PS2026-05` | PS | `solicitante4` | `no_aprobada` | |
| 6 | `PRE-RHF2026-01` | RHF | `solicitante2` | `baja` | contrato 4 `firmado`; baja por `cumplimiento_menor_al_minimo`, sin pagos; estudio técnico 4 `aprobado` (el 2 sigue `pendiente`) |
| 7 | `PRE-RHF2026-02` | RHF | `solicitante3` | `baja` | contrato 5 `firmado`; baja con $35,000 pagados → **aviso de reintegro en 10 días**; estudios 3 y 5 `pendiente` |
| 8 | `PRE-RHF2026-03` | RHF | `solicitante4` | `concluida` | contrato 3 `firmado`; 2 pagos, $50,000; estudio 6 `pendiente` |
| 9 | `PRE-RHF2026-04` | RHF | `solicitante` | `recibida` | estudio técnico 1 `aprobado` |

- PS se presentó hasta la aprobación del comité (HU-15/16); no llegó a contrato firmado.
- RHF se presentó completo en una solicitud (`concluida`) y por el camino alterno de baja (HU-25) con el aviso de reintegro.
- Agregado en estas últimas sesiones: estudio técnico de RHF (migración `0021`, sin mockup, ver `docs/decisiones.md`), PTRFI visible en el contrato de RHF, aviso de reintegro en 10 días al dar de baja y semillas para la demostración.
- Pendiente: código solo para reparar el flujo de RHF; las pruebas automáticas de lo nuevo no se corrieron.

## Capturando Carbono (CC): en curso

Convocatoria id 1: $1,000,000, 3 cupos, $8,000/ha, vigente hasta 2027-03-07. **Cerrada en la demostración del profesor (2026-12-10).**

| # | HU | Usuario | Resultado esperado | Estado |
|---|----|---------|--------------------|--------|
| 1 | HU-02 | sin sesión | `/programas/capturando_carbono` | ✅ hecho |
| 2 | HU-04 a 06 | `solicitante` | solicitud `enviada` | ✅ hecho (demo del profesor, 2026-12-10, Claude preparó los datos): 10 solicitudes en la convocatoria 1 (ids 26 a 35). La del recorrido es la de Sergio, `solicitante3`: id 31 `PRE-CC2026-13` (Toluca). `solicitante` (Sofía, «Juan Pérez» en la demo) tiene las ids 26 y 30; no ganó |
| — | correcciones HU-04/05 | — | CP SEPOMEX, CURP/INE, listas | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| — | correcciones de documentos HU-05/06 | — | solo los documentos que aplican, pregunta de representante legal, texto del documento 10 | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| — | corrección del profesor: solicitud llena | `solicitante` | en «Mis solicitudes» y en «Ver», descargar FO-PB-501-A y FO-PB-502 en Word con sus datos | 🔧 aplicada el 2026-12-09, **falta revisarla a mano** |
| — | correcciones de HU-07 | `delegacion.toluca`, `solicitante` | acuse de recepción desactivado (profesor), botones ✓/✗, formatos llenos, flechas del visor, aviso abajo y «Regresar a solicitudes» en `/recepcion/{id}` | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 3 | HU-07 | `delegacion.toluca` | `/recepcion`, todo ✓, «Generar folio» → `CC2026-01`, `recibida` (sin acuse de recepción) | ✅ hecho (demo): 6 solicitudes recibidas con folio `CC2026-07` a `CC2026-12` (ids 26, 30, 31, 32, 33 y 34). Sergio: id 31 → `CC2026-09`, monto $40,000. Las ids 27, 28, 29 y 35 quedaron `enviada`, sin recibir |
| — | correcciones del equipo a HU-09 | `tecnico.campo` | contraseña `admin123` para todos, pantalla de diagnóstico según el mockup HU09b (sin fecha, catálogos, «No se realizó la visita» desplegable), JPG sin validación de firma, botón «Levantar el polígono» al cerrar, pantalla del polígono según el mockup HU10 y (profesor) vértices marcados en un mapa interactivo, municipio y zona cercana (localidad o código postal del predio) sombreados, borrar vértices (validación de zona apagada con `VALIDAR_ZONA_PREDIO=false`), estado «Realizada · falta polígono» en la cola | ✅ hecho (revisadas a mano por el equipo el 2026-12-09, con las 3 visitas y polígonos de CC) |
| — | corrección del profesor a HU-09 | `coordinador.tecnico` | sin programación manual: cola FIFO por folio, técnico asignado automáticamente, filtros por estado y técnico | ✅ hecho (revisada a mano por el equipo el 2026-12-09) |
| — | supuesto del equipo en HU-09 | `coordinador.tecnico` | botón «Reasignar» por visita en cola: pasa al otro técnico disponible; si no hay, sigue en cola | ✅ hecho (revisado a mano por el equipo el 2026-12-09) |
| 4 | HU-09 y 10 | `coordinador.tecnico`, técnico asignado (`tecnico.campo` o `tecnico.campo2`) | `/visitas` muestra la cola; diagnóstico, evidencia, cierre (`diagnosticado`) y polígono de 5 ha (`poligono_registrado`) | ✅ hecho (demo): 5 visitas `realizada` (ids 30, 31, 32, 33 y 34) y sus 5 polígonos registrados y validados por la Delegación. La visita de la id 26 quedó `programada`. En la demo falló la importación de Leaflet al capturar el polígono |
| — | correcciones del equipo a HU-11 | `tecnico.dictaminador` | pantalla ordenada como el mockup HU11; superficie y evidencia como Sí/No (no casillas); panel «Revisión del expediente» con comentarios de las revisiones a la izquierda y, a la derecha, mapa del polígono, tabla solicitud contra campo y visita con fotos; regla del otro pago ambiental junto al dictamen; pantalla más ancha (1600 px) | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 5 | HU-11 | `tecnico.dictaminador` | Procede → `dictaminada` | ✅ hecho (demo): 5 dictámenes técnicos emitidos, todos procedentes |
| — | correcciones del equipo a HU-12 | `unidad.juridica` | pantalla en dos tarjetas como el mockup HU12; las 4 acreditaciones del mockup además de los impedimentos (migración `0013`; «Procede» exige todas las que aplican); documentos legales del expediente con visor (35 % de alto, renglón clickeable); tabla «Dictámenes emitidos» en `/juridico` | ✅ hecho (revisadas a mano por el equipo el 2026-12-09) |
| 6 | HU-12 | `unidad.juridica` | Procedente → `factible` | ✅ hecho (demo): 5 dictámenes jurídicos emitidos, todos procedentes → 5 `factible` |
| — | pantallas de HU-13 a HU-16 como sus mockups | `direccion.restauracion`, `direccion.general` | antes de probar: `/priorizacion` (HU13), `/priorizacion/{id}` (HU14), `/comite/{id}` (HU15), `/comite/{id}/acuerdos` (HU15b), `/resultados/{id}` (HU16) y `/resultados` (HU16b) acomodadas como los mockups, sin cambiar la lógica (`docs/decisiones.md`, «Pantallas de priorización, comité y resultados…») | 🔧 aplicada el 2026-12-09, **se revisa a mano en los pasos 7 a 9** |
| — | HU-10.5 (corrección del profesor) | `delegacion.toluca`, `tecnico.campo`, `tecnico.campo2`, `tecnico.dictaminador` | la Delegación valida el polígono (zona y trazo) o lo devuelve con observaciones; solo validado pasa al dictamen técnico. Interruptor `VALIDACION_POLIGONO_ACTIVA=true`. Ver `docs/decisiones.md` («HU-10.5…») | 🔧 aplicada el 2026-12-09, **falta revisarla a mano** con las solicitudes de prueba id 8 `CC2026-07` e id 9 `CC2026-08` |
| 7 | HU-13 y 14 | `direccion.restauracion` | `/priorizacion`: calcular, propuesta, enviar | ✅ hecho (demo, 19:10): propuesta id 4 `enviada_comite` y luego `cerrada`: id 34 (80 puntos, $920,000), id 31 Sergio (75, $40,000) e id 32 (65, $32,000) `asignada`; id 30 (70, $80,000) en `lista_espera` #1 por `presupuesto_insuficiente` e id 33 (40) #2 por `cupo_agotado` |
| — | correcciones del equipo a HU-15 | `direccion.general` | en `/comite/{id}`, columna «Consultar» con «Ver solicitud» (pantalla de HU-07 en solo lectura) y «Ver expediente»; pantalla de 1600 px; PDF del acta con el formato de los listados oficiales de PROBOSQUE (hoja horizontal y tablas enmarcadas). Ver `docs/decisiones.md` («Corrección del equipo a HU-15…» y «Corrección del equipo al PDF del acta…») | ✅ hecho (revisadas a mano por el equipo el 2026-12-10) |
| 8 | HU-15 | `direccion.general` | `/comite`: acuerdos, votos, acta → `aprobada` | ✅ hecho (demo): acta del comité emitida (bitácora `acta_comite_emitida`) y en el expediente; aprobadas las ids 31, 32 y 34 |
| — | correcciones del equipo y del profesor a HU-16 y HU-28 | `direccion.restauracion`, `solicitante`, sin sesión | PDF de resultados con el formato del listado oficial (solo solicitudes, nombre completo con `RESULTADOS_NOMBRE_COMPLETO`), vista previa del PDF antes de publicar, visor del PDF en `/resultados` con la tabla desplegable (la Dirección ve las dos), botón azul «Ver resultados publicados» en el portal y en la convocatoria, `/mi-resultado` como el mockup HU28 e interruptor `MI_RESULTADO_DETALLE_VISIBLE` (encendido). Ver `docs/decisiones.md` («Corrección del equipo al PDF de los listados de resultados…» y «Pantalla de HU-28…») | ✅ hecho (revisadas a mano por el equipo el 2026-12-10) |
| 9 | HU-16 | `direccion.restauracion` | `/resultados`: publicar | ✅ hecho (demo): resultados de la convocatoria 1 publicados (bitácora `resultados_publicados`) |
| — | correcciones del equipo a HU-17 | `direccion.restauracion`, `unidad.juridica` | el contrato pasa a **Contrato de Adhesión** con el texto de las Reglas de Operación de CC 2026: hoja vertical, declaraciones, tabla «Datos del apoyo», 10 cláusulas y firmas. El borrador se arma al elaborar y al guardar, para la vista previa. El visor se recarga con cada PDF nuevo (`archivo_id` en la ruta). «Generar convenio» guarda las actividades antes de enviar. Ver `docs/decisiones.md` («Contrato de Adhesión con el texto de las Reglas de Operación…») | ✅ hecho (revisadas a mano por el equipo el 2026-12-10) |
| 10 | HU-17 | `direccion.restauracion`, `unidad.juridica` | elabora y libera el contrato | ✅ hecho (demo): contratos id 10 (Sergio, id 31), id 11 (id 32) e id 12 (id 34) elaborados y liberados |
| — | correcciones del equipo a HU-18, HU-20 y HU-21 (revisión de la fase de cumplimiento) | `solicitante`, `delegacion.toluca` | HU-18: se quitó el campo «Fecha de firma» (vacío y de solo lectura) del registro del convenio firmado. HU-20: «Subir informe de actividades» se movió de «Mi contrato» al final de `/mi-resultado`. HU-21: en `/verificaciones/{id}` la Delegación ve el informe del beneficiario (PDF y evidencias). Ver `docs/decisiones.md` («Correcciones del equipo a HU-18, HU-20 y HU-21…») | HU-18 ✅ revisada a mano en el paso 11 (2026-12-10). HU-20 y HU-21: **falta revisarlas a mano** en los pasos 13 y 14 |
| 11 | HU-18 (y 19) | `solicitante`, `delegacion.toluca` | firmado y validado → `contratada` (CLABE opcional) | ✅ hecho (demo): los 3 contratos `firmado`, con firma cargada y validada por la Delegación; 1 CLABE registrada (`clabe_registrada`). **Hallazgo del profesor:** falta firma y fecha en el contrato |
| — | correcciones del equipo en el paso 11 (HU-18 y 19) | `solicitante`, `delegacion.toluca` | «Mi contrato» en las acciones de «Mis solicitudes», «Acción pendiente» con descarga y subida, dos columnas con el visor que muestra el PDF firmado, firma rechazada a la vista en bandeja, detalle y «Mi contrato», ejemplos y catálogo de bancos (select). La revisión del dígito verificador y del banco de la CLABE quedó apagada con `VALIDAR_CLABE=false` (solo se exigen 18 dígitos). Ver `docs/decisiones.md` («Corrección del equipo: «Mi contrato» en las acciones…») | ✅ hecho (revisadas a mano en el paso 11; el catálogo de bancos se probó por la API) |
| — | correcciones del equipo a HU-22 | `finanzas` | `/apoyos/{id}` como el mockup HU22 (monto total como última fila del desglose, nota en verde, «Confirmar cálculo» a la derecha), sin la fila «Descuentos o ajustes» (no hace nada), y **vista previa** del desglose y las ministraciones antes de confirmar (`GET /api/apoyos/solicitudes/{id}/vista-previa`, no guarda). La tabla «Ministraciones» se dejó aunque no está en el mockup. Ver `docs/decisiones.md` («Pantalla de HU-22 corregida contra el mockup HU22») | ✅ hecho (revisadas a mano en el paso 12) |
| 12 | HU-22 | `finanzas` | `/apoyos`: con 5 ha o menos, un pago del 100 % | ✅ hecho (demo): cálculo de Sergio $40,000 en una ministración del 100 % (id 12); id 32 $32,000 al 100 % (id 13); id 34 $920,000 en 70/30 (ministraciones 14 y 15, $644,000 y $276,000) |
| — | correcciones del equipo a HU-20 (y HU-09 y HU-25) | `solicitante`, `tecnico.campo` | en `/mi-resultado`, dos columnas: resultado a la izquierda y «Subir informe de actividades» a la derecha con el **visor** del PDF (vista previa antes de enviar y el entregado después). Evidencia de **1 a 3 fotos** JPG o PNG en ranuras «Foto 1-3» con «+ Agregar» y × (mockup HU20); el backend rechaza más de 3 o archivos que no sean foto. Las mismas ranuras (`compartido/RanurasFotos.tsx`) en la visita técnica `/visitas/{id}` (HU-09) y en `/incumplimientos/{id}` (HU-25, de 1 a 3 fotos o PDF; el backend rechaza más de 3). Ver `docs/decisiones.md` («Corrección del equipo a HU-20: de 1 a 3 fotos…») | HU-20 ✅ revisada a mano en el paso 13. HU-09: **falta revisarla a mano** (no hay visitas abiertas de CC; se puede ver con `CC2026-07` u `08` si se reabre una visita, o en PS/RHF). HU-25: **falta revisarla a mano** (necesita una solicitud en `posible_incumplimiento` o `contratada`) |
| 13 | HU-20 | `solicitante` | informe final con evidencia (solo CC) | ✅ hecho (demo): informes finales en tiempo para las ids 31, 32 y 34 (informes id 3, 4 y 5); el de Sergio con su PDF y 3 fotos de evidencia en el expediente |
| 14 | HU-21 | `delegacion.toluca` | `/verificaciones`, 70 % o más → `verificada` | 🔵 ☑ hecho en vivo (demo): Sergio (id 31) verificado en el navegador con **80 %** (mínimo 70 %), checklist de 3 puntos y minuta (archivo 383), `verificada` a las 19:48. Las ids 32 y 34 se verificaron al 100 % por API (19:45). Las 3 pasaron a `verificada` y la de Sergio solicitó su pago sola |
| 15 | HU-23 y 24 | `direccion.restauracion`, `finanzas` | solicita y paga → `pagada` | 🔵 ☑ hecho en vivo (demo): solicitud de pago id 8 de Sergio con su oficio (archivo 384) y soporte (contrato, identificación, dictámenes), pagada el 2026-12-10: $40,000 por `deposito`, referencia `11111`, sin retraso. Las ministraciones 13, 14 y 15 siguen `programada`, sin solicitud de pago |
| 16 | HU-26 y 28 | `direccion.restauracion`, `solicitante` | `/cierre` → `concluida`; `/mi-resultado` | 🔵 ☑ hecho en vivo (demo, 20:01): cierre de la convocatoria 1 con PDF (archivo 385): 1 beneficiaria (Sergio, id 31 `concluida`, $40,000 pagados), **2 sin concluir** (ids 32 y 34 `verificada`, sin pago), 2 en lista de espera no atendida; 4 `enviada` y 1 `recibida` sin avanzar. **Hallazgo:** el sistema dejó cerrar con solicitudes sin concluir |

**Leyenda:** ✅ verde = probado a mano por el equipo, paso a paso. 🔵 ☑ azul = marcado como hecho porque se recorrió en vivo frente al profesor, sin la revisión paso a paso. 🔧 = corrección aplicada que falta revisar. ▶ = siguiente. Los datos de la revisión del profesor quedaron en la base de desarrollo (los datos de prueba que se mostraron en pantalla).

## Revisión manual del profesor (jueves 2026-12-10): ciclo de vida de CC

El profesor revisó el flujo de CC con datos de prueba. La solicitante 1 (Juan Pérez, `solicitante`) **no ganó**, así que se siguió con la solicitante 3 (Sergio, `solicitante3`, `CC2026-04`) y con ella **se completó el flujo**. Claude preparó varios datos de prueba para mostrarlos a la par de cada paso; están en la base de desarrollo.

**Fallos del sistema durante la demostración**
- La importación de Leaflet falló al capturar el polígono.
- Faltó una lista de datos a la mano (CURP, etc.) en un `.txt` para llenar formularios sin inventarlos. Ya existe `LISTA-DE-PRUEBAS.md` en la carpeta local `Pruebas Probosque`; hay que tenerla a la mano y ampliarla con CURP.
- El visor de PDF de documentos falló de forma intermitente («de manera ocurrente»).
- Masa forestal falló al cargar los datos con internet inestable.
- Masa forestal v6 no se llevó a la demostración: al final hubo que hacer `pull` y `checkout` de la rama para mostrarla. Hay que dejar por escrito que, aunque es independiente, también debe levantarse después de `docker compose up`.

## Checklist de correcciones del profesor (por hacer)

Marcar con `[x]` **solo después de comprobarlo en pantalla**. Cada ítem nuevo con criterio de aceptación lleva su prueba (ver `CLAUDE.md`) y su nota en `docs/decisiones.md`.

Los grupos salen de una revisión del 2026-12-14 que comparó la lista contra el historial de git y el código local. **No se ejecutó ni se probó nada:** «en el código» significa programado, no que funcione. Parte de ese código está sin commit (`/mis-pagos`, `/informe-final`, datos bancarios): reconstruye antes de comprobar.

El mensaje entre paréntesis indica de qué sección venía el ítem.

### A. En el código y completas: comprobar en pantalla

- [x] **A1.** (Demostración) Documentar el arranque de masa forestal (v6) junto con Docker: README, `docs/estado-del-repo.md` y `CLAUDE.md`; confirmar que la rama de masa forestal viaje con la entrega.
  - *Contra qué:* leer los tres archivos. Comprobado el 2026-12-14: la v6 viene en `cambios-2026-12-13`, aún no en `main`; la entrega debe salir de esa rama o fusionarse.
- [x] **A2.** (Demostración) Ampliar `LISTA-DE-PRUEBAS.md` con CURP válidas, listas para copiar.
  - *Contra qué:* `docs/lista-de-pruebas.md`.
- [ ] **A3.** (Expediente) Constancia de aprobación en PDF, agregada al expediente (antes eran dos ítems).
  - *Contra qué:* expediente de una solicitud aprobada por el comité.
- [x] **A4.** (Expediente) Documento de la visita más su minuta.
  - *Contra qué:* expediente después de cerrar una visita técnica.
- [x] **A5.** (Solicitudes) Mejorar «Mi inicio» para que no sea solo texto.
  - *Contra qué:* `/inicio` con varios roles.
- [ ] **A6.** (Contrato) «Liberar para firma» sin observaciones.
  - *Contra qué:* `unidad.juridica`: el botón libera sin enviar el texto (el cuadro de observaciones sigue visible para «Devolver»).
- [ ] **A7.** (Contrato) Firma digital: que firme el usuario.
  - *Contra qué:* `solicitante`, «Mi contrato», botón «Firmar».
- [ ] **A8.** (Verificación) Visita del técnico de campo para verificar los informes finales, con su documento y minuta.
  - *Contra qué:* `/verificaciones`: primero la visita del técnico, después la resolución de la Delegación.
- [ ] **A9.** (Pago) Generación de la nómina.
  - *Contra qué:* `finanzas`, `/pagos`, «Nómina de pagos».
- [ ] **A10.** (Pago) Botón para pagar.
  - *Contra qué:* misma pantalla.
- [ ] **A11.** (Pago) Solicitudes de pago generales (en lote), no una por una.
  - *Contra qué:* «Procesar nómina».
- [ ] **A12.** (Cierre) Cerrar con todas las solicitudes: definir las condiciones para poder cerrar el programa.
  - *Contra qué:* intentar cerrar con una `verificada` sin pagar. Las `enviada` y `recibida` no bloquean.
- [ ] **A13.** (Cierre) Padrón de beneficiarios en PDF: no solo aprobados, sino quienes ya recibieron el apoyo. Es parte de la conclusión.
  - *Contra qué:* `/cierre/{id}`.
- [ ] **A14.** (Cierre) Marcar como beneficiaria a la persona que ya recibió el apoyo.
  - *Contra qué:* `/mi-resultado` con un folio ya pagado.
- [x] **A15.** (Equipo) Identificación oficial: aceptar también el **pasaporte**; la CURP no cuenta como identificación oficial.
  - *Contra qué:* paso del formato FO-PB-502.
- [x] **A16.** (Equipo) Si no existe el registro que se busca (el equipo escribió «referendo», por confirmar a qué pantalla se refiere), mostrar «no existe» en vez de una pantalla vacía.
  - *Contra qué:* buscar un folio de refrendo inventado.

### B. A medias: falta algo

- [x] **B1.** (Pago) Acuse de recepción del dinero por parte del usuario.
  - *Hecho (2026-12-14):* botón y visor PDF en `/mis-pagos`, acuse en el expediente y aviso en notificaciones. Probado en navegador con la 36.
- [ ] **B2.** (Pago) La fecha no se captura: se toma del sistema.
  - *Falta:* la nómina sí la toma, pero `/pagos/registrar/{id}` todavía la pide.
- [ ] **B3.** (Pago) Validar por tipo de pago (efectivo, clave, cheque) para ahorrar captura.
  - *Falta:* solo hay cheque o depósito; no hay efectivo.
- [ ] **B4.** (Pago) FIFO para el pago y para las solicitudes.
  - *Falta:* pagos y visitas sí van en FIFO; la priorización va por puntaje.
- [ ] **B5.** (Contrato) Poner firma y fecha en el contrato al aprobarlo.
  - *Hoy:* aplicado el 2026-12-14 (la firma de Jurídico lleva la fecha de liberación), **falta confirmarlo en pantalla** al firmar `PS2026-01` (paso 13).
- [ ] **B6.** (Expediente) Acuse de visita.
  - *Falta:* solo lo genera la visita de verificación (HU-21), no la visita técnica (HU-09).
- [ ] **B7.** (Expediente) Generar una minuta como documento producido por cada paso.
  - *Hay:* visita, dictamen técnico, dictamen jurídico, comité, contrato y verificación. *No se vio:* recepción, priorización, resultados, pago ni cierre.
- [ ] **B8.** (Demostración) Arreglar la importación de Leaflet en la captura del polígono (cargarlo local, sin depender de internet).
  - *Falta:* va empacado y tiene respaldo; probarlo sin internet.
- [ ] **B9.** (Demostración) Revisar el visor de PDF: falla intermitente al abrir documentos.
  - *Falta:* solo se agregó «Recargar visor»; la causa no se reprodujo.
- [ ] **B10.** (Demostración) Masa forestal: que cargue sus datos con internet inestable (caché o datos locales).
  - *Falta:* el mapa de uso de suelo usa la última copia; probar las demás fuentes sin red.
- [ ] **B11.** (Revisión) Cargar más registros de prueba en los distintos programas, para mostrar los diferentes flujos y excepciones.
  - *Falta:* está el script de acompañantes, pero no hay excepciones cargadas.

### C. Sin hacer

- [ ] **C1.** (Equipo) Filtros por programa en cada unidad, para que no tenga que ver todos los expedientes juntos.
  - *Hoy:* solo se vieron en recepción, priorización e incumplimientos. 2026-12-14: también en `/expedientes`, por programa y estado (falta revisarlo a mano).
- [ ] **C2.** (Cierre) Estadísticas para el dashboard.
  - *Hoy:* se descartaron.
- [ ] **C3.** (Revisión) Armar una convocatoria donde se lleve todo el dinero, para mostrar cómo es el corte.
  - *Hoy:* hay guía en `docs/lista-de-pruebas.md`, sin datos armados.
- [ ] **C4.** (Revisión) Recorrer PS y RHF completas en el navegador con los datos de prueba y la lista de CURP a la mano.
  - *Hoy:* PS va en el paso 4; RHF no ha empezado.
- [ ] **C5.** (Expediente) Revisar qué falta en el expediente y qué documentos se generan en cada paso.
  - *Hoy:* no se encontró esa revisión por escrito.

### D. Falta decidir qué se pidió

- [ ] **D1.** (Contrato) Jurídico no modifica el contrato: los responsables son el ejecutante y el firmante.
  - *Hoy:* Jurídico no tiene permiso de editar, pero sí de devolver con observaciones.
- [ ] **D2.** (Expediente) Mostrar en el expediente lo que ya se envió (en algún punto ya hay un «enviado»).
  - *Hoy:* lista documentos presentados y generados.
- [ ] **D3.** (Solicitudes) Validación de solicitudes después del cierre de la convocatoria.
  - *Hoy:* se bloquea crear y enviar solicitudes.
- [ ] **D4.** (Pago) Quitar la condición que hay en la parte de pagos de administración.
  - *Hoy:* se quitaron las etiquetas «A espera de revisión» y «Validación».
- [ ] **D5.** (Cierre) Recuperar a quienes no cumplieron (no hicieron sus actividades o fallecieron) y pasar su cupo; aplica también a la lista de espera.
  - *Hoy:* existe la baja y la sustitución (HU-25 y 35); falta probarlas.

**Preparación para la siguiente revisión del profesor**
- El profesor revisará **solo Plantaciones Sustentables (PS) y Reforestación (RHF)**. Hoy PS y RHF solo se recorrieron por API y sus pantallas **no se han revisado a mano**: hay que recorrerlas en el navegador, como se hizo con CC. Si todo está bien la calificación es 6; si se presenta algo más, sube.

**Estado de la base tras la demostración del profesor (2026-12-10, convocatoria 1, `probosque`):** este es el flujo vigente. Sustituye a los registros anteriores del recorrido por solicitud (ids 1 a 9, `CC2026-01` a `08`, y la copia `probosque_copia_cc`), que ya no corresponden a la base.

| id | Folio | Solicitante | Estado | Detalle |
|----|-------|-------------|--------|---------|
| 31 | `CC2026-09` | `solicitante3` (Sergio) | **`concluida`** | recorrido completo: 75 puntos, $40,000 al 100 %, verificación al 80 %, pagado por depósito |
| 32 | `CC2026-10` | `solicitante4` (Silvia) | `verificada` | 65 puntos, $32,000; pago pendiente (ministración 13 `programada`) |
| 34 | `CC2026-12` | `solicitante6` (Sonia) | `verificada` | 80 puntos, $920,000 en 70/30; pagos pendientes (ministraciones 14 y 15) |
| 30 | `CC2026-08` | `solicitante` (Sofía) | `lista_espera` #1 | 70 puntos, `presupuesto_insuficiente` |
| 33 | `CC2026-11` | `solicitante5` (Saúl) | `lista_espera` #2 | 40 puntos, `cupo_agotado` |
| 26 | `CC2026-07` | `solicitante` (Sofía) | `recibida` | visita `programada`, sin hacer |
| 27, 28, 29, 35 | sin folio | `solicitante2`, `solicitante3`, `solicitante4`, `solicitante3` | `enviada` | sin recibir |

La solicitud 1 de la prueba (`solicitante`, «Juan Pérez») **no ganó** en la demo: el recorrido se cerró con Sergio. La convocatoria 1 quedó **cerrada** con su PDF de cierre (archivo 385) y resumen: 1 beneficiaria, $40,000 pagados, 2 sin concluir y 2 en lista de espera no atendida. Contratos id 10, 11 y 12 `firmado`; solicitud de pago id 8 `pagada` (pago id 8, depósito, referencia `11111`).


Después: cuando se apliquen las correcciones del checklist se corre otra vuelta completa del ciclo de vida de CC (las pruebas de esa vuelta sustituyen al estado de la demo). Siguen pendientes la segunda vuelta con más de 5 ha en 70/30 y los caminos alternos (HU-08, 25 y 35).

**Pendiente: solicitudes de ejemplo para el cálculo del apoyo (HU-22).** La HU dice: calcular el apoyo según la superficie y el programa (100 % hasta 5 ha y 70/30 con más de 5 ha en CC; 70/30 en estudios y 50/50 en certificación en MFS; montos por hectárea en RHF y PS; hasta 4 ministraciones en PEG). Hoy solo se probó el 100 % de CC. Hacen falta solicitudes de ejemplo (`contratada`, con convocatoria con tarifa) que traigan cada caso. Lo marcado como «no distingue» o «70/30» en MFS, PEG y SAH **no está construido** (`backend/app/servicios/apoyos/ministraciones.py`, función `calendario`) y necesita las reglas del área antes de programarse:

| Programa | Lo que pide la HU-22 | Lo que hace el sistema hoy | Solicitudes de ejemplo que se necesitan |
|---|---|---|---|
| CC | 100 % con 5 ha o menos; 70/30 con más de 5 ha | igual (el 100 % va tras la verificación, decisión del equipo) | una de 5 ha o menos (ya: CC2026-01, 04 y 05) y una de **más de 5 ha** (p. ej. 8 ha) |
| MFS | 70/30 en estudios; 50/50 en certificación | 70/30 siempre; no distingue estudios de certificación | una de **estudios** y una de **certificación** |
| RHF | montos por hectárea | superficie × tarifa de la convocatoria, en 70/30 (supuesto) | una con superficie normal y una **arriba del tope de 50 ha** |
| PS | montos por hectárea | superficie × tarifa de la convocatoria, en 70/30 (supuesto) | una con superficie normal y una **arriba del tope de 50 ha** |
| PEG | hasta 4 ministraciones | 70/30 (2 ministraciones) | una con **4 ministraciones** (falta saber el reparto) |
| SAH | no lo dice la HU | 70/30 | por confirmar con el área |

**Hallazgos de CC** (de las pruebas manuales anteriores a la demo; los ids y folios que citan, `CC2026-01` a `08`, ya no existen en la base):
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
- Paso 10: el contrato salía en texto plano. No hay un modelo de contrato de PROBOSQUE para apoyos ni en el repositorio ni en el Drive. Se armó con las Reglas de Operación de CC 2026, que lo llaman «Contrato de Adhesión». El equipo encontró el contrato `PB-CP-011-2018` (portal de transparencia del Edomex), pero es una **compra a un proveedor** (Ley de Contratación Pública) y no sirve como contenido. Tomar su formato (logos, número de control, hoja oficio, bloque «Validación del contrato» en cada hoja) quedó **descartado por ahora** a pedido del equipo.
- Paso 10: las Reglas de CC dicen que con 5 ha o menos el pago único va **después de la firma**. El sistema lo programa **tras la verificación** (`ministraciones.py`), y el contrato dice lo mismo que el sistema. **Cerrada en el paso 12: el equipo decidió dejarlo tras la verificación** (`docs/decisiones.md`).
- Paso 10: PS y RHF usan por ahora las obligaciones comunes del contrato; falta su clausulado propio.
- Paso 11: el equipo pidió ver «Mi contrato» en las acciones de «Mis solicitudes». En «Mi contrato» pidió la acción pendiente (descargar, firmar y subir) a la izquierda y el visor a la derecha, y que el visor muestre el PDF firmado que se subió. También pidió que la firma rechazada no se vea como «Liberado para firma», ejemplos en los campos de la CLABE y el banco como catálogo. Ver `docs/decisiones.md`. **Por confirmar con PROBOSQUE:** qué bancos acepta; se pusieron 23 de uso común (clave SPEI de Banxico). La validación de la CLABE (dígito verificador y banco) está apagada con `VALIDAR_CLABE=false` para poder probar con CLABE de ejemplo; las CLABE de ejemplo están en la `LISTA-DE-PRUEBAS.md` de la carpeta de pruebas.
- Paso 11, hallazgo: CC2026-05 quedó validado con el PDF `contrato-CC2026-04-FIRMADO.pdf`, que es de otro folio. El sistema no puede revisar el contenido del PDF; le toca a la Delegación. Quedó así en el expediente.
- Paso 12: el equipo pidió que `/apoyos/{id}` traiga el cálculo armado en vez de «Todavía no se calcula el apoyo de esta solicitud»: vista previa antes de «Confirmar cálculo». También quitó la fila «Descuentos o ajustes» del mockup, que no hacía nada. El listado `/apoyos` (sin mockup) solo muestra las solicitudes sin cálculo; para ver una ya calculada hay que entrar a `/apoyos/{id}`. Para que el equipo probara en el navegador, Claude borró en la base los cálculos que había hecho por la API (sin solicitudes de pago); en la bitácora quedan esos `apoyo_calculado` de más.
- Paso 12: la HU-22 pide además 70/30 y 50/50 en MFS, montos por hectárea en RHF y PS y hasta 4 ministraciones en PEG; MFS y PEG no están construidos. Ver «Pendiente: solicitudes de ejemplo para el cálculo del apoyo» arriba.
- Paso 13: el FO-PB-509-A oficial no existe en el Drive ni en la web; las Reglas de CC 2026 solo lo nombran. Para probar se usó una **muestra** con los datos de `CC2026-01`, hecha con el generador de PDF del sistema, y 3 fotos de reforestación de Wikimedia Commons (carpeta `Pruebas Probosque/InformeFinal`). Si PROBOSQUE da el formato oficial, se cambia.
- Paso 13: el equipo pidió de 1 a 3 fotos (solo se podía una), el visor del informe y el informe a la derecha de «Mi resultado». Después pidió las mismas ranuras de fotos en la visita técnica (HU-09). También se pusieron en HU-25 (incumplimientos); ahí siguen aceptando PDF.
- Archivos de la prueba manual (lo que se baja y se sube): carpeta local del equipo `Pruebas Probosque`, con su `LISTA-DE-PRUEBAS.md`. Los contratos `-FIRMADO.pdf` son copias con el sello «FIRMADO».
- **Pendiente:** regenerar `docs/matriz-de-roles.xlsx`. `python scripts/generar_matriz_roles.py` necesita `fastapi` y `openpyxl` fuera de Docker; cambió la descripción del coordinador técnico.
- El catálogo de municipios de la solicitud solo trae 79 de los 125 (faltaba Cuautitlán). Para probar, Cuautitlán se agregó a la Región I Toluca de forma provisional: `docs/decisiones.md`.

## Plantaciones Sustentables (PS): recorrido completo por la API

Por falta de tiempo para la entrega, Claude recorrió PS **por la API** el 2026-12-10, sin navegador. Usó `Escenario` de `app/semillas/flujo_demo.py`, con los usuarios de prueba y las mismas reglas que las pantallas. Convocatoria id 2: $800,000, 3 cupos, $6,000/ha. **Las pantallas de PS no se revisaron a mano.**

| # | HU | Resultado | Estado |
|---|----|-----------|--------|
| 2 a 6 | HU-04 a 12 | 6 solicitudes en Toluca: id 10 `PS2026-01` (`solicitante`, 5 ha), id 11 `PS2026-02` (`solicitante2`, 2 ha), id 12 `PS2026-03` (`solicitante3`, 150 ha), id 13 `PS2026-04` (`solicitante4`, 5 ha) e id 14 `PS2026-05` (`solicitante5`, 5 ha) `factible`; id 15 `PS2026-06` (`solicitante6`, CURP del catálogo de incumplidos) `no_procedente` en el jurídico | ✅ API |
| 7 a 9 | HU-13 a 16 | propuesta enviada, acta emitida (todos a favor) y resultados publicados: aprobadas 10, 11 y 12; 13 y 14 en `lista_espera` por cupo | ✅ API |
| 10 a 15 | HU-17 a 24 | contrato liberado, firmado y validado; apoyo en **70/30** (firma y verificación), los dos pagos con cheque y verificación al 100 %. Id 10 $30,000, id 11 $12,000 e id 12 **$300,000: tope de 50 ha aplicado** (150 ha pedidas) | ✅ API |
| 16 | HU-26 | convocatoria 2 cerrada: 10, 11 y 12 en **`concluida`** | ✅ API |

## Restauración Hidrológico Forestal (RHF): recorrido completo por la API

Igual que PS: por la API el 2026-12-10, sin navegador. Convocatoria id 4: $1,200,000, 3 cupos, $10,000/ha. **Las pantallas de RHF no se revisaron a mano.**

| # | HU | Resultado | Estado |
|---|----|-----------|--------|
| 2 a 6 | HU-04 a 12 | id 16 `RHF2026-01` (`solicitante`, 5 ha), id 17 `RHF2026-02` (`solicitante2`, 2 ha), id 18 `RHF2026-03` (`solicitante3`, 150 ha), id 19 `RHF2026-04` e id 20 `RHF2026-05` (5 ha) `factible`; id 21 `RHF2026-06` `no_procedente` en el jurídico | ✅ API |
| 7 a 9 | HU-13 a 16 | acta emitida y resultados publicados: aprobadas 16, 17 y 18; 19 y 20 en `lista_espera` | ✅ API |
| 10 a 15 | HU-17 a 24 | 70/30 con pagos con cheque y verificación al 100 %: id 16 $50,000, id 17 $20,000 e id 18 **$500,000 (tope de 50 ha)** | ✅ API |
| 16 | HU-26 | convocatoria 4 cerrada: 16, 17 y 18 en **`concluida`** | ✅ API |

**Nota:** las solicitudes de PS y RHF de `solicitante` (ids 10 y 16) aparecen en su «Mis solicitudes» junto a `CC2026-01`. Con esto quedan también las solicitudes de ejemplo de HU-22 «arriba del tope de 50 ha» en PS y RHF (ids 12 y 18).


## Servicios Ambientales Hidrológicos (SAH): recorrido completo por la API (apagado)

**Apagado en el sistema principal** (`PROGRAMAS_SAH_MFS_ACTIVOS=false`). Recorrido el 2026-12-14 por la API, sin navegador, en el segundo entorno (`docker-compose.sah-mfs.yml`, base propia y vacía), con `Escenario` de `app/semillas/flujo_demo.py`. Convocatoria: $1,700,000, sin tarifa. **Las pantallas de SAH no se revisaron a mano.**

| # | HU | Resultado | Estado |
|---|----|-----------|--------|
| 1 | HU-03 | convocatoria publicada solo con presupuesto | ✅ API |
| 2 a 6 | HU-04 a 12 | `solicitante` 25 ha cuenca alta, `solicitante2` 500 ha alta, `solicitante3` 30 ha media/baja, `solicitante4` 25 ha alta con certificado FSC y `solicitante5` 400 ha alta: las 5 `factible`. Rechazados: 10 ha (mínimo 20) y dictamen sin cuenca ni criterios. Montos al dictaminar: $87,500, $1,400,000 (**tope de 400 ha**), $45,000, $90,000 (tarifa FSC) y $1,400,000 | ✅ API |
| 7 a 9 | HU-13 a 16 | propuesta, acta y resultados: 4 aprobadas; la de menor puntaje queda fuera por presupuesto | ✅ API |
| 10 a 12 | HU-17 a 22 | contratos con actividades de SAH, firmados y validados; apoyo en 70/30 (firma y verificación) y primer pago con cheque | ✅ API |
| 13 y 14 | HU-20 y 21 | sin informe final no se admite la visita; con informe, tres al 100 % `verificada` y una al 50 % `posible_incumplimiento` (mínimo 70 %, provisional) | ✅ API |
| 15 y 16 | HU-23, 24 y 26 | 3 `pagada`. El cierre se rechaza (409) porque queda un `posible_incumplimiento` sin resolver, como en los otros programas | ✅ API |

## Manejo Forestal Sustentable (MFS): recorrido completo por la API (apagado)

**Apagado en el sistema principal**, mismas condiciones que SAH. Convocatoria: $500,000, sin tarifa. **Las pantallas de MFS, incluida HU-58, no se revisaron a mano.**

| # | HU | Resultado | Estado |
|---|----|-----------|--------|
| 1 | HU-03 | convocatoria publicada solo con presupuesto | ✅ API |
| 2 a 6 | HU-04 a 12 | `solicitante` 25 ha modalidad 5, `solicitante2` 300 ha modalidad 1 y `solicitante3` 25 ha modalidad 7: `factible`. Rechazados: sin modalidad, superficie fuera del rango y envío sin el polígono del estudio | ✅ API |
| 7 a 9 | HU-13 a 16 | propuesta, acta y resultados: las 3 aprobadas | ✅ API |
| 10 a 12 | HU-17 a 22 | contratos con actividades de MFS; montos $30,000, $165,000 y $25,000 en 70/30 | ✅ API |
| 13 y 14 | HU-58 | no admite informe final ni visita de verificación; modalidad distinta indica el entregable correcto (CA-2); bitácora registrada (CA-1); devolver exige motivo, se devuelve, se reenvía y la Delegación acepta: `verificada` | ✅ API |
| 15 y 16 | HU-23, 24 y 26 | los dos pagos con cheque, `pagada`, y convocatoria cerrada: las 3 en **`concluida`** | ✅ API |

**Sin revisar en SAH y MFS:** las pantallas, el contenido de los PDF (contrato, dictamen y 501-B; solo se comprobó que la solicitud llena se descarga) y el filtro de programas. No son pruebas de `pytest`.

## Avance de la rama `cambios-2026-12-13` (2026-12-13)

- [x] Quitar el máximo de cupos; el corte es solo por presupuesto (migración 0015).
- [x] Campo editable «Monto autorizado para el corte» con el presupuesto publicado visible aparte (`/comite/{id}`).
- [x] Convocatoria cerrada: no se crea ni se envía solicitud; lo enviado se consulta.
- [x] ~~Nombre censurado en resultados por omisión.~~ Revertido el 2026-12-14: el PDF lleva el nombre completo.
- [x] Refrendo buscado en registros previos con «no existe» (migración 0016).
- [x] Firma del contrato con botón «Firmar» (migración 0017).
- [x] Nómina por lote FIFO por transferencia y confirmación de recepción (migración 0018).
- [x] HU-21 en dos etapas, técnico de campo y Delegación (migración 0019).
- [x] HU-25/35: filtro por programa y sustitución decidida por el Comité.
- [x] Pasaporte como identificación; la CURP ya no cuenta.
- [x] Constancia de aprobación y minuta por paso en el expediente.
- [x] Condiciones de cierre (HU-26): no se cierra con solicitudes sin concluir.
- [x] Padrón PDF y marca de beneficiaria.
- [x] Leaflet empacado con respaldo sin internet, caché de masa forestal, botón «Recargar visor» (mitigación, causa sin reproducir).
- [x] Catálogo de 125 municipios (los 45 nuevos, Delegación por confirmar).
- [x] Matriz de roles regenerada; `docs/lista-de-pruebas.md` con CURP, refrendos y el corte que gasta todo el dinero.
- [ ] Sigue pendiente: registros nuevos en la semilla de demostración (hoy solo hay guía en `lista-de-pruebas.md`), recorrer PS y RHF a mano en el navegador, estadísticas para el dashboard (descartado), recuperar incumplidas y pasar su cupo (HU-35 cubre la sustitución).
