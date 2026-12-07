# Avance del Sprint 4 (HU-12 a HU-16)

Corte: 2026-12-07 · Rama `Sprint4y5` · Especificación: [plan-sprint4y5.md](../plan-sprint4y5.md) (decisiones D1 a D15 cerradas).
Este documento dice qué está hecho, qué falta y qué falta comparar contra los mockups. Se actualiza al cerrar cada punto del plan de trabajo.

## 1. Resumen

| Punto | Contenido | Estado |
|---|---|---|
| a | D14 (dictamen técnico «no procede» → `no_procedente`) y separación del grupo «Mujeres / pueblos indígenas» (D11), con migración | Hecho · commit `b209559` |
| b | Migración 0008 completa, modelos, semillas, roles `unidad_juridica` y `finanzas`, monto compartido, datos de priorización en HU-03 | Hecho · commit `b209559` |
| c | HU-12 dictamen jurídico + casillas de viabilidad del dictamen técnico (D10) | Hecho · commit `1ac90a1` |
| d | HU-13 puntaje y HU-14 priorización con lista de espera | Hecho · commit `4ee9944` |
| e | HU-15 comité con votos | Hecho · commit `0e72c39` |
| f | HU-16 publicación de resultados | Hecho (sin commit) |
| g | Pantallas `/resultados` y prueba de flujo de punta a punta por programa (`test_flujo_sprint4y5.py`) | Hecho (sin commit) |
| h | Documentación (`hu-12.md` a `hu-16.md`, `api.md`, `base-de-datos.md`, `decisiones.md`, README) | Hecha. Falta la matriz de roles (por indicación) |
| i | Comparación de las pantallas contra los mockups del equipo (`mockupsIMG/`, fuera de git) | Hecha para el Sprint 4 (sección 6) |

Pruebas del backend en Docker: **199 pasan y 2 fallan**. Las dos fallas son las del entorno (`test_autollenado_deshabilitado_por_defecto` por `HABILITAR_AUTOLLENADO=true` en el compose, y `test_matriz_roles_esta_sincronizada` porque `scripts/` no está montada en el contenedor). No hay fallas nuevas. `npm run tipos` pasa.

## 2. Historias

| HU | Pts | Backend | Pantallas | Pruebas |
|---|---|---|---|---|
| HU-12 Dictamen jurídico | 5 | Hecho | `/juridico`, `/juridico/[id]` | `test_hu12_dictamen_juridico.py` (CA-1 a CA-8) |
| HU-13 Puntaje | 8 | Hecho | Dentro de `/priorizacion/[id]` | `test_hu13_puntaje.py` (CA-1 a CA-6) |
| HU-14 Priorización y lista de espera | 8 | Hecho | `/priorizacion`, `/priorizacion/[id]` | `test_hu14_priorizacion.py` (CA-1 a CA-7) |
| HU-15 Comité | 8 | Hecho | `/comite`, `/comite/[id]` | `test_hu15_comite.py` (CA-1 a CA-6) |
| HU-16 Publicación de resultados | 5 | Hecho | `/resultados`, `/resultados/[id]` | `test_hu16_resultados.py` (CA-1 a CA-6) y `test_flujo_sprint4y5.py` |

### HU-12 · Dictamen jurídico
- Rutas: `GET /api/juridico/pendientes`, `GET|PUT /api/juridico/solicitudes/{id}`, `POST …/emitir`, `GET …/archivo`.
- Permisos: `juridico.dictaminar` (solo `unidad_juridica`) y `juridico.ver` (`unidad_juridica`, `direccion_general`, `direccion_restauracion`).
- La bandeja solo muestra solicitudes `dictaminada`. Las marcas `en_listado_incumplidos` y `tiene_adeudo` se precargan del catálogo `personas_incumplidas` (solo registros vigentes); corregirlas exige explicarlo en observaciones.
- Con litigio, documentos sin validez, adeudo o listado de incumplidos, el resultado es siempre `no_procedente` y el motivo es obligatorio. La sanción PROFEPA no cambia el resultado y la aclaración sale en la respuesta, el PDF y el correo.
- Al emitir: PDF al expediente, bitácora, estado `factible` o `no_procedente`, correo con el motivo y cálculo del puntaje.

### HU-13 · Puntaje
- Tabla de 100 puntos como constantes del código (`servicios/priorizacion/puntaje.py`), rotulada «valores de referencia» en respuesta y pantalla.
- Solo para solicitudes `factible`; se calcula al emitir el dictamen jurídico `procedente` y también a mano. Se congela cuando la propuesta se envía al comité.

### HU-14 · Priorización
- Rutas: `GET /api/priorizacion/convocatorias`, `GET|POST …/{id}/puntajes`, `GET|POST …/{id}/propuesta`, `POST …/{id}/propuesta/enviar`, `GET|POST /api/priorizacion/solicitudes/{id}/puntaje`.
- `asignar()` es una función pura (6.3 del plan): orden por puntaje, fecha de registro y folio; lo que no cabe por cupo o por presupuesto pasa a lista de espera con motivo y orden, y se sigue con la siguiente. Cada fila guarda el presupuesto restante.
- Permisos: `priorizacion.gestionar` (`direccion_general`, `direccion_restauracion`) y `priorizacion.ver` (esos dos y `unidad_juridica`).

### HU-15 · Comité
- Rutas: `GET /api/comite/convocatorias`, `GET /api/comite/convocatorias/{id}`, `PUT …/acuerdos`, `PUT …/votos`, `POST …/acta/emitir`, `GET …/acta/archivo`. Permiso `comite.aprobar` (solo `direccion_general`, que actúa como Secretaría Técnica).
- Un acuerdo por solicitud de la propuesta; todo cambio frente a lo propuesto exige motivo.
- Al emitir se valida: cupos, presupuesto, dictamen jurídico procedente de cada aprobada, quórum (presentes > la mitad de los integrantes activos) y votos a favor > en contra. Si algo falla, 422 con la lista de campos.
- El acta emitida es inmutable, lleva número (`ACUERDO-CC-2026-001`) y fecha de sesión, y su PDF (sin nombres de personas, solo folios) va al expediente de cada solicitud. Las solicitudes pasan a `aprobada`, `lista_espera` o `no_aprobada`, la priorización queda `cerrada` y se notifica a cada solicitante.
- Los 5 integrantes del comité son registros **ficticios**. En la operación real votan personas reales del Comité de Admisión y Seguimiento (R10); aquí la Secretaría Técnica captura sus votos.

### HU-16 · Publicación de resultados
Ver [hu-16.md](hu-16.md). Rutas: `GET /api/resultados/convocatorias`, `GET …/{id}`, `POST …/{id}/vista-previa`, `POST …/{id}/publicar`, `GET …/{id}/pdf` (`resultados.publicar`: `direccion_general` y `direccion_restauracion`) y, sin sesión, `GET /api/publico/resultados`, `…/{id}` y `…/{id}/pdf`. Se publica una sola vez, con el acta emitida; el endpoint público lee solo `resultados_items`.

## 3. Cambios sobre lo anterior
- **HU-11 (D14):** un dictamen técnico «no procede» deja la solicitud en `no_procedente` (antes `dictaminada`). La bandeja del técnico y `/api/poligonos/pendientes` siguen mostrando esas solicitudes cuando tienen dictamen emitido.
- **HU-11 (D10):** el dictamen técnico guarda `zona_prioritaria`, `sin_sobreposicion`, `primera_vez` y `observaciones_viabilidad` dentro del JSON `criterios`.
- **HU-04 (D11):** el grupo «Mujeres / pueblos indígenas» pasa a «Mujeres» y «Pueblos y comunidades indígenas». La migración copia los vínculos viejos a ambos grupos (solo afecta datos de desarrollo).
- **HU-03:** el formulario de publicación captura presupuesto, cupos y tarifa por hectárea.
- **HU-07:** al recibir, `monto_solicitado` = superficie apoyable × tarifa de la convocatoria (nulo si no hay tarifa).
- `test_hu01_autenticacion.py` se actualizó con los menús nuevos de `direccion.general`, `direccion.restauracion` y `unidad.juridica`.

## 4. Decisiones tomadas al construir (pasarlas a `decisiones.md`)
- La superficie apoyable para el monto excluye los conceptos de preservación (RHF) y mantenimiento (PS) de los tres años previos; `ps_mantenimiento_navidena` sí cuenta (por confirmar). El puntaje usa la superficie total declarada.
- Un solo dictamen jurídico `no_procedente` se fuerza cuando hay impedimento, igual que `recibe_otro_pago_ambiental` en HU-11.
- `no_procedente` ya lo usaba HU-08 para el plazo vencido; HU-16 incluirá esas solicitudes en el listado de no procedentes (6.6 del plan).
- `unidad_juridica` y `finanzas` nacieron sin permisos; cada permiso se asigna con su módulo. `finanzas` seguirá sin permisos hasta el Sprint 5.
- Rutas agregadas al plan 8.3 porque las pantallas las necesitan: `GET|POST /api/priorizacion/convocatorias/{id}/puntajes` y `GET /api/comite/convocatorias`.
- Los montos viajan como texto con dos decimales en el JSON, no como número.

## 5. Pendientes del Sprint 4
- Guion de demostración `docs/guion-demo-sprint4y5.md`: pendiente. El escenario `app/semillas/flujo_demo.py` ya está hecho (ver `docs/pruebas-manuales.md`, sección 2.1) y tiene su prueba `test_flujo_demo.py`.
- Matriz de roles (`docs/matriz-de-roles.xlsx`): pendiente por indicación; ahora debe sumar `resultados.publicar`. `test_matriz_roles_esta_sincronizada` ya falla por el entorno.
- Superficie mínima de RHF (0.25 ha en el código frente a 0.5 ha según el análisis), tabla de puntaje y valores del comité: siguen por confirmar con el área.
- Regla «una persona por núcleo» de HU-13: fuera de alcance.

## 6. Comparación contra los mockups (hecha para el Sprint 4)

Los mockups son wireframes HTML del equipo (`mockupsIMG/Mockups_HTML/HU11` a `HU16b`, `HU03`; la carpeta está en `.gitignore`). Se compararon campos, rótulos, acciones por rol y flujo. Las pantallas de HU-01 a HU-11 ya estaban validadas y no se tocaron.

| Ruta | Mockup | Diferencia encontrada | Resultado |
|---|---|---|---|
| `/juridico/[id]` | HU12 | Faltaba el «Dictamen técnico previo» y el rótulo «por confirmar» de la revisión legal | **Corregido** (dato `dictamen_tecnico_previo` y rótulos) |
| `/juridico/[id]` | HU12 | El mockup lista acreditaciones en positivo; el sistema usa impedimentos (D7) | Diferencia aceptada, por confirmar con el área |
| `/dictamenes/[id]` (casillas D10) | HU11 | Las casillas D10 y «otro pago ambiental» no están en el mockup | Se conservan (D10); el resto coincide |
| `/priorizacion/[id]` (puntaje) | HU13 | Faltaban «Orden», «Estado» (Priorizada / En espera) y el botón «Calcular prioridad» | **Corregido** |
| `/priorizacion/[id]` (corte) | HU14 | Rótulos «Asignada» y «Enviar al comité»; faltaban el resumen (presupuesto disponible, monto acumulado, dentro del corte) y la nota de desempate | **Corregido** |
| `/comite/[id]` | HU15 | Faltaban solicitante, columnas Técnico y Jurídico y el rótulo del motivo | **Corregido** |
| `/comite/[id]` | HU15b | Faltaban los tres listados (con motivo de los no procedentes) y la acción «autorizar publicación» | **Corregido** (se emite el acta y queda autorizada) |
| `/comite/[id]` | HU15 | El mockup tiene «Aprobar / Rechazar»; el sistema añade «lista de espera» (D9) | Diferencia aceptada |
| `/resultados`, `/resultados/[id]` | HU16, HU16b | Construidas siguiendo el mockup: vista previa, publicar, tabla pública Folio / Beneficiario / Resultado | Conforme |
| `/admin/publicaciones` | HU03, HU03b | Presupuesto, cupos y tarifa no están en el mockup (los pide HU-14) | Se conservan; el resto coincide |

## 7. Commits del sprint
| Commit | Contenido |
|---|---|
| `b209559` | Puntos a y b: D14, grupos, migración 0008, modelos, semillas, monto |
| `1ac90a1` | HU-12 y casillas D10 |
| `4ee9944` | HU-13 y HU-14 |
| `0e72c39` | HU-15 comité y reorganización de `docs/` por sprint |
| (sin commit) | HU-16, prueba de flujo, ajustes contra mockups, escenario de demostración y documentación |
