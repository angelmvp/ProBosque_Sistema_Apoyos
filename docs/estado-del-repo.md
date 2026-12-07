# Estado del repositorio

Corte: 2026-12-06 · Rama de trabajo: `cambios-2026-11-30` · **Sprint en curso: Sprint 3** (según la nomenclatura del repo).

Fuente de la planeación: `Backlog_PROBOSQUE_v5.xlsx` (hojas Parametros y Sprints). El plan arrancó el 2026-11-10, con sprints de 1 semana, velocidad supuesta de 13 pts y cierre el 2026-12-18. El plan reparte las historias HU-01 a HU-11 en cinco sprints; el repo las entregó agrupadas distinto. Esta tabla sigue lo realmente entregado en el repo. Las fechas son aproximadas, tomadas del historial de git, y conviene confirmarlas con el equipo.

## Avance por sprint

| Sprint | Fecha (aprox.) | Historias entregadas | Qué se entregó |
|---|---|---|---|
| Sprint 1 | 2026-11-10 a 11-23 (merge a `main` el 11-23) | HU-01, HU-02, HU-03 | Acceso por rol y bitácora, portal de convocatorias, gestión de publicaciones |
| Sprint 2 | 2026-11-23 a 11-30 (rama `sprint2`, 11-25) | HU-04, HU-05, HU-06, HU-07 | Asistente de solicitud (501 y 502), documentos, envío con acuse, recepción regional con folio y acuse |
| Sprint 3 | 2026-11-30 a 12-06 (en curso) | HU-08, HU-09, HU-10, HU-11 y HU-MAF-01 a 05 | Documentos faltantes y plazo, visita técnica, polígono, dictamen técnico, y masa forestal (módulo independiente, rama `masa-forestal-sprint3`, 12-03) |

"Entregada" significa documentada e implementada en el repo. No se han corrido las pruebas en esta máquina.

## Historias de usuario (tabla general)

| HU | Tema | Sprint | Documento |
|---|---|---|---|
| 01 | Autenticación y roles | 1 | [hu-01](hu-01.md) |
| 02 | Portal de convocatorias | 1 | [hu-02](hu-02.md) |
| 03 | Gestión de publicaciones | 1 | [hu-03](hu-03.md) |
| 04 | Asistente de solicitud (501 y 502) | 2 | [hu-04](hu-04.md) |
| 05 | Documentos de identidad | 2 | [hu-05](hu-05.md) |
| 06 | Propiedad, requisitos y envío | 2 | [hu-06](hu-06.md) |
| 07 | Recepción regional y acuse | 2 | [hu-07](hu-07.md) |
| 08 | Faltantes y plazo | 3 | [hu-08](hu-08.md) |
| 09 | Visita técnica y diagnóstico | 3 | [hu-09](hu-09.md) |
| 10 | Polígono georreferenciado | 3 | [hu-10](hu-10.md) |
| 11 | Dictamen técnico | 3 | [hu-11](hu-11.md) |
| MAF-01 a 05 | Masa forestal (módulo independiente) | 3 | `masa-forestal/README.md` |
| 12 a 23+ | Dictamen jurídico, puntaje, priorización, aprobación, resultados, contratos, pagos | Sin entregar | Backlog v5 |

## Ramas
| Rama | Situación |
|---|---|
| `main` | Estable, última actualización 2026-11-23. |
| `cambios-2026-11-30` | Rama más avanzada de ProBosque (HU-01 a HU-11 más SMTP). Incluye el merge local de `masa-forestal-sprint3`, aún sin `push`. |
| `masa-forestal-sprint3` | Masa forestal, última actividad 2026-12-03. Ya integrada en la rama de trabajo. |
| `masa-forestal`, `masa-forestal-sprint1`, `sprint2`, `modificaciones-sprint1` | Anteriores; su contenido ya está en las ramas de arriba. |

## Pendientes y límites conocidos
- Sin FO-PB-520-B ni programa Guardabosques; PSAHEM catalogado pero no habilitado.
- Fuera de alcance: shapefile (HU-46), traslapes entre programas, notificar a no aprobados (HU-51).
- Varias reglas están "por confirmar" con PROBOSQUE o el profesor: ver `decisiones.md`.
- Correo: sin `SMTP_SERVIDOR` solo se registra en la bandeja de salida.
- Masa forestal: el cálculo de biomasa y CO2 (MAF-N-02) se pospuso; **Actualizar CDSE** requiere credenciales.
- Masa forestal no está integrada al portal ni al Docker; corre aparte en :4173 con su propio `.venv` (Python 3.14 funciona aunque su README pide 3.12).

## Entorno local verificado (2026-12-06)
Docker Desktop 29.9.3, WSL2, Python 3.14. ProBosque levantado con `docker compose up --build -d` (4 contenedores sanos) y masa forestal en http://127.0.0.1:4173/. Esto solo aclara dónde va el trabajo; no es un requisito del proyecto.
