# 3 programas completos · entregas 1 y 2

Ciclo de vida completo de CC, PS y RHF (de la aprobación del comité a `concluida`). Entrega 1: camino feliz con pago por cheque. Entrega 2: caminos alternos (CLABE y pago por depósito, incumplimientos y bajas, sustitución con la lista de espera y consulta del resultado). Plan: [plan-flujos-completos-3.md](../plan-flujos-completos-3.md).

| HU | Tema | Documento |
|---|---|---|
| 17 | Contrato y revisión jurídica | [hu-17](hu-17.md) |
| 18 | Firma del contrato | [hu-18](hu-18.md) |
| 20 | Informe final (CC) | [hu-20](hu-20.md) |
| 21 | Verificación en campo y minuta | [hu-21](hu-21.md) |
| 22 | Apoyos y ministraciones | [hu-22](hu-22.md) |
| 23 | Solicitud de pago | [hu-23](hu-23.md) |
| 24 | Pago de la ministración | [hu-24](hu-24.md) |
| 19 | Datos bancarios (CLABE) · entrega 2 | [hu-19](hu-19.md) |
| 25 | Incumplimientos, suspensiones y bajas · entrega 2 | [hu-25](hu-25.md) |
| 28 | Consultar mi resultado · entrega 2 | [hu-28](hu-28.md) |
| 35 | Sustitución con la lista de espera · entrega 2 | [hu-35](hu-35.md) |
| 26 | Cierre del ejercicio | [hu-26](hu-26.md) |

Pruebas: `backend/pruebas/test_ciclo_de_vida.py` (punta a punta por programa: CC con 5 ha o menos, CC con más de 5 ha, PS y RHF; más una prueba por criterio de aceptación). `backend/pruebas/test_entrega2.py` (una prueba por criterio de aceptación de HU-19, 25, 28 y 35). Migraciones `0009` y `0010` (entrega 1) y `0011` (entrega 2).

Las pantallas de la **entrega 2** (HU-19, 25, 28 y 35) se hicieron abriendo antes sus mockups; las diferencias están en `decisiones.md`.

Las pantallas de la **entrega 1** (HU-17 a HU-24 y HU-26) se rehicieron contra los mockups originales del equipo el 2026-12-09 (diferencias en `decisiones.md`; HU-01 a HU-10 no se compararon porque ya estaban probadas).

**Pendiente, con prioridad:** la prueba manual del flujo completo de los 3 programas y las correcciones del profesor. Pasos: [prueba-manual-rollback.md](prueba-manual-rollback.md) y `docs/pruebas-manuales.md`.

Diagramas con usuarios (`docs/diagramas/*_conUsuarios.html`): pendientes de corrección; las diferencias con los usuarios reales están en [discrepancias-diagramas-usuarios.md](discrepancias-diagramas-usuarios.md).
