# SAH y MFS en un sistema aparte (entregable opcional)

Fecha: 2026-12-14 · Estado: **en pausa** (decisión del equipo, 2026-12-14): solo existe este documento; no hay código ni Docker aparte · Lo desarrolla Claude Sonnet con el [prompt](#prompt-para-sonnet) de este documento.

## Contexto

La **entrega principal son CC, PS y RHF**, con su demo en vivo. Los otros tres programas comparten el proceso genérico (convocatoria → solicitud → recepción → dictámenes → puntaje → comité → resultados → contrato → pago), así que se analizó si también se podían construir.

| Programa | Decisión | Motivo |
|---|---|---|
| Servicios Ambientales Hidrológicos (SAH) | Se construye, versión básica | Es el más parecido: paga por hectárea, 70/30, con informe y verificación |
| Manejo Forestal Sustentable (MFS) | Se construye solo con estudios técnicos (ETF), después de SAH | Paga un monto fijo por modalidad y el segundo pago depende de un documento |
| MFS con certificación FSC | Fuera | Agrega grupos de predios y cadena de custodia; no cabe antes del cierre |
| Guardabosques (PEG) | Fuera | Es muy diferente: sin monto por superficie, dos solicitantes, comité propio y reportes mensuales |

SAH y MFS **no van en la demo en vivo**, salvo que el profesor lo pida. Por eso se prueban en otro Docker, con otra base de datos. El código es el mismo: **una sola carpeta y una sola rama**. El plan cierra el 2026-12-18.

## Los dos sistemas

| | Principal | Aparte |
|---|---|---|
| Programas visibles | CC, PS y RHF | Los mismos, más SAH y MFS-ETF |
| Carpeta y rama | `ProBosque_Sistema_Apoyos`, rama de trabajo actual | Las mismas |
| Archivo de Docker | `docker-compose.yml` | `docker-compose.sah-mfs.yml` (por crear) |
| Proyecto Docker | `probosque` | `probosque-sahmfs` |
| `PROGRAMAS_SAH_MFS_ACTIVOS` | `false` | `true` |
| Portal | http://localhost:3000 | http://localhost:3001 |
| API | http://localhost:8000/docs | http://localhost:8001/docs |
| PostgreSQL | 5432 | 5433 |
| pgAdmin y masa forestal | 5050 y 4173 | No se levantan |

**Se comparte** todo el código: una corrección en CC, PS o RHF aparece en los dos. **No se comparten** la base de datos, los archivos subidos ni las sesiones. Las migraciones corren en las dos bases, cada una al arrancar su backend.

## Decisiones tomadas (2026-12-14)

| Tema | Decisión |
|---|---|
| Cuenca de SAH, de la que depende la tarifa | La elige el **técnico en su dictamen** (campo nuevo, por confirmar con el área) |
| Reglas de Operación de SAH (no se encontraron en el Drive) | Sonnet las **busca en la Gaceta del Gobierno**; si no aparecen, valores provisionales marcados «por confirmar» |
| Mockup HU-58, Entregables (MFS) | **Aprobado** por el equipo: se construye sin volver a preguntar |
| Quién acepta la bitácora de MFS, que libera el segundo pago | La **Delegación Regional** (el mockup HU-58 no lo dice; por confirmar con el área) |
| Rama | **Ninguna nueva.** Se trabaja en la misma rama y carpeta; SAH y MFS se separan con un interruptor |
| Alcance | **SAH primero, MFS después.** MFS empieza cuando una persona del equipo revise SAH |

## Stoppers

| # | Stopper | Estado |
|---|---|---|
| 1 | El código es compartido y se recarga al guardar: un error a medias en un archivo común también tumba el portal 3000 | Abierto: no desarrollar SAH ni MFS mientras se prueba o se presenta la demo |
| 2 | Una columna nueva en una tabla existente rompe el portal 3000 hasta que su backend se reinicie y migre | El prompt pide tablas nuevas, no columnas |
| 3 | Dos proyectos con el mismo nombre en Docker se reemplazan entre sí | Lo evita la etapa 0 |
| 4 | `localhost:3000` y `localhost:3001` comparten cookies: las sesiones se cruzarían | Lo evita la etapa 0 |
| 5 | Reglas de SAH | Decidido; abierto hasta encontrarlas |
| 6 | Cuenca de SAH | Decidido |
| 7 | Mockup HU-58 | Resuelto |
| 8 | Tiempo: si SAH no llega al segundo pago el 2026-12-16, MFS queda solo documentado | Abierto |

## Cómo empezar

Solo cuando el equipo decida reactivarlo, de preferencia al terminar la prueba manual de CC, PS y RHF.

1. Haz commit de lo pendiente: es el punto al que se puede volver si algo común se rompe.
2. Abre Sonnet en `ProBosque_Sistema_Apoyos` y pega el prompt. Se detiene al terminar las etapas 0, 1 y 2 para que lo revises.

## Prompt para Sonnet

````markdown
# Tarea: SAH básico y MFS-ETF en un sistema aparte

Trabajas en `ProBosque_Sistema_Apoyos`, en la rama actual; no crees otra. Antes de empezar revisa `git status`: si hay cambios sin commit, detente y avísame. Lee `CLAUDE.md`, `docs/contribuir.md`, `docs/estado-del-repo.md`, `docs/decisiones.md` y `docs/OpcionalesEntregables/sah-mfs-sistema-aparte.md`. Todo en español.

CC, PS y RHF son la entrega principal y corren en el Docker `probosque` (portal 3000). Vas a agregar Servicios Ambientales Hidrológicos (SAH) y Manejo Forestal Sustentable (MFS), que solo se verán en un segundo Docker (`probosque-sahmfs`, portal 3001). Los dos usan el mismo código, separado por un interruptor, y cada uno tiene su propia base.

El portal 3000 recarga el código al guardar: lo que rompas en un archivo común se rompe ahí también. Haz cambios pequeños y nunca dejes un archivo a medias.

## Límites
- No modifiques `docker-compose.yml` ni levantes, detengas o reinicies los contenedores, volúmenes o base del proyecto Docker `probosque` (puertos 3000, 8000, 5432, 5050 y 4173).
- Usa siempre `docker compose -f docker-compose.sah-mfs.yml ...`. Sin el `-f` actúas sobre la demo. No uses `down -v` ni `prune`.
- No agregues columnas a tablas existentes: la base de la demo no se migra hasta que su backend se reinicia. Usa tablas nuevas. Si no hay otra forma, detente y pregunta.
- CC, PS y RHF deben comportarse exactamente igual que hoy.
- No toques `.env`. No hagas commit, push ni PR sin que te lo pida. Sin `Co-Authored-By` ni «Generated with Claude Code».
- No diseñes pantallas. Reutiliza las existentes. La única pantalla nueva permitida es HU-58, cuyo mockup ya aprobó el equipo: `mockupsIMG/Mockups_HTML/HU58.dc.html`. Si necesitas otra, detente y pregunta.
- Se permiten campos nuevos en pantallas existentes solo si el programa los exige. Anótalos en `docs/decisiones.md` como «diferencia por confirmar».
- No inventes reglas. Lo que falte va como valor provisional, marcado «por confirmar» en el código y en `docs/decisiones.md`.

Fuera de alcance: PEG, MFS-FSC (modalidades 11 a 15), fiduciaria, comité FIPASAHEM como módulo propio, fondos concurrentes, FO-PB-520-A, mapa de cuencas, y HU-44 a 51, 53, 57 y 59 a 61.

## Etapa 0. Segundo Docker
1. Agrega el interruptor `PROGRAMAS_SAH_MFS_ACTIVOS` en `backend/app/nucleo/configuracion.py`, en `false` por omisión. Debe evaluarse al ejecutar, no en la semilla, porque la semilla no actualiza programas que ya existen. Apagado, SAH y MFS siguen sin solicitud en línea, como hoy.
2. Crea `docker-compose.sah-mfs.yml` a partir de `docker-compose.yml`, con las mismas carpetas de código:
   - `name: probosque-sahmfs`
   - Puertos: frontend `3001:3000`, backend `8001:8000`, db `5433:5432`.
   - Sin `pgadmin` ni `masa-forestal`, ni sus volúmenes.
   - En el backend, con valores fijos: `PROGRAMAS_SAH_MFS_ACTIVOS: "true"`, `NOMBRE_COOKIE_SESION: sesion_probosque_sahmfs`, una `CLAVE_SECRETA` de desarrollo distinta y `CARGAR_DATOS_DEMO: "false"`.
3. Valida con `docker compose -f docker-compose.sah-mfs.yml config` que el nombre y los puertos no coincidan con los de `probosque`. Solo si no coinciden, levántalo con `docker compose -f docker-compose.sah-mfs.yml up --build -d`.
4. Confirma con `docker ps` que los contenedores `probosque-*` originales siguen arriba, y que responden http://localhost:3000 y http://localhost:3001.

Detente y muéstrame el resultado.

## Etapa 1. Soporte para más programas
No reorganices el código: agrega SAH y MFS junto a lo que ya existe, sin cambiar los valores ni el camino de CC, PS y RHF. Lugares que dependen del programa:
- `apoyos/calculo.py`: `TOPES_HA` y la tarifa única por convocatoria
- `apoyos/ministraciones.py`: calendarios; hoy todo lo que no es CC cae en 70/30
- `cumplimiento/servicio.py`: `MINIMOS` (da KeyError con otros programas) y el informe final limitado a CC
- `contratos/servicio.py`: `PLANTILLA`, obligaciones y documentos
- `seguimiento/poligonos.py`: `MINIMOS_HA`; `seguimiento/fundamento.py`: `CON_NUMERAL`
- `requisitos/servicio.py`: `REQUISITOS` y `CONCEPTOS`
- `priorizacion/puntaje.py`: tabla de puntaje
- Frontend: listas fijas de 3 programas en `incumplimientos/page.tsx` y `recepcion/page.tsx`, y condiciones por programa en `solicitudes/` e `informe-final/`. Con el interruptor apagado no debe verse nada de SAH ni MFS

Busca también otros usos con grep. Un módulo no importa a otro: lo compartido va en `servicios/`.

Migraciones: la siguiente de la secuencia, solo con tablas nuevas.

Al terminar, corre `docker compose -f docker-compose.sah-mfs.yml exec backend pytest -q` y `docker compose -f docker-compose.sah-mfs.yml exec frontend npm run tipos`. Si una prueba falla, comprueba si ya fallaba antes de tus cambios y repórtalo. Detente y muéstrame el resultado.

## Etapa 2. SAH básico, de la solicitud a `concluida`
Primero busca en la web las «Reglas de Operación del Programa Pago por Servicios Ambientales Hidrológicos del Estado de México 2026» en la Gaceta del Gobierno (legislacion.edomex.gob.mx) y en probosque.edomex.gob.mx. De ellas necesitas: tabla de puntaje (8.1.1.1), mínimo de cumplimiento, obligaciones (8.1.7) y montos (7.1.1 y 7.2).
- Si las encuentras, dime la liga y cita el numeral de cada valor. Si contradicen este prompt, avísame antes de aplicarlas. Al parecer la tabla de puntaje omite los criterios 10 y 11: no los inventes.
- Si no aparecen, o solo hay de otro año, usa la tabla de puntaje actual y un mínimo de cumplimiento provisional, por confirmar.

Reglas ya conocidas:
- Formato FO-PB-501-A (ya está). Ya existen los conceptos `psahem_superficie` y `psahem_concurrente` y el requisito `certificado_manejo`. El concurrente queda sin uso.
- Tarifa por hectárea (Convocatoria 2026):

| Zona | Sin FSC | Con FSC | Superficie |
|---|---|---|---|
| Cuenca alta | $3,500 | $3,600 | 20 a 400 ha (hasta 450 con FSC) |
| Cuenca media y baja | $1,500 | $1,700 | 20 a 300 ha |

- La cuenca la elige el técnico en el dictamen técnico: campo nuevo, obligatorio solo en SAH. La tarifa con FSC aplica solo si el certificado fue entregado y validado.
- Hoy `monto_solicitado` se calcula antes del dictamen con la tarifa de la convocatoria. En SAH debe calcularse al emitir el dictamen técnico, porque la priorización lo necesita. La convocatoria de SAH no debe exigir una tarifa única.
- Pago: 70 % al firmar el contrato y 30 % tras el informe final y la verificación en campo. Habilita para SAH el informe final, que hoy es solo de CC.
- Comité, nómina y cheque: los actuales.

Detente aquí y entrégame los pasos para probarlo a mano. No sigas con MFS hasta que te diga.

## Etapa 3. MFS, solo estudios técnicos (ETF)
- Formato FO-PB-501-B, propio de MFS. No está en `docs/formatos/`; está en el Drive del equipo como `FO-PB-501BSolicitudUnica2026-3.docx` (id `1Xlin30JGkfDHn1X8mqWMlATNB2xSda0q`). Si no puedes bajarlo, pídemelo. Sus campos mandan sobre los conceptos de la solicitud.
- Monto fijo por modalidad, un apoyo por solicitud, no por hectárea (RO MFS 2026, 7.2):

| # | Modalidad | Superficie | Monto |
|---|---|---|---|
| 1 | Programa de manejo maderable | más de 250 ha | $165,000 |
| 2 | Maderable y no maderable | más de 250 ha | $175,000 |
| 3 | Programa de manejo maderable | más de 95 y hasta 250 ha | $65,000 |
| 4 | Maderable y no maderable | más de 95 y hasta 250 ha | $75,000 |
| 5 | Programa de manejo maderable | más de 7 y hasta 95 ha | $30,000 |
| 6 | Maderable y no maderable | más de 7 y hasta 95 ha | $30,000 |
| 7 | Estudio técnico no maderable | por confirmar | $25,000 |
| 8 | Documento Técnico Unificado | por confirmar | $175,000 |
| 9 | UMA (vida silvestre) | por confirmar | $30,000 |
| 10 | Informe preventivo | por confirmar | $30,000 |

  En otro apartado las RO dicen «más de 10 ha» en lugar de 7: usa 7 y anótalo por confirmar.
- Requisitos: los comunes más el polígono del predio. Conserva visita y polígono (HU-09 y HU-10): las RO 10.1.1 c) piden levantar la poligonal en campo, aunque el backlog los excluya. Anota la diferencia.
- Pago: 70 % al firmar y 30 % al aceptar el entregable: bitácora de autorización del programa de manejo o resolutivo. Sustituye a la verificación en campo como condición del segundo pago.
- El entregable se carga en HU-58 (CA-1: la bitácora queda registrada; CA-2: si no corresponde a la modalidad, el sistema indica el correcto). Lo acepta la Delegación Regional (decisión del equipo; el mockup no lo dice: anótalo como diferencia por confirmar). Usa para ello una pantalla que la Delegación ya tenga; si ninguna sirve, detente y pregunta.
- Puntaje: las RO tienen 17 criterios propios para ETF. Usa la tabla actual y anótalo como pendiente.

## Al cerrar cada etapa
- Cada criterio nuevo lleva su prueba con `HU-XX-CA-N` en el docstring. Corre las pruebas solo en `probosque-sahmfs`.
- Mantén `docs/sah-mfs/README.md` con lo construido, lo provisional, lo no probado a mano y cómo apagarlo.
- Reporta qué hiciste, el resultado real de las pruebas, qué falta confirmar y los pasos para revisarlo en http://localhost:3001. No digas que un flujo funciona si no se recorrió completo.

Empieza por la etapa 0 y detente al terminarla.
````

## Fuentes

- Convocatoria 2026 de PROBOSQUE (tarifas y superficies de SAH) y Reglas de Operación de MFS 2026 (Gaceta del Gobierno, 27 de enero de 2026), en el Drive del equipo.
- `Backlog_PROBOSQUE_v5`: el proceso genérico es la fase 1; las variantes de MFS, SAH y PEG son la fase 3.
