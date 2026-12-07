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
| e | HU-15 comité con votos | **Construido, sin commit** (a la espera de revisión) |
| f | HU-16 publicación de resultados | Pendiente |
| g | Pantallas restantes (`/resultados`) y prueba de flujo de punta a punta por programa (`test_flujo_sprint4y5.py`) | Pendiente |
| h | Documentación (`hu-12.md` a `hu-16.md`, `api.md`, `base-de-datos.md`, `decisiones.md`, README, matriz de roles) | Pendiente; este archivo adelanta el estado |

Pruebas del backend en Docker: **183 pasan y 2 fallan**. Las dos fallas son las del entorno (`test_autollenado_deshabilitado_por_defecto` por `HABILITAR_AUTOLLENADO=true` en el compose, y `test_matriz_roles_esta_sincronizada` porque `scripts/` no está montada en el contenedor). No hay fallas nuevas. `npm run tipos` pasa.

## 2. Historias

| HU | Pts | Backend | Pantallas | Pruebas |
|---|---|---|---|---|
| HU-12 Dictamen jurídico | 5 | Hecho | `/juridico`, `/juridico/[id]` | `test_hu12_dictamen_juridico.py` (CA-1 a CA-8) |
| HU-13 Puntaje | 8 | Hecho | Dentro de `/priorizacion/[id]` | `test_hu13_puntaje.py` (CA-1 a CA-6) |
| HU-14 Priorización y lista de espera | 8 | Hecho | `/priorizacion`, `/priorizacion/[id]` | `test_hu14_priorizacion.py` (CA-1 a CA-7) |
| HU-15 Comité | 8 | Hecho | `/comite`, `/comite/[id]` | `test_hu15_comite.py` (CA-1 a CA-6) |
| HU-16 Publicación de resultados | 5 | Pendiente | Pendiente (`/resultados`, `/resultados/[id]`) | Pendiente |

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

### HU-16 · Publicación de resultados (pendiente)
Tres listados (aprobados, lista de espera, no procedentes) que se eligen al publicar, nombre censurado, sin motivos ni montos, una sola vez por convocatoria, consulta pública sin sesión y PDF. Las tablas `resultados_publicados` y `resultados_items` ya existen en la migración 0008.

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
- HU-16 (servicio, módulo público, PDF, pantallas) y su prueba de privacidad.
- `pruebas/test_flujo_sprint4y5.py`: CC, PS y RHF de punta a punta con varios roles, con un 403 por historia.
- Escenario de demostración `app/semillas/flujo_demo.py` (necesita HU-12 a HU-16 ya hechas).
- Documentación de la sección 9.3 correspondiente al Sprint 4 y guion de demostración.
- Matriz de roles (`docs/matriz-de-roles.xlsx`): pendiente por indicación; `test_matriz_roles_esta_sincronizada` ya falla por el entorno.
- Fila de `finanzas` y `unidad.juridica` en la tabla de usuarios del `README.md`.
- Superficie mínima de RHF (0.25 ha en el código frente a 0.5 ha según el análisis), tabla de puntaje y valores del comité: siguen por confirmar con el área.
- Regla «una persona por núcleo» de HU-13: fuera de alcance.

## 6. Comparación contra los mockups (pendiente)

**No se ha comparado.** Las pantallas del Sprint 4 se construyeron sin tener el mockup real, siguiendo la sección 8.4 del plan y los estilos de las pantallas existentes (`sprint2-page`, `s2-tabla`, `s2-boton`). Cuando se entregue el mockup real, para cada fila hay que revisar: campos y su orden, textos y rótulos, acciones disponibles por rol, estados vacíos y mensajes de error, y el flujo entre pantallas.

| Ruta | HU | Rol | Mockup | Resultado de la comparación |
|---|---|---|---|---|
| `/juridico` | 12 | Unidad Jurídica | Pendiente de recibir | Sin comparar |
| `/juridico/[id]` | 12 | Unidad Jurídica | Pendiente de recibir | Sin comparar |
| `/dictamenes/[id]` (casillas D10) | 11 | Técnico dictaminador | Pendiente de recibir | Sin comparar |
| `/priorizacion` | 13, 14 | Dirección | Pendiente de recibir | Sin comparar |
| `/priorizacion/[id]` | 13, 14 | Dirección | Pendiente de recibir | Sin comparar |
| `/comite` | 15 | Dirección General | Pendiente de recibir | Sin comparar |
| `/comite/[id]` | 15 | Dirección General | Pendiente de recibir | Sin comparar |
| `/admin/publicaciones` (presupuesto, cupos y tarifa) | 3 | Dirección General | Pendiente de recibir | Sin comparar |
| `/resultados`, `/resultados/[id]` | 16 | Público y Dirección | Pendiente de recibir | Sin construir |

## 7. Commits del sprint
| Commit | Contenido |
|---|---|
| `b209559` | Puntos a y b: D14, grupos, migración 0008, modelos, semillas, monto |
| `1ac90a1` | HU-12 y casillas D10 |
| `4ee9944` | HU-13 y HU-14 |
| (sin commit) | HU-15 comité y reorganización de `docs/` por sprint |
