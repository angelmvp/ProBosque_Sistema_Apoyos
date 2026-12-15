# Estado del repositorio

Corte: 2026-12-07 · Rama estable: `main` (PR #3 fusionado, `8b8f68f`) · **Sprint 4 terminado en la rama `Sprint4y5`** (todo con commit; la fusión a `main` queda pendiente hasta revisarlo con el profesor). **Trabajo en curso: rama `3ProgramasCompletos`** (creada el 2026-12-07 desde la punta de `Sprint4y5`, `1665ed7`, y publicada en `origin`): Sprint 5 más pago y cierre, como camino crítico. Las entregas 1 y 2 están construidas, con commit y subidas; **faltan las pruebas manuales**.

**Cambio de prioridad (2026-12-07):** ya no se entrega por sprints, sino por **ciclos de vida completos**. La meta es presentar pronto al menos 3 ciclos de vida completos de la solicitud (CC, PS y RHF), de la convocatoria a `concluida`, más masa forestal. El Sprint 5 no se puede posponer porque es la mitad de ese flujo, así que se junta con el pago y el cierre en la rama `3ProgramasCompletos`. Ver [plan-flujos-completos-3.md](plan-flujos-completos-3.md).

Fuente de la planeación: `Backlog_PROBOSQUE_v5.xlsx` (hojas Parametros y Sprints). El plan arrancó el 2026-11-10, con sprints de 1 semana, velocidad supuesta de 13 pts y cierre el 2026-12-18. La hoja Sprints asigna HU-01 a 03 al Sprint 1, HU-04 a 07 al Sprint 2, HU-08 a 11 al Sprint 3, HU-12 a 16 al Sprint 4 y HU-17 a 22 al Sprint 5. **Discrepancia dentro del xlsx (2026-12-07):** el plan detallado de la pestaña Sprints coincide con esta numeración (el Sprint 6 trae HU-23 a 29). En cambio, la columna Sprint de la pestaña Backlog (y la tabla resumen de la misma pestaña Sprints, con 59 pts y 11 historias) sigue con una versión anterior: pone HU-06 y 07 en el 3, HU-08 y 09 en el 4, HU-10 y 11 en el 5 y deja HU-12 en adelante sin asignar. Para el equipo manda el plan detallado de Sprints; la pestaña Backlog está por corregir. Las fechas de los sprints ya entregados son aproximadas, sacadas del historial de git; conviene confirmarlas con el equipo.

## Avance por sprint

| Sprint | Fecha (aprox.) | Historias entregadas | Qué se entregó |
|---|---|---|---|
| Sprint 1 | 2026-11-10 a 11-23 (merge a `main` el 11-23) | HU-01, HU-02, HU-03 | Acceso por rol y bitácora, portal de convocatorias, gestión de publicaciones |
| Sprint 2 | 2026-11-23 a 11-30 (rama `sprint2`, 11-25) | HU-04, HU-05, HU-06, HU-07 | Asistente de solicitud (501 y 502), documentos, envío con acuse, recepción regional con folio y acuse |
| Sprint 3 | 2026-11-30 a 12-06 (PR #3 a `main`) | HU-08, HU-09, HU-10, HU-11 y HU-MAF-01 a 05 | Documentos faltantes y plazo, visita técnica, polígono, dictamen técnico, y masa forestal (módulo independiente) |
| **Sprint 4** | Backlog: 12-01 a 12-07 · rama `Sprint4y5` | HU-12 a HU-16 hechas y con commit; pantallas comparadas con los mockups; falta fusionar a `main` (pendiente de revisión con el profesor) | Dictamen jurídico, puntaje, priorización con lista de espera, comité con votos y publicación de resultados. Avance: [avance-sprint4](sprint-4/avance-sprint4.md) · Plan: [plan-sprint4y5.md](plan-sprint4y5.md) |
| **Sprint 5** | Backlog: 12-08 a 12-14 · **se construye en la rama `3ProgramasCompletos`** (ya creada) | HU-17 a HU-22 construidas en `3ProgramasCompletos` (entrega 1; HU-19 en la entrega 2) | Contrato, firma, CLABE, informe final, verificación en campo y cálculo de apoyos. Reglas: [plan-sprint4y5.md](plan-sprint4y5.md) · Orden y entregas: [plan-flujos-completos-3.md](plan-flujos-completos-3.md) |

"Entregada" significa documentada e implementada en el repo.

## Avance para completar funcionalidad (fuera de la numeración de sprints)

No es un sprint del backlog: es el avance para que **CC, PS y RHF** recorran el ciclo de vida completo de una solicitud. Es la **prioridad actual**: incluye el Sprint 5 y se entrega en dos partes.

| Etapa | Rama | Historias | Estado | Plan |
|---|---|---|---|---|
| 3 programas completos · entrega 1 (camino feliz a `concluida`, pago con cheque) | `3ProgramasCompletos` (rama hermana; creada desde la punta de `Sprint4y5`) | HU-17, 18, 22, 23, 24, 20 (CC), 21 y 26 · 49 pts | **Construida, con commit y subida** (`24da427`, 2026-12-07). Pruebas manuales pendientes. Docs: [3-programas-completos](3-programas-completos/README.md) | [plan-flujos-completos-3.md](plan-flujos-completos-3.md) |
| 3 programas completos · entrega 2 (caminos alternos) | `3ProgramasCompletos` | HU-25, 35, 19 y 28 · 17 pts | **Construida, con commit y subida** (`3da549c`, 2026-12-07). Pruebas manuales pendientes. Docs: [3-programas-completos](3-programas-completos/README.md) | [plan-flujos-completos-3.md](plan-flujos-completos-3.md) |
| Variantes por programa | Por definir | HU-29, 31 (RHF), HU-33 (CC), HU-39 (PS y RHF) y transversales (HU-27, 30, 32, 34, 36, 37) | Solo documentadas | Sección 7 del plan anterior |

**Orden de las entregas:** 1) `Sprint4y5` (Sprint 4) → PR a `main`, **pendiente**: no se fusiona hasta revisarlo con el profesor; 2) `3ProgramasCompletos` → PR a `main`, abierto cuando `Sprint4y5` ya esté fusionado. Las dos son ramas hermanas: el trabajo de una no depende de que la otra se fusione. La rama `flujosCompletos3` del plan anterior ya no se crea.

## Historias de usuario (tabla general)

Estado: **Hecha** = backend, pantalla y pruebas en el repo · **Pendiente** = sin construir · **Planeada** = solo documentada. Corte 2026-12-07.

| HU | Tema | Sprint / etapa | Estado | Documento |
|---|---|---|---|---|
| 01 | Autenticación y roles | 1 | Hecha | [hu-01](sprint-1/hu-01.md) |
| 02 | Portal de convocatorias | 1 | Hecha | [hu-02](sprint-1/hu-02.md) |
| 03 | Gestión de publicaciones | 1 | Hecha | [hu-03](sprint-1/hu-03.md) |
| 04 | Asistente de solicitud (501 y 502) | 2 | Hecha | [hu-04](sprint-2/hu-04.md) |
| 05 | Documentos de identidad | 2 | Hecha | [hu-05](sprint-2/hu-05.md) |
| 06 | Propiedad, requisitos y envío | 2 | Hecha | [hu-06](sprint-2/hu-06.md) |
| 07 | Recepción regional y acuse | 2 | Hecha | [hu-07](sprint-2/hu-07.md) |
| 08 | Faltantes y plazo | 3 | Hecha | [hu-08](sprint-3/hu-08.md) |
| 09 | Visita técnica y diagnóstico | 3 | Hecha | [hu-09](sprint-3/hu-09.md) |
| 10 | Polígono georreferenciado | 3 | Hecha | [hu-10](sprint-3/hu-10.md) |
| 11 | Dictamen técnico | 3 | Hecha | [hu-11](sprint-3/hu-11.md) |
| MAF-01 a 05 | Masa forestal (módulo independiente) | 3 | Hecha (MAF-N-02 pospuesto) | `masa-forestal/README.md` |
| 12 | Dictamen jurídico | 4 | Hecha | [avance-sprint4](sprint-4/avance-sprint4.md) |
| 13 | Puntaje | 4 | Hecha | [avance-sprint4](sprint-4/avance-sprint4.md) |
| 14 | Priorización y lista de espera | 4 | Hecha | [avance-sprint4](sprint-4/avance-sprint4.md) |
| 15 | Comité con votos | 4 | Hecha | [avance-sprint4](sprint-4/avance-sprint4.md) |
| 16 | Publicación de resultados | 4 | Hecha | [avance-sprint4](sprint-4/avance-sprint4.md) |
| 17, 18, 20, 21, 22 | Contrato, firma, informe final (CC), verificación y apoyos | 5 → 3 programas completos (entrega 1) | Hecha (falta prueba manual) | [3-programas-completos](3-programas-completos/README.md) |
| 19 | CLABE | 3 programas completos (entrega 2) | Hecha (falta prueba manual) | [hu-19](3-programas-completos/hu-19.md) |
| 23, 24, 26 | Solicitud de pago, pago (cheque) y cierre | 3 programas completos (entrega 1) | Hecha (falta prueba manual) | [3-programas-completos](3-programas-completos/README.md) |
| 25, 28, 35 | Incumplimientos, consulta del resultado, sustitución | 3 programas completos (entrega 2) | Hecha (falta prueba manual) | [hu-25](3-programas-completos/hu-25.md), [hu-28](3-programas-completos/hu-28.md), [hu-35](3-programas-completos/hu-35.md) |

## Ramas

| Rama | Situación |
|---|---|
| `main` | Estable. Tiene HU-01 a HU-11 y masa forestal (PR #3 fusionado el 2026-12-06). |
| `Sprint4y5` | Creada desde `main` el 2026-12-06. Tiene el Sprint 4 completo (HU-12 a HU-16, la prueba de flujo, los ajustes contra mockups y la documentación), punta en `1665ed7`. Publicada en `origin/Sprint4y5`. **Fusión a `main` pendiente** de revisión con el profesor. |
| `3ProgramasCompletos` | Creada el 2026-12-07 desde la punta de `Sprint4y5` (`1665ed7`), publicada en `origin/3ProgramasCompletos`. Las entregas 1 y 2 están construidas, con commit (`24da427` y `3da549c`) y subidas; los diagramas de ciclo de vida van en un commit aparte. **No es estable: la estable es `main`.** Rama hermana: no espera la fusión de `Sprint4y5`. Sustituye a `flujosCompletos3`, que ya no se crea. |
| `cambios-2026-11-30`, `masa-forestal-sprint3` | Ya fusionadas en `main` por el PR #3. |
| `masa-forestal`, `masa-forestal-sprint1`, `sprint2`, `modificaciones-sprint1` | Anteriores; su contenido ya está en `main`. |

## Insumos de la planeación

- El análisis técnico y funcional del equipo (HU-12 a 16 y HU-28, 2026-12-06) está en `sprint-4/PROBOSQUE análisis técnico y funcional HU-12 a HU-16 y HU-28.md`. Se revisó y se corrigió en [plan-sprint4y5.md](plan-sprint4y5.md), sección 3.
- Decisiones tomadas el 2026-12-06: comité con votos de integrantes ficticios, tres listados de resultados configurables, sanción PROFEPA que solo resta puntos, separar el grupo "Mujeres / pueblos indígenas", roles nuevos `unidad_juridica` y `finanzas`, firma autógrafa digitalizada y HU-28 con sesión y por folio.

## Diagramas de ciclo de vida (para la demo)

Un diagrama de flujo por programa, con la HU, el rol y la pantalla en cada paso, y debajo la tabla de trazabilidad: [CC](diagramas/ciclo-de-vida-cc_conUsuarios.html), [PS](diagramas/ciclo-de-vida-ps_conUsuarios.html) y [RHF](diagramas/ciclo-de-vida-rhf_conUsuarios.html). Los opcionales, con pasos numerados y guía de prueba: [SAH](diagramas/ciclo-de-vida-sah_conUsuarios.html) y [MFS](diagramas/ciclo-de-vida-mfs_conUsuarios.html). Se abren en el navegador. Se editan a mano (el generador se borró el 2026-12-13).

**Trazabilidad (cruce del 2026-12-07)** entre el backlog (`Backlog_PROBOSQUE_v5.xlsx`, hojas Backlog y Trazabilidad) y la matriz de módulos (`PROBOSQUE_Modulos_Trazabilidad.xlsx`, hoja Necesidades).
- En las 28 historias de los diagramas, el módulo de la historia en el backlog coincide con el que la matriz asigna a su necesidad.
- **Por confirmar con el equipo:** el backlog no marca algunas historias del ciclo común para todos los programas, aunque el sistema las aplica a los tres. CC: HU-03, 13, 14, 24, 28 y 35. PS: HU-02, 24 y 35. RHF: HU-03, 13 y 24. Hay que marcarlas en el backlog o documentarlas como transversales (HU-24 ya estaba anotada en `decisiones.md`).
- Necesidades de CC, PS y RHF que este ciclo **no** cubre (quedan para las variantes por programa): CC-N12 (HU-33), CC-N17 (HU-38, módulo por confirmar), PS-N07 (HU-27), PS-N15 y RHF-N14 (HU-39), PS-N19 y RHF-N18 (HU-30 y 37) y RHF-N04 (HU-29).

## Interruptores de configuración

Entre las funciones **apagadas** están el acuse de recepción (`ACUSE_RECEPCION_ACTIVO`), la validación de la zona del polígono (`VALIDAR_ZONA_PREDIO`), la de los datos bancarios (`VALIDAR_CLABE`) y los estados en la lista de expedientes (`ESTADOS_EXPEDIENTES_VISIBLES`).

Se cambian en `.env` (copia de `.env.ejemplo`) o en `docker-compose.yml`. Después reconstruye con `docker compose up --build -d`.

| Interruptor | Valor actual | Qué hace | Por qué |
|---|---|---|---|
| `ACUSE_RECEPCION_ACTIVO` | **`false` (apagado)** | HU-07: no se genera ni se muestra el acuse de recepción. Con `true` vuelve | Lo pidió el profesor (2026-12-09) |
| `VALIDAR_ZONA_PREDIO` | **`false` (apagado)** | HU-10: no revisa que los vértices del polígono queden dentro del municipio de la solicitud. Con `true` se rechazan los que quedan fuera | Lo pidió el equipo (2026-12-09) |
| `VALIDAR_CLABE` | **`false` (apagado)** | HU-19: no revisa nada de los datos bancarios (titular, banco ni CLABE); se guarda lo capturado. Con `true` se exigen titular, banco del catálogo y CLABE de 18 dígitos con verificador y banco correctos | Lo pidió el equipo para poder probar con CLABE de ejemplo (2026-12-10) |
| `MI_RESULTADO_DETALLE_VISIBLE` | `true` (encendido) | HU-28: en «Mi resultado» el solicitante ve siguiente paso, resultado de la convocatoria, puntaje y avance. Con `false` solo ve folio, programa y estado | El profesor pidió poder ocultarlo; el equipo lo deja encendido (2026-12-10) |
| `RESULTADOS_NOMBRE_COMPLETO` | `true` (encendido) | HU-16: el PDF de resultados lleva el nombre completo, como el listado oficial. Con `false` lleva el nombre censurado de la tabla pública (HU-16-CA-4) | Lo pidió el equipo (2026-12-10) |
| `MONTO_CORTE_EDITABLE` | `true` (encendido) | HU-14: se puede cambiar el monto del corte en la propuesta de priorización. Con `false` se usa solo el de la convocatoria | Corrección recibida por el equipo (2026-12-14) |
| `VALIDACION_POLIGONO_ACTIVA` | `true` (encendido) | HU-10.5: la Delegación valida el polígono antes del dictamen técnico. Con `false` el polígono pasa directo al dictaminador | Lo pidió el profesor (2026-12-09) |
| `ESTADOS_EXPEDIENTES_VISIBLES` | **`false` (apagado)** | Lista de expedientes (`/expedientes`): no se muestran el filtro ni la columna «Estado»; queda el filtro por programa. Con `true` vuelven. Solo cambia la pantalla: la API sigue entregando el estado y el detalle del expediente no cambia | Lo pidió el equipo (2026-12-14) |
| `HABILITAR_AUTOLLENADO` | `true` (encendido, solo desarrollo) | Botón «Llenar con datos de prueba» en la solicitud | Para pruebas |
| `CARGAR_DATOS_DEMO` | `false` (apagado) | Carga las convocatorias y los expedientes ficticios | Evitar datos ficticios en la demostración (equipo, 2026-12-14) |

Los detalles de cada uno están en `docs/decisiones.md`.

## Pendientes y límites conocidos

- **Hecho (2026-12-09): rollback de las pantallas de la entrega 1 a los mockups originales.** HU-17, 17b, 18, 20, 21, 21b, 22, 23, 24 y 26 se rehicieron contra `mockupsIMG/Mockups_HTML/HU17` a `HU26`, conservando la lógica y la API (HU-19, 25, 28 y 35 ya se habían hecho con sus mockups). Las diferencias están en `decisiones.md`; `mockupsIMG/Mockups_HTML/desarrollado/` no es referencia. **HU-01 a HU-10 no se compararon contra los mockups**: ya estaban probadas desde los sprints 1 a 3.
- **Pendiente, con prioridad: prueba manual del flujo completo de los 3 programas (CC, PS y RHF)** de punta a punta, por usabilidad y contra los mockups aprobados, más las **correcciones del profesor**. Es lo único que falta del rollback. Guía de pasos con los datos de demostración: `3-programas-completos/prueba-manual-rollback.md`; casos por historia y recorridos F (CC), G (PS), H (RHF) e I (baja y sustitución) en `pruebas-manuales.md`. Si la prueba muestra una desconcordancia con el backend, la migración se hace después de ella. Las entregas solo están probadas con pruebas automáticas y `npm run tipos`; falta también `next build`.
- **Prueba manual en curso (2026-12-09):** CC va en el paso 4 (HU-09 y 10). Avance y hallazgos en `diagramas/checkpoints-pruebas.md`. En HU-09 y 10 se aplicaron correcciones del profesor y del equipo (`decisiones.md`): cola FIFO, pantallas según los mockups HU09b y HU10, mapa interactivo para el polígono (Leaflet, con imagen satelital y zonas de OpenStreetMap; requiere internet) y confirmación al terminar el trabajo del técnico de campo. La contraseña de los usuarios de prueba ahora es `admin123`. **Tras bajar estos cambios, usa `docker compose up --build -d -V`**: el frontend agregó `leaflet` y sin `-V` el contenedor conserva las dependencias viejas.
- **Rama estable: `main`.** `3ProgramasCompletos` es una rama de trabajo, **no estable**: no se fusiona a `main` hasta cerrar las pruebas manuales y la revisión del equipo.
- Pruebas del backend en Docker (última corrida, 2026-12-07, con la entrega 1): 225 pasan y 2 fallan, ambas del entorno: `HABILITAR_AUTOLLENADO=true` en el compose y la carpeta `scripts/` no montada en el contenedor (la matriz de roles se regenera aparte y se comprobó a mano). `npm run tipos` y `next build` sin errores.
- Sin FO-PB-520-B ni programa Guardabosques; PSAHEM está catalogado pero no habilitado.
- Fuera de alcance: shapefile (HU-46), traslapes entre programas, notificar a no aprobados (HU-51).
- Varias reglas están "por confirmar" con PROBOSQUE o el profesor: ver `decisiones.md`. Se suman las de los planes nuevos: superficie mínima de RHF (0.25 frente a 0.5 ha), mínimos de cumplimiento, ministraciones de PS y RHF y quién paga en CC, PS y RHF.
- Correo: sin `SMTP_SERVIDOR`, solo se registra en la bandeja de salida.
- Masa forestal: el cálculo de biomasa y CO2 (MAF-N-02) se pospuso; **Actualizar CDSE** requiere credenciales. No está integrada al portal: es un servidor propio en :4173, que desde el 2026-12-13 arranca con `docker compose up`.

## Entorno local verificado (2026-12-06)

Docker Desktop 29.9.3, WSL2, Python 3.14. ProBosque levantado con `docker compose up --build -d` (4 contenedores sanos) y masa forestal en http://127.0.0.1:4173/.
