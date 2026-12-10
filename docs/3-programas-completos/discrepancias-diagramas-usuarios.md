# Discrepancias: diagramas «con usuarios» vs. usuarios reales del sistema

Los diagramas `docs/diagramas/ciclo-de-vida-{cc,ps,rhf}_conUsuarios.html` están **pendientes de corrección**. Este documento solo registra las diferencias; no se corrigió nada. Aquí «usuario real» es lo que hoy implementa el sistema: los roles y permisos sembrados en `backend/app/semillas/roles.py` y los usuarios del README (sección «Usuarios de prueba»).

Alcance de la revisión: se comparó el usuario que muestra cada caja con los permisos del rol. Falta una pasada caja por caja contra las pantallas y contra la guía de pruebas manuales.

## Diferencias detectadas

| # | Dónde | El diagrama dice | El sistema real | Qué decidir |
|---|---|---|---|---|
| 1 | HU-17 (elaborar y liberar el contrato) | Solo `direccion.general` | `contratos.elaborar` lo tienen `direccion.general` **y** `direccion.restauracion` | Mostrar ambos o restringir el permiso |
| 2 | HU-23 (solicitud de pago) | Solo `direccion.general` | `pagos.solicitar` lo tienen `direccion.general` **y** `direccion.restauracion` | Igual que el punto 1 |
| 3 | HU-35 (sustitución) | Solo `direccion.general` | `sustituciones.aplicar` lo tienen ambas direcciones | Igual que el punto 1 |
| 4 | HU-13 y HU-14 (puntaje y priorización) | `direccion.restauracion` | `priorizacion.gestionar` lo tienen ambas direcciones (la tabla del diagrama dice solo «Dirección») | Aclarar el rol en la tabla y en la caja |
| 5 | HU-16 (publicación de resultados) | `direccion.restauracion` | `resultados.publicar` lo tienen ambas direcciones | Igual que el punto 4 |
| 6 | HU-22 y HU-24 (finanzas) | `finanzas` / «Finanzas» | El rol real se llama «Dirección de Administración y Finanzas»; el correo es `finanzas@probosque.test` (usuario Fernando Finanzas Administración) | Unificar el nombre del rol |
| 7 | HU-21 (verificación en campo) y HU-18 (validación de firma) | `delegacion.toluca` | Los permisos son del rol de delegación regional, pero el usuario real es **uno solo, de la región I (Toluca)**; otras regiones no tienen usuario de prueba | Aclarar que Toluca es el ejemplo de la región |
| 8 | Pasos del solicitante (HU-19, 20, 28, 08) | `solicitante` | Existen `solicitante@` y `solicitante2@` a `solicitante6@`; el diagrama no dice con cuál se hace cada recorrido ni que son personas distintas (la sustitución de HU-35 necesita al menos dos) | Indicar el usuario por escenario |
| 9 | HU-01 (acceso) | «Todos» | Hay 9 roles con 10 usuarios base más 5 solicitantes de demostración | Opcional: listarlos |
| 10 | Encabezado de los diagramas | Contraseña `Probosque2026!` para todos | Correcto solo para desarrollo; no debe leerse como credencial de operación | Dejar la nota «solo desarrollo» |

## Notas
- Los puntos 1 a 5: el sistema deja a ambas direcciones y el diagrama muestra a una sola. La corrección se hace contra los xlsx del equipo (documentación base del proyecto: `Backlog_PROBOSQUE_v5.xlsx` y `PROBOSQUE_Modulos_Trazabilidad.xlsx`), que dicen qué rol debe hacer cada paso; si el xlsx difiere del sistema, se decide allí si cambia el diagrama o los permisos.
- La referencia para corregir son esos xlsx, no la matriz generada con `scripts/generar_matriz_roles.py`, que solo refleja lo que el sistema hace hoy.

## Corrección contra el backlog v5 (2026-12-09)
Manda `Backlog_PROBOSQUE_v5.xlsx` (Drive). Resueltos: puntos **1** (HU-17), **2** (HU-23) y el cierre **HU-26**, que en el backlog son de la Dirección de Restauración (R07): los diagramas ya muestran `direccion.restauracion` y `cierre.ejecutar` se agregó a ese rol. Puntos 4 y 5: la tabla dice «Dir. Restauración», que coincide con el backlog. Lo que sigue pendiente está en `docs/decisiones.md`, sección «Roles del ciclo de vida corregidos contra el backlog v5».
