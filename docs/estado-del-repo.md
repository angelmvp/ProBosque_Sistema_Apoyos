# Estado del repositorio

Corte: 2026-12-06 · Rama estable: `main` (PR #3 fusionado, `8b8f68f`) · **Trabajo en curso: rama `Sprint4y5`** (Sprint 4 y 5 del backlog).

Fuente de la planeación: `Backlog_PROBOSQUE_v5.xlsx` (hojas Parametros y Sprints). El plan arrancó el 2026-11-10, con sprints de 1 semana, velocidad supuesta de 13 pts y cierre el 2026-12-18. La hoja Sprints asigna HU-01 a 03 al Sprint 1, HU-04 a 07 al Sprint 2, HU-08 a 11 al Sprint 3, HU-12 a 16 al Sprint 4 y HU-17 a 22 al Sprint 5. Las fechas de los sprints ya entregados son aproximadas, sacadas del historial de git; conviene confirmarlas con el equipo.

## Avance por sprint

| Sprint | Fecha (aprox.) | Historias entregadas | Qué se entregó |
|---|---|---|---|
| Sprint 1 | 2026-11-10 a 11-23 (merge a `main` el 11-23) | HU-01, HU-02, HU-03 | Acceso por rol y bitácora, portal de convocatorias, gestión de publicaciones |
| Sprint 2 | 2026-11-23 a 11-30 (rama `sprint2`, 11-25) | HU-04, HU-05, HU-06, HU-07 | Asistente de solicitud (501 y 502), documentos, envío con acuse, recepción regional con folio y acuse |
| Sprint 3 | 2026-11-30 a 12-06 (PR #3 a `main`) | HU-08, HU-09, HU-10, HU-11 y HU-MAF-01 a 05 | Documentos faltantes y plazo, visita técnica, polígono, dictamen técnico, y masa forestal (módulo independiente) |
| **Sprint 4 y 5** | Backlog: 12-01 a 12-07 y 12-08 a 12-14 · rama `Sprint4y5` | HU-12 a HU-16 y HU-17 a HU-22 (**planeadas, sin construir**) | Dictamen jurídico, puntaje, priorización con lista de espera, comité con votos, publicación de resultados; contrato, firma, CLABE, informe final, verificación en campo y cálculo de apoyos. Plan: [plan-sprint4y5.md](plan-sprint4y5.md) |

"Entregada" significa documentada e implementada en el repo.

## Avance para completar funcionalidad (fuera de la numeración de sprints)

No es un sprint del backlog: es el avance para que **CC, PS y RHF** recorran el ciclo de vida completo de una solicitud. Va **después** de `Sprint4y5`, para no mezclar el orden de las entregas.

| Etapa | Rama | Historias | Estado | Plan |
|---|---|---|---|---|
| Flujos completos de 3 programas | `flujosCompletos3` (rama hermana; se crea al terminar `Sprint4y5`, desde lo más reciente) | HU-23, HU-24, HU-25, HU-26, HU-28 y HU-35 | Planeada, sin crear la rama | [plan-flujos-completos-3.md](plan-flujos-completos-3.md) |
| Variantes por programa | Por definir | HU-29, 31 (RHF), HU-33 (CC), HU-39 (PS y RHF) y transversales (HU-27, 30, 32, 34, 36, 37) | Solo documentadas | Sección 5 del plan anterior |

**Orden de las entregas:** 1) `Sprint4y5` → PR a `main`; 2) `flujosCompletos3` → PR a `main`.

## Historias de usuario (tabla general)

| HU | Tema | Sprint / etapa | Documento |
|---|---|---|---|
| 01 | Autenticación y roles | 1 | [hu-01](sprint-1/hu-01.md) |
| 02 | Portal de convocatorias | 1 | [hu-02](sprint-1/hu-02.md) |
| 03 | Gestión de publicaciones | 1 | [hu-03](sprint-1/hu-03.md) |
| 04 | Asistente de solicitud (501 y 502) | 2 | [hu-04](sprint-2/hu-04.md) |
| 05 | Documentos de identidad | 2 | [hu-05](sprint-2/hu-05.md) |
| 06 | Propiedad, requisitos y envío | 2 | [hu-06](sprint-2/hu-06.md) |
| 07 | Recepción regional y acuse | 2 | [hu-07](sprint-2/hu-07.md) |
| 08 | Faltantes y plazo | 3 | [hu-08](sprint-3/hu-08.md) |
| 09 | Visita técnica y diagnóstico | 3 | [hu-09](sprint-3/hu-09.md) |
| 10 | Polígono georreferenciado | 3 | [hu-10](sprint-3/hu-10.md) |
| 11 | Dictamen técnico | 3 | [hu-11](sprint-3/hu-11.md) |
| MAF-01 a 05 | Masa forestal (módulo independiente) | 3 | `masa-forestal/README.md` |
| 12 a 16 | Dictamen jurídico, puntaje, priorización, comité, publicación | 4 (en curso: HU-12 a HU-15 construidas) | [avance-sprint4](sprint-4/avance-sprint4.md) · [plan-sprint4y5](plan-sprint4y5.md) |
| 17 a 22 | Contrato, firma, CLABE, informe final, verificación, apoyos | 5 (planeado) | [plan-sprint4y5](plan-sprint4y5.md) |
| 23 a 26, 28, 35 | Pago, incumplimientos, cierre, consulta del resultado, sustitución | Flujos completos (planeado) | [plan-flujos-completos-3](plan-flujos-completos-3.md) |

## Ramas

| Rama | Situación |
|---|---|
| `main` | Estable. Tiene HU-01 a HU-11 y masa forestal (PR #3 fusionado el 2026-12-06). |
| `Sprint4y5` | Creada localmente desde `main` el 2026-12-06, sin `push`. Por ahora solo tiene los planes en `docs/`. |
| `flujosCompletos3` | Todavía no existe. Se crea al terminar `Sprint4y5`. |
| `cambios-2026-11-30`, `masa-forestal-sprint3` | Ya fusionadas en `main` por el PR #3. |
| `masa-forestal`, `masa-forestal-sprint1`, `sprint2`, `modificaciones-sprint1` | Anteriores; su contenido ya está en `main`. |

## Insumos de la planeación

- El análisis técnico y funcional del equipo (HU-12 a 16 y HU-28, 2026-12-06) está en `sprint-4/PROBOSQUE análisis técnico y funcional HU-12 a HU-16 y HU-28.md`. Se revisó y se corrigió en [plan-sprint4y5.md](plan-sprint4y5.md), sección 3.
- Decisiones tomadas el 2026-12-06: comité con votos de integrantes ficticios, tres listados de resultados configurables, sanción PROFEPA que solo resta puntos, separar el grupo "Mujeres / pueblos indígenas", roles nuevos `unidad_juridica` y `finanzas`, firma autógrafa digitalizada y HU-28 con sesión y por folio.

## Pendientes y límites conocidos

- Pruebas del backend en Docker (última corrida): 85 pasan y 6 fallan. Cuatro fallan por la zona horaria: el contenedor usa UTC y el sistema la hora de México; esto se comprobó en 2 de los 4 casos. Las otras dos son del entorno: `HABILITAR_AUTOLLENADO=true` en el compose y la carpeta `scripts/` no montada en el contenedor.
- Sin FO-PB-520-B ni programa Guardabosques; PSAHEM está catalogado pero no habilitado.
- Fuera de alcance: shapefile (HU-46), traslapes entre programas, notificar a no aprobados (HU-51).
- Varias reglas están "por confirmar" con PROBOSQUE o el profesor: ver `decisiones.md`. Se suman las de los planes nuevos: superficie mínima de RHF (0.25 frente a 0.5 ha), mínimos de cumplimiento, ministraciones de PS y RHF y quién paga en CC, PS y RHF.
- Correo: sin `SMTP_SERVIDOR`, solo se registra en la bandeja de salida.
- Masa forestal: el cálculo de biomasa y CO2 (MAF-N-02) se pospuso; **Actualizar CDSE** requiere credenciales. No está integrada al portal ni al Docker: corre aparte en :4173 con su propio `.venv`.

## Entorno local verificado (2026-12-06)

Docker Desktop 29.9.3, WSL2, Python 3.14. ProBosque levantado con `docker compose up --build -d` (4 contenedores sanos) y masa forestal en http://127.0.0.1:4173/.
