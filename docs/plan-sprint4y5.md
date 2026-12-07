# Plan de construcción · Sprint 4 y Sprint 5 (rama `Sprint4y5`)

> **Para quién:** el agente que lo va a construir (Sonnet) y el equipo que revisa.
> **Qué es:** la especificación cerrada de HU-12 a HU-22 para CC, PS y RHF. Las decisiones están tomadas: no las reabras. Si algo no cuadra con el código, **detente y pregunta** antes de inventar.
> **Corte:** 2026-12-06. Revisó y decidió: Daniel8966, con el análisis del equipo como insumo.
> **Siguiente etapa:** `docs/plan-flujos-completos-3.md` (rama `3ProgramasCompletos`).
>
> **Cambio de planeación (2026-12-07):** esta rama se cierra con el **Sprint 4** (HU-12 a HU-16). El **Sprint 5** (HU-17 a HU-22) se construye en la rama hermana `3ProgramasCompletos`, que sale de la punta de `Sprint4y5`, junto con el pago y el cierre, como un solo camino crítico para completar el ciclo de vida de CC, PS y RHF. La prioridad ya no es entregar por sprints, sino por ciclos de vida completos. Las reglas de HU-17 a HU-22 de este documento (5.2, 6.7 a 6.11, 7 y 8) **siguen vigentes**; el orden, las entregas y lo que cambia (HU-19 pasa a la segunda entrega y la migración queda como `0009_contratos_cumplimiento_apoyos.py`) están en `plan-flujos-completos-3.md`.

## 0. Antes de empezar

1. Lee `CLAUDE.md`, `docs/contribuir.md`, `docs/arquitectura.md`, `docs/api.md`, `docs/base-de-datos.md` y `docs/decisiones.md`.
2. Lee como modelo de estilo `app/servicios/seguimiento/dictamenes.py` (HU-11), `app/modulos/dictamenes/` y `pruebas/test_hu08_a_hu11.py` (fixture `como(...)` y ayudas de `pruebas/ayudas.py`).
3. Trabaja en la rama `Sprint4y5`, que sale de `main` en `8b8f68f` (PR #3 ya fusionado). **No** uses `cambios-2026-11-30`, que es el punto de partida que proponía el análisis del equipo y ya no aplica.
4. Haz commit solo cuando te lo pidan, sin `Co-Authored-By` ni "Generated with Claude Code". No hagas merge. Todo en español.
5. Hay 6 pruebas que ya fallaban antes de esta rama: 4 por la zona horaria y 2 por el entorno de Docker (ver `docs/estado-del-repo.md`). No las arregles aquí, pero **no agregues más**: en pruebas nuevas usa `app.nucleo.tiempo.fecha_hoy()`, nunca `date.today()`.

**Fuentes:** `Backlog_PROBOSQUE_v5.xlsx` (hojas Backlog, Criterios y Sprints) y el análisis del equipo (`PROBOSQUE análisis técnico y funcional HU-12 a HU-16 y HU-28.md`, ahora en `docs/sprint-4/`). Si este plan y el análisis se contradicen, **gana este plan**.

## 1. Alcance

Según la hoja Sprints del backlog v5:

| Sprint | Fechas (backlog) | Historias | Pts |
|---|---|---|---|
| 4 | 2026-12-01 a 12-07 | HU-12 dictamen jurídico · HU-13 puntaje · HU-14 priorización y lista de espera · HU-15 comité · HU-16 publicación de resultados | 34 |
| 5 | 2026-12-08 a 12-14 | HU-17 contrato y revisión jurídica · HU-18 firma · HU-19 CLABE · HU-20 informe final · HU-21 verificación en campo y minuta · HU-22 cálculo de apoyos y ministraciones | 36 |

**Programas:** Capturando Carbono (`capturando_carbono`, CC), Plantaciones Sustentables (`plantaciones_sustentables`, PS) y Restauración Hidrológico-Forestal (`restauracion_hidrologico_forestal`, RHF).

**Fuera de esta rama** (van a `3ProgramasCompletos`): el Sprint 5 completo (HU-17 a HU-22), HU-23 y HU-24 (pago), HU-25 (incumplimientos), HU-26 (cierre), HU-28 (consulta del resultado) y HU-35 (sustitución con la lista de espera). **No hay cita** para presentarse: no existe en el backlog.

**Orden:** el Sprint 4 completo con sus pruebas cierra esta rama. El Sprint 5 sigue en `3ProgramasCompletos` (ver `plan-flujos-completos-3.md`).

## 2. Decisiones (cerradas)

| # | Tema | Decisión | Origen |
|---|---|---|---|
| D1 | Programas | CC, PS y RHF | Backlog (Parametros), equipo |
| D2 | Cita | No se implementa | Equipo |
| D3 | Tabla de puntaje | Una tabla de 100 pts para los tres programas, con la estructura del ETF de Manejo Forestal Sustentable (RO 2026). Los valores son **constantes en el código** del servicio, no una tabla de la base: salen de documentos normativos que cambian poco. En pantalla se rotulan "valores de referencia". | Equipo y usuario |
| D4 | Orden | Puntaje descendente; empate por fecha de registro (`solicitudes.recibida_en`) ascendente; después por folio | RO 8.1.2 |
| D5 | Presupuesto y cupos | La convocatoria tiene `presupuesto_total`, `cupos_maximos` y `tarifa_por_ha` (ficticios). La solicitud tiene `monto_solicitado`. | Equipo |
| D6 | Lista de espera | Lo que no cabe por cupo o por presupuesto pasa **solo** a lista de espera, con motivo, y se **sigue con la siguiente** | Equipo |
| D7 | Dictamen jurídico | Binario: `procedente` o `no_procedente`, con motivo. Rol nuevo `unidad_juridica`. **No procedente** si hay adeudo o sanción con PROBOSQUE (catálogo de incumplidos), litigio o conflicto del predio, o documentos legales sin validez. Una **sanción PROFEPA no descalifica**: solo quita los 15 pts de su criterio, y la pantalla lo aclara (ver 6.4). | Backlog HU-12-CA-2 y usuario |
| D8 | Comité | Lo opera `direccion.general@` como Secretaría Técnica, **con votos**: el acta registra integrantes, quórum y el voto de cada integrante. Los integrantes son registros de demostración **ficticios** (ver 5.3). | Usuario (corrige al equipo) |
| D9 | Publicación | **Tres listados**: aprobados, lista de espera y no procedentes. **Al publicar se elige** cuáles salen. Nombre censurado, sin motivos ni montos. | Usuario (corrige al equipo) |
| D10 | Criterios técnicos | El dictamen técnico (HU-11) agrega casillas: `zona_prioritaria`, `sin_sobreposicion` y `primera_vez`, más `observaciones_viabilidad`. Quedan fijas al emitir y las usa HU-13. | Equipo (decisión 11) |
| D11 | Grupos prioritarios | Se **separa** "Mujeres / pueblos indígenas" en "Mujeres" y "Pueblos y comunidades indígenas" (ver 5.4) | Usuario |
| D12 | Roles nuevos | `unidad_juridica` (R08) y `finanzas` (R09), con usuarios de demostración | Backlog y usuario |
| D13 | Firma | Autógrafa digitalizada: la beneficiaria descarga el contrato liberado, lo firma, sube el PDF y la Delegación lo valida. Plazo de **10 días hábiles** desde la liberación, con el cálculo de `servicios/seguimiento/plazos.py`. | Usuario |
| D14 | HU-11 "no procede" | Al emitir un dictamen técnico `no_procede`, la solicitud pasa a `no_procedente` y no a `dictaminada`. Es un cambio pequeño en `dictamenes.emitir` y no rompe las pruebas actuales. | Revisión del código |
| D15 | Estados | `solicitudes.estado` solo cambia en los hitos (sección 4). Puntaje y propuesta viven en sus propias tablas: no hay estados `puntuada` ni `en_propuesta`. | Revisión (simplifica el análisis) |

## 3. Qué cambia respecto al análisis del equipo

El análisis está bien fundamentado en las RO. Esto es lo que se conserva y lo que se corrige:

| Tema | Análisis del equipo | Este plan | Por qué |
|---|---|---|---|
| Rama base | `cambios-2026-11-30`; PR #3 abierto | `main` (PR #3 ya fusionado) → `Sprint4y5` | Así está el repo hoy |
| Alcance | HU-12 a 16 + HU-28; HU-17 en adelante fuera | HU-12 a HU-22; HU-28 a la etapa siguiente | El Sprint 5 del backlog es HU-17 a 22 |
| Plazo | Una noche (2026-12-07) | Sprint 4 al 12-07, Sprint 5 al 12-14 | Hoja Sprints |
| `dictaminada` = favorable | Lo da por hecho | **Falso en el código**: hoy `dictaminada` incluye `no_procede`. Se corrige con D14. | `dictamenes.py:150` |
| Criterios técnicos | Columnas nuevas en `dictamenes_tecnicos` | Llaves nuevas en el JSON `criterios`, que ya existe; solo `observaciones_viabilidad` puede ir dentro del mismo JSON | Sin migración extra |
| Tabla `criterios_puntaje` | En la base y editable | Constantes en el código | D3 |
| Indígena y vulnerables | Asume que ya se distinguen | El catálogo los junta; se separa | D11 |
| Comité | Sin votos | Con votos e integrantes ficticios | D8 y HU-15-CA-1 del backlog |
| Publicación | Solo aprobadas y lista de espera | Tres listados configurables | D9 y backlog HU-16 |
| PROFEPA | Supuesto por confirmar | Confirmado: solo resta puntos y se avisa en pantalla | D7 |
| Estados | 8 estados nuevos | 3 en el Sprint 4 (`factible`, `aprobada`/`lista_espera`/`no_aprobada`) más los del Sprint 5 | D15 |
| Criterios de aceptación | Propios, CA-1 a CA-9 | CA-1 y CA-2 son los del backlog (los revisó el profesor) y del CA-3 en adelante van los del equipo, ajustados | Trazabilidad con el backlog |
| Usuarios de demostración | Dice que son 6 | Son 7, más los nuevos | `semillas/roles.py` |
| Pruebas base | "91 pasan" | En Docker: 85 pasan y 6 fallan (ya conocidas) | Última corrida |

## 4. Estados de la solicitud

Agrégalos a `ESTADOS` en `app/servicios/solicitudes/servicio.py`. La solicitud no retrocede de estado.

```
recibida ──HU-11 procede──▶ dictaminada ──HU-12 procedente──▶ factible ──HU-15──▶ aprobada | lista_espera | no_aprobada
    └──HU-11 no procede──▶ no_procedente ◀──HU-12 no procedente──┘
aprobada ──HU-18 firma validada──▶ contratada ──HU-21 cumple──▶ verificada
    └──HU-18 plazo vencido──▶ baja           └──HU-21 no cumple──▶ posible_incumplimiento
```

| Estado | Llega con | Quién lo provoca |
|---|---|---|
| `no_procedente` | Dictamen técnico `no_procede` (D14) o jurídico `no_procedente` | Técnico dictaminador / Unidad Jurídica |
| `factible` | Dictamen jurídico `procedente` | Unidad Jurídica |
| `aprobada`, `lista_espera`, `no_aprobada` | Acta del comité emitida | `direccion.general` |
| `contratada` | Delegación valida el contrato firmado | Delegación |
| `baja` | Vence el plazo de firma (la sustitución es HU-35, en la etapa siguiente) | Sistema (proceso de vencidos) |
| `verificada` | Verificación en campo con cumplimiento suficiente; queda **pago solicitado** | Delegación |
| `posible_incumplimiento` | Verificación por debajo del mínimo (HU-25 lo resuelve en la etapa siguiente) | Delegación |

## 5. Modelo de datos

Migraciones: `0008_sprint4_dictamen_priorizacion_comite.py` y `0009_sprint5_contratos_cumplimiento_apoyos.py`. Registra cada modelo nuevo en `app/modelos.py`. El dinero va en `Numeric(14,2)` con `Decimal`, nunca `float`. Las fechas, con `app.nucleo.tiempo`. Una prueba debe correr `alembic upgrade head` desde una base vacía.

### 5.1 Sprint 4 (migración 0008)

**Columnas nuevas**

| Tabla | Columna | Nota |
|---|---|---|
| `publicaciones` | `presupuesto_total Numeric(14,2)`, `cupos_maximos Integer`, `tarifa_por_ha Numeric(14,2)`, todas nulas | Se capturan en HU-03 (formulario de publicación). Una convocatoria sin estos datos no se puede priorizar (409). |
| `solicitudes` | `monto_solicitado Numeric(14,2)`, nula | Se fija al recibir la solicitud (HU-07) con `apoyos.calcular_monto(...)`, ver 6.2. Si es nula al priorizar, se calcula en ese momento. |

Los criterios técnicos (D10) van en `dictamenes_tecnicos.criterios` (JSON), sin migración.

**Tablas nuevas**

| Tabla | Campos | Reglas |
|---|---|---|
| `personas_incumplidas` | `id`, `identificador` (CURP o RFC), `nombre`, `tipo` (`incumplimiento` o `adeudo`), `motivo`, `vigente`, `creado_en` | Catálogo con datos ficticios. Lo consulta HU-12; HU-36 lo mantendrá después. |
| `dictamenes_juridicos` | `id`, `solicitud_id` (único), `estado` (`borrador` o `emitido`), `resultado`, `motivo`, `en_listado_incumplidos`, `tiene_adeudo`, `litigio_predio`, `documentos_sin_validez`, `sancion_profepa`, `observaciones`, `elaborado_por_id`, `emitido_en`, `archivo_id` | Inmutable al emitir |
| `puntajes` | `id`, `solicitud_id` (único), `total`, `detalle` (JSON: criterio, puntos, máximo y dato de origen), `calculado_en`, `calculado_por_id`, `congelado` | Uno vigente por solicitud |
| `priorizaciones` | `id`, `publicacion_id` (único), `estado` (`propuesta`, `enviada_comite` o `cerrada`), `presupuesto_total`, `cupos_maximos` (copias), `generada_por_id`, `generada_en`, `enviada_en` | Una por convocatoria; se reemplaza al regenerar |
| `priorizacion_items` | `id`, `priorizacion_id`, `solicitud_id`, `posicion`, `puntaje`, `monto`, `resultado_propuesto` (`asignada` o `lista_espera`), `motivo` (`cupo_agotado`, `presupuesto_insuficiente` o vacío), `orden_lista_espera`, `presupuesto_restante` | |
| `integrantes_comite` | `id`, `nombre`, `cargo`, `activo`, `ficticio` (bool) | Sembrados (5 ficticios) |
| `actas_comite` | `id`, `priorizacion_id` (único), `numero_acuerdo`, `fecha_sesion`, `estado` (`borrador` o `emitida`), `quorum_requerido`, `emitida_por_id`, `emitida_en`, `archivo_id` | Inmutable al emitir |
| `votos_comite` | `acta_id`, `integrante_id` (llave compuesta), `presente` (bool), `voto` (`a_favor`, `en_contra`, `abstencion` o nulo si no estuvo) | |
| `acuerdos_comite` | `id`, `acta_id`, `solicitud_id`, `decision` (`aprobada`, `lista_espera` o `no_aprobada`), `motivo`, `modifica_propuesta` (bool), `orden_lista_espera`, `monto_aprobado` | Uno por solicitud |
| `resultados_publicados` | `id`, `publicacion_id` (único), `acta_id`, `listados` (JSON con los incluidos), `fecha_emision`, `publicado_por_id`, `publicado_en`, `archivo_id` | Una sola vez por convocatoria |
| `resultados_items` | `id`, `resultado_id`, `listado` (`aprobados`, `lista_espera` o `no_procedentes`), `folio`, `programa`, `nombre_censurado`, `fecha_solicitud`, `estado`, `orden_lista_espera` | Foto al publicar. **Nunca** guarda el nombre completo. |

### 5.2 Sprint 5 (migración 0009, en la rama `3ProgramasCompletos`)

| Tabla | Campos | Reglas |
|---|---|---|
| `contratos` | `id`, `solicitud_id` (único), `tipo` (`contrato`, `convenio` o `adenda`; para estos tres programas, `contrato`), `estado` (`borrador`, `en_revision`, `observado`, `liberado`, `firma_cargada`, `firmado` o `vencido`), `superficie_ha`, `actividades` (texto), `monto_total`, `observaciones_juridico`, `liberado_en`, `fecha_limite_firma`, `archivo_id` (PDF generado), `archivo_firmado_id`, `motivo_rechazo_firma`, `firmado_en`, `fecha_fin` | `fecha_fin` = firma + `MESES_VIGENCIA` (constante ficticia: 6) |
| `cuentas_bancarias` | `id`, `solicitud_id` (único), `clabe` (18), `banco`, `titular`, `cobeneficiario` (opcional, para núcleos), `registrada_en` | Las respuestas muestran la CLABE enmascarada (`**************1234`) |
| `informes_finales` | `id`, `solicitud_id` (único), `archivo_id`, `evidencias` (JSON con ids de archivo), `entregado_en`, `extemporaneo` (bool) | Solo CC (backlog: HU-20 es de CC) |
| `verificaciones_cumplimiento` | `id`, `solicitud_id`, `porcentaje_cumplimiento`, `observaciones`, `evidencias` (JSON), `cumple` (bool), `minuta_archivo_id`, `pago_solicitado_en`, `verificada_por_id`, `verificada_en` | La minuta es un PDF en el expediente |
| `calculos_apoyo` | `id`, `solicitud_id` (único), `superficie_considerada_ha`, `tope_aplicado` (bool), `monto_total`, `calculado_por_id`, `calculado_en` | |
| `ministraciones` | `id`, `calculo_id`, `numero`, `porcentaje`, `monto`, `condicion` (`firma_contrato` o `verificacion`), `estado` (`programada`; los demás estados los define HU-24) | |

### 5.3 Semillas (idempotentes, todo marcado como ficticio)

- **Roles:** `unidad_juridica` ("Unidad Jurídica") y `finanzas` ("Dirección de Administración y Finanzas"), con sus permisos (sección 8). Usuarios `unidad.juridica@probosque.test` y `finanzas@probosque.test`, con la misma contraseña que los demás.
- **Convocatorias:** agrega una convocatoria vigente de **RHF**. Las de CC, PS y RHF llevan presupuesto, cupos y tarifa ficticios, por ejemplo CC $1,000,000, 3 cupos y $8,000/ha. Elige valores que en la demo produzcan lista de espera por cupo **y** por presupuesto. La de SAH (concluida) se queda como histórica.
- **Integrantes del comité:** 5 registros ficticios, como "Integrante de prueba 1 (ficticio)" con cargo "Vocal". Documenta en `docs/sprint-4/hu-15.md` que en la operación real votan personas reales del Comité de Admisión y Seguimiento (R10) y que aquí la Secretaría Técnica (`direccion.general`) captura sus votos.
- **Personas incumplidas:** 3 o 4 registros con CURP ficticias. Una de ellas debe coincidir con un solicitante de demo para ver el caso "no procedente".
- **Solicitantes de demo:** agrega `solicitante2@` a `solicitante6@probosque.test` (ficticios) para tener varias solicitudes por convocatoria.
- **Escenario de demostración** (`app/semillas/flujo_demo.py`): recorre los **servicios** (no inserts directos) hasta dejar, en cada programa, solicitudes en cada etapa: factible, aprobada, lista de espera por cupo, lista de espera por presupuesto, no procedente jurídico y no aprobada; en el Sprint 5, además, contratada, verificada y posible incumplimiento. Solo corre con las semillas de demo, nunca en pruebas.

### 5.4 Separar el grupo "Mujeres / pueblos indígenas" (D11)

- En `servicios/requisitos/servicio.py` (`GRUPOS`) y en el paso del asistente `frontend/src/app/solicitudes/[id]/paso/[numero]/page.tsx`, la opción se cambia por dos: **"Mujeres"** y **"Pueblos y comunidades indígenas"**. Mantén el orden y "Ninguno" como excluyente.
- En la migración 0008, crea los dos registros en `grupos_prioritarios`. Los vínculos de `solicitud_grupos` al grupo viejo se copian a **ambos**, porque no hay forma de saber cuál era; después se borra el grupo viejo. Actualiza también los nombres dentro de `solicitudes.datos_501["grupos"]`. Anota en `docs/decisiones.md` que esto solo afecta datos de desarrollo.
- Revisa que las pruebas de HU-04 que usen el nombre viejo se actualicen.

## 6. Reglas de negocio

### 6.1 Puntaje (HU-13), constantes en `servicios/priorizacion/puntaje.py`

| Clave | Criterio | Pts | Origen |
|---|---|---|---|
| `superficie` | Hectáreas totales declaradas: <1 → 5; 1 a <5 → 10; 5 a <20 → 15; ≥20 → 20 | 20 | Automático |
| `zona_prioritaria` | Alto potencial, parte alta de cuenca u origen de manantial | 25 | Dictamen técnico |
| `sin_sobreposicion` | Sin sobreposición con otros apoyos | 15 | Dictamen técnico |
| `sin_sancion_profepa` | Sin sanción PROFEPA | 15 | Dictamen jurídico (`not sancion_profepa`) |
| `comunidad_indigena` | Grupo "Pueblos y comunidades indígenas" | 10 | Automático |
| `grupo_vulnerable` | Cualquier otro grupo distinto de "Ninguno" (incluye "Mujeres") | 10 | Automático |
| `primera_vez` | Sin apoyo previo | 5 | Dictamen técnico |
| | **Total** | **100** | |

- Cada criterio da todos sus puntos o ninguno, salvo superficie. Sin evidencia, 0 (HU-13-CA-2).
- Solo se calcula para solicitudes `factible`. Es determinista y se puede recalcular mientras la priorización de su convocatoria no esté `enviada_comite`; al enviarla, `congelado = True`.
- El cálculo se dispara al emitir el dictamen jurídico procedente y también a mano desde la pantalla de priorización.

### 6.2 Monto (compartido con HU-22)

`servicios/apoyos/calculo.py` expone **una sola** función `calcular_monto(superficie_ha, programa_clave, tarifa_por_ha) -> (monto, superficie_considerada, tope_aplicado)`. La usan HU-07/HU-14 (`monto_solicitado`) y HU-22. Topes de superficie como constantes: CC 200 ha (según las RO); PS y RHF 50 ha (ficticio, por confirmar). La superficie total es la suma de `superficies_solicitud.hectareas` de la solicitud (ojo: los conceptos de "preservación" y "mantenimiento" de años previos de RHF y PS son antecedentes, no superficie nueva; confirma con el código de HU-04 cuáles conceptos suman y anótalo en `decisiones.md`). Redondeo a 2 decimales con `ROUND_HALF_UP`.

### 6.3 Priorización y asignación (HU-14)

```text
orden = factibles con puntaje de la convocatoria, ordenadas por (puntaje DESC, recibida_en ASC, folio ASC)
cupos = cupos_maximos; restante = presupuesto_total; espera = 0
para cada s en orden:
    si cupos == 0:            lista_espera, motivo = cupo_agotado
    si no, si s.monto > restante: lista_espera, motivo = presupuesto_insuficiente   # se sigue con la siguiente
    si no:                    asignada; cupos -= 1; restante -= s.monto
    si es lista_espera: espera += 1; orden_lista_espera = espera
    guardar posicion, puntaje, monto, resultado, motivo y presupuesto_restante (después de la fila)
```

Ejemplo obligatorio de prueba ($1,000,000, 3 cupos): A 90/$400k asignada ($600k); B 85/$700k espera #1, presupuesto; C 80/$300k asignada ($300k); D 70/$200k asignada ($100k, último cupo); E 60/$50k espera #2, cupo. Casos límite con prueba: empate de puntaje (gana `recibida_en` más antigua), cupos 0, presupuesto 0, sin factibles (409 con mensaje), monto 0, y una sola solicitud que excede todo el presupuesto. La pantalla explica el "se sigue con la siguiente" con las columnas de motivo y presupuesto restante.

### 6.4 Dictamen jurídico (HU-12)

- La bandeja muestra solo solicitudes `dictaminada` (que, con D14, ya equivale a técnico favorable).
- Al abrirlo, el sistema **marca de oficio** `en_listado_incumplidos` y `tiene_adeudo` si la CURP o RFC de la solicitud está vigente en `personas_incumplidas`. El jurista puede corregir la marca con motivo.
- Es `no_procedente` si cualquiera de estos es verdadero: `en_listado_incumplidos`, `tiene_adeudo`, `litigio_predio` o `documentos_sin_validez`. Entonces el motivo es obligatorio y el sistema **no deja** emitir `procedente`. Es la misma lógica que `recibe_otro_pago_ambiental` en HU-11.
- `sancion_profepa` **no** cambia el resultado. Junto a esa casilla va este texto breve, que también sale en la notificación y en el PDF: *"Una sanción PROFEPA no impide participar: la solicitud sigue en el proceso con 15 puntos menos en la priorización."*

### 6.5 Comité (HU-15)

- Parte de la propuesta `enviada_comite`. Por cada solicitud se registra un acuerdo: mantener lo propuesto, mover entre asignada y lista de espera, o `no_aprobada`. Todo cambio frente a la propuesta exige motivo y marca `modifica_propuesta`.
- Antes de emitir, el sistema valida que: las aprobadas no superen cupos ni presupuesto; ninguna solicitud aprobada carezca de dictamen jurídico `procedente` (HU-15-CA-2); haya **quórum** (presentes > la mitad de los integrantes activos); y los votos `a_favor` superen los `en_contra`. Si algo falla, responde 422 con la lista de campos.
- Al emitir el acta se generan el PDF (número de acuerdo, fecha de sesión, integrantes, votos, listados), se agrega al expediente de cada solicitud afectada, las solicitudes cambian de estado, la priorización pasa a `cerrada` y se notifica a cada solicitante.

### 6.6 Publicación (HU-16)

- Solo con un acta emitida; una vez por convocatoria; no se edita.
- El cuerpo trae `listados`: cualquier combinación de `aprobados`, `lista_espera` y `no_procedentes`, con al menos uno. Por omisión, los tres.
- `no_procedentes` abarca las solicitudes con folio de esa convocatoria en estado `no_procedente` (técnico o jurídico) o `no_aprobada`. Se publica solo el estado, **sin motivo**.
- Columnas públicas: folio, programa, nombre censurado, fecha de solicitud, estado y lugar en lista de espera, más una sola fecha de emisión para todo el listado. No van CURP, domicilio, correo, teléfono ni montos.
- **Nombre censurado:** de cada palabra se conserva la primera y la última letra, con `***` en medio; una palabra de 2 letras o menos conserva solo la primera ("María López" → `M***a L***z`). El nombre de origen es el mismo que usa el acuse (`nombre_beneficiario` de `_nombre_completo_502`); para personas morales o núcleos, la razón social o el nombre del núcleo. Verifica en el código de qué campo sale.
- El endpoint público lee **solo** `resultados_items` y filtra en la consulta. Sigue el patrón de `modulos/convocatorias/rutas_publicas.py`.

### 6.7 Contrato y firma (HU-17 y HU-18)

- La Dirección genera el contrato de una solicitud `aprobada`. Se llena con la superficie, las actividades (texto que captura la Dirección) y el monto aprobado (`acuerdos_comite.monto_aprobado`). La plantilla de texto por programa es constante y ficticia. El PDF se genera con `servicios/solicitudes/pdf.construir_pdf`.
- `borrador → en_revision` (lo envía la Dirección) → la Unidad Jurídica lo `libera` u `observa`, con observaciones obligatorias. `observado` vuelve a ser editable y se reenvía (HU-17-CA-2).
- Al liberar: `fecha_limite_firma = sumar_dias_habiles(hoy, 10, inhabiles)`, y se notifica a la beneficiaria.
- La beneficiaria (solicitante dueña) descarga el contrato y sube el firmado en PDF → `firma_cargada`. La Delegación lo valida: si lo acepta, queda `firmado`, la solicitud pasa a `contratada` y se fija `fecha_fin`; si lo rechaza, exige motivo y vuelve a `liberado` mientras siga en plazo.
- Hay un endpoint para procesar vencidos, como en HU-08: los contratos `liberado` o `firma_cargada` con plazo vencido pasan a `vencido` y la solicitud a `baja` (HU-18-CA-2). La sustitución es HU-35.

### 6.8 CLABE (HU-19)

- Solo con el contrato `firmado` (HU-19-CA-1). Exactamente 18 dígitos y **dígito verificador válido** (pesos 3, 7, 1). Banco y titular obligatorios; cobeneficiario opcional. La dueña la puede corregir mientras no exista un pago (HU-24, que se hará después).

### 6.9 Informe final (HU-20, solo CC)

- Lo entrega la beneficiaria de CC con el contrato `firmado`: el PDF del informe (FO-PB-509-A) y al menos una evidencia. Si se entrega después de `contratos.fecha_fin`, se **acepta** pero queda `extemporaneo = True` (HU-20-CA-2). Se agrega al expediente.
- En PS y RHF no hay informe, y HU-21 no lo exige.

### 6.10 Verificación en campo (HU-21)

- La Delegación verifica una solicitud `contratada`. En CC, solo si ya hay informe final.
- Mínimos como constantes (por confirmar con el área): RHF 70 %; PS 100 % de la superficie plantada; CC 70 % (ficticio).
- Si cumple: se emite la minuta PDF al expediente, `pago_solicitado_en = ahora`, la solicitud pasa a `verificada` y se notifica a la Dirección y a Finanzas (HU-21-CA-1). La solicitud de pago formal es HU-23.
- Si no cumple: también se emite la minuta, **no** se solicita pago, la solicitud pasa a `posible_incumplimiento` y se notifica a la Unidad Jurídica (HU-21-CA-2).

### 6.11 Apoyos y ministraciones (HU-22)

- Finanzas calcula sobre una solicitud `contratada` (HU-22-CA-1), con `calcular_monto` (6.2). Si la superficie supera el tope, usa el tope y marca `tope_aplicado` (HU-22-CA-2).
- Calendario (constantes, por confirmar): **CC**, hasta 5 ha, una ministración del 100 % con condición `verificacion`; más de 5 ha, 70 % al firmar y 30 % tras la verificación. **PS y RHF**, 70 % al firmar y 30 % tras la verificación.
- Recalculable hasta que exista un pago (etapa siguiente).

## 7. Criterios de aceptación por historia

CA-1 y CA-2 son textuales del backlog (hoja Criterios). Del CA-3 en adelante salen del análisis del equipo, ajustados a este plan. Cada uno lleva una prueba con `HU-XX-CA-N` en el docstring.

**HU-12 · Dictamen jurídico (5)**
- CA-1. Documentación legal completa y sin impedimentos → queda favorable (`procedente`) con fundamento.
- CA-2. La persona tiene adeudo o sanción con PROBOSQUE → queda no favorable con el motivo.
- CA-3. La bandeja solo muestra solicitudes `dictaminada`.
- CA-4. Se guarda como borrador hasta emitirlo; el emitido no se edita (409).
- CA-5. La marca de incumplidos se precarga desde el catálogo.
- CA-6. Una sanción PROFEPA no cambia el resultado y la respuesta incluye la aclaración.
- CA-7. Al emitir: PDF al expediente, bitácora, estado `factible` o `no_procedente` y notificación con el motivo.
- CA-8. Solo `unidad_juridica` emite; los demás reciben 403.

**HU-13 · Puntaje (8)**
- CA-1. Con dictamen técnico favorable, el sistema suma los criterios y muestra el desglose.
- CA-2. Un criterio sin evidencia no suma puntos.
- CA-3. El total no pasa de 100 y cada tramo de superficie da lo correcto.
- CA-4. No calcula si la solicitud no está `factible` (409).
- CA-5. Los mismos datos dan el mismo resultado; se congela al enviar la propuesta.
- CA-6. La respuesta y la pantalla indican "valores de referencia".

**HU-14 · Priorización y lista de espera (8)**
- CA-1. Con factibles con puntaje y presupuesto, asigna por orden de puntaje hasta agotar el presupuesto.
- CA-2. Con el presupuesto agotado, las restantes pasan a lista de espera.
- CA-3. Desempata por fecha de registro.
- CA-4. Corta también por cupos y registra motivo y orden de espera.
- CA-5. Cada fila trae el presupuesto restante; la suma asignada nunca supera el presupuesto ni los cupos.
- CA-6. Se puede regenerar hasta enviarla al comité; después, 409.
- CA-7. Solo la Dirección (`direccion_general` o `direccion_restauracion`) la genera y la envía.

**HU-15 · Comité (8)**
- CA-1. Con dictámenes y asignación, cuando el comité aprueba el listado, queda registrado el acuerdo con fecha y votos.
- CA-2. Una solicitud sin dictamen jurídico favorable no se puede aprobar.
- CA-3. Todo cambio frente a la propuesta exige motivo.
- CA-4. No se emite si se exceden cupos o presupuesto, si falta quórum o si los votos a favor no superan a los en contra.
- CA-5. El acta emitida es inmutable, con número y fecha; el PDF va al expediente de cada solicitud.
- CA-6. Solo `direccion_general` la ejecuta.

**HU-16 · Publicación (5)**
- CA-1. Con listados autorizados por el comité, al publicarlos aparecen en el portal con fecha de publicación.
- CA-2. Sin autorización (sin acta emitida), el sistema lo impide.
- CA-3. Solo salen los listados elegidos al publicar.
- CA-4. Ninguna respuesta pública contiene el nombre completo, CURP ni montos; el nombre va censurado.
- CA-5. Se publica una sola vez y no se edita.
- CA-6. Se consulta sin sesión y se descarga en PDF.

**HU-17 · Contrato (8)**
- CA-1. Con la solicitud aprobada, el contrato se llena con superficie, actividades y montos aprobados.
- CA-2. Si Jurídica observa el contrato, regresa a ajuste y no se libera para firma.
- CA-3. Solo la Dirección elabora y solo `unidad_juridica` libera u observa.

**HU-18 · Firma (5)**
- CA-1. Con el contrato liberado por Jurídica, si se firma dentro del plazo queda firmado y habilita los pagos (la solicitud pasa a `contratada`).
- CA-2. Si se agota el plazo sin firma, el sistema marca la baja.
- CA-3. El plazo cuenta 10 días hábiles con el calendario de inhábiles.
- CA-4. Solo la dueña sube el archivo y solo la Delegación lo valida; un rechazo exige motivo.

**HU-19 · CLABE (2)**
- CA-1. Con el contrato firmado, una CLABE válida queda asociada al expediente.
- CA-2. Una CLABE que no tiene 18 dígitos se rechaza (también si falla el dígito verificador).
- CA-3. La respuesta muestra la CLABE enmascarada.

**HU-20 · Informe final (5)**
- CA-1. Con el contrato vigente, el informe con evidencias entregado antes de la fecha queda recibido para verificación.
- CA-2. Si se entrega después del último día del contrato, queda marcado como extemporáneo.
- CA-3. Solo aplica a CC.

**HU-21 · Verificación (8)**
- CA-1. Si la persona beneficiaria cumple, se emite la minuta y se solicita el pago.
- CA-2. Si el cumplimiento es menor al mínimo, no se solicita pago y se abre posible incumplimiento.
- CA-3. Los mínimos son por programa (RHF 70 %, PS 100 %, CC 70 %).

**HU-22 · Apoyos (8)**
- CA-1. Con el contrato firmado, el sistema muestra el monto total y su calendario de ministraciones.
- CA-2. Si la superficie supera el tope del programa, se limita al tope.
- CA-3. Las reglas de CC (hasta 5 ha, 100 %; más de 5 ha, 70/30) y de PS y RHF (70/30) dan los montos esperados con `Decimal`.
- CA-4. Solo `finanzas` calcula.

## 8. Roles, permisos, API y pantallas

### 8.1 Permisos nuevos (decláralos en la `DefinicionModulo` de cada módulo y asígnalos en `semillas/roles.py`)

| Permiso | Roles |
|---|---|
| `juridico.dictaminar` | `unidad_juridica` |
| `juridico.ver` | `unidad_juridica`, `direccion_general`, `direccion_restauracion` |
| `priorizacion.gestionar` | `direccion_general`, `direccion_restauracion` |
| `priorizacion.ver` | los anteriores y `unidad_juridica` |
| `comite.aprobar` | `direccion_general` |
| `resultados.publicar` | `direccion_general`, `direccion_restauracion` |
| `contratos.elaborar` | `direccion_general`, `direccion_restauracion` |
| `contratos.revisar` | `unidad_juridica` |
| `contratos.validar_firma`, `cumplimiento.verificar` | `delegacion_regional` (con el alcance por región de HU-01) |
| `apoyos.calcular` | `finanzas` |
| (existente) `solicitudes.gestionar_propias` | `solicitante`: firma, CLABE e informe de sus propias solicitudes |

Actualiza `README.md` (tabla de usuarios), `docs/sprint-1/hu-01.md` y regenera `docs/matriz-de-roles.xlsx` con `python scripts/generar_matriz_roles.py`.

### 8.2 Servicios y módulos

Servicios nuevos (cada uno con `modelos.py` y `servicio.py` o archivos por tema): `servicios/juridico`, `servicios/priorizacion` (`puntaje.py`, `asignacion.py`), `servicios/comite`, `servicios/resultados` (incluye `censurar_nombre`), `servicios/contratos` (contrato, firma y CLABE), `servicios/cumplimiento` (informe y verificación) y `servicios/apoyos` (`calculo.py`, ministraciones). Los servicios sí pueden importarse entre sí.

Módulos nuevos, cada uno con `rutas.py`, `esquemas.py` y `definicion.py`, registrados en `app/modulos/__init__.py`: `juridico`, `priorizacion`, `comite`, `resultados` (internas y públicas), `contratos`, `cumplimiento` y `apoyos`. **Un módulo nunca importa a otro**; `test_arquitectura.py` debe pasar. Las notificaciones usan `servicios/seguimiento/correo.enviar(...)`, la bandeja de HU-08.

### 8.3 API (ajusta prefijos al estilo de `docs/api.md`)

| Ruta | HU |
|---|---|
| `GET /api/juridico/pendientes` · `GET\|PUT /api/juridico/solicitudes/{id}` (contexto y borrador) · `POST .../emitir` · `GET .../archivo` | 12 |
| `POST\|GET /api/priorizacion/solicitudes/{id}/puntaje` | 13 |
| `GET /api/priorizacion/convocatorias` · `POST\|GET /api/priorizacion/convocatorias/{id}/propuesta` · `POST .../propuesta/enviar` | 14 |
| `GET /api/comite/convocatorias/{id}` · `PUT .../acuerdos` · `PUT .../votos` · `POST .../acta/emitir` · `GET .../acta/archivo` | 15 |
| `POST /api/resultados/convocatorias/{id}/publicar` · `GET /api/publico/resultados` · `GET /api/publico/resultados/{convocatoria_id}` · `GET .../pdf` | 16 |
| `GET /api/contratos` · `POST /api/contratos/solicitudes/{id}` · `PUT /api/contratos/{id}` · `POST /api/contratos/{id}/enviar` · `POST .../liberar` · `POST .../observar` · `GET .../archivo` | 17 |
| `POST /api/contratos/{id}/firmado` (dueña) · `POST .../validar-firma` (Delegación) · `POST /api/contratos/vencidos/procesar` | 18 |
| `PUT\|GET /api/solicitudes/{id}/cuenta-bancaria` | 19 |
| `POST\|GET /api/solicitudes/{id}/informe-final` | 20 |
| `GET /api/cumplimiento/pendientes` · `POST /api/cumplimiento/solicitudes/{id}/verificacion` · `GET .../minuta` | 21 |
| `GET /api/apoyos/pendientes` · `POST\|GET /api/apoyos/solicitudes/{id}` | 22 |

Errores en el formato del proyecto: 409 para un estado que no corresponde, 403 para un rol sin permiso, 422 para validación, y una solicitud ajena se trata igual que en HU-04.

### 8.4 Pantallas (rutas cortas: hay un límite de 7 niveles al subir por la web de GitHub)

| Ruta | Rol |
|---|---|
| `/juridico`, `/juridico/[id]` | Unidad Jurídica (con el aviso PROFEPA) |
| `/dictamenes/[id]` (existente) | Técnico: casillas D10 |
| `/admin/publicaciones/...` (existente) | Dirección: presupuesto, cupos y tarifa |
| `/priorizacion`, `/priorizacion/[id]` | Dirección: puntajes con desglose y propuesta con presupuesto restante; rótulo "valores de referencia" |
| `/comite`, `/comite/[id]` | `direccion.general`: acuerdos, motivos, asistencia y votos, emisión |
| `/resultados`, `/resultados/[id]` | Público, sin sesión; casillas de listados al publicar (vista de Dirección) |
| `/contratos`, `/contratos/[id]` | Dirección, Jurídica y Delegación, según el rol |
| `/solicitudes/[id]/contrato` | Solicitante: descarga, carga del firmado y CLABE |
| `/solicitudes/[id]/informe` | Solicitante de CC |
| `/verificaciones`, `/verificaciones/[id]` | Delegación |
| `/apoyos`, `/apoyos/[id]` | Finanzas |

Cada pantalla nueva entra al menú con `OpcionMenu(permiso=...)` en su `definicion.py`.

## 9. Pruebas

### 9.1 Pruebas de flujo con varios roles (obligatorias)

Cada historia que pasa por más de un rol se prueba **encadenando sesiones** con el fixture `como("usuario")`, sin atajos en la base. Crea ayudas reutilizables en `pruebas/ayudas.py`, por ejemplo `hasta_dictaminada(...)`, `hasta_factible(...)`, `hasta_acta(...)` y `hasta_contratada(...)`, encima de las que ya existen (`borrador`, `completar`, `enviar`, `revisar_todo`).

| Paso | Usuario (`como`) |
|---|---|
| Publicar convocatoria con presupuesto, cupos y tarifa | `direccion.general` |
| Solicitud, documentos y envío | `solicitante`, `solicitante2`… |
| Revisión y folio | `delegacion.toluca` |
| Programar visita | `coordinador.tecnico` |
| Diagnóstico y polígono | `tecnico.campo` |
| Dictamen técnico (con casillas D10) | `tecnico.dictaminador` |
| Dictamen jurídico | `unidad.juridica` |
| Puntaje, propuesta y envío al comité | `direccion.restauracion` (o `direccion.general`) |
| Acuerdos, votos de los integrantes ficticios y acta | `direccion.general` |
| Publicación | `direccion.general` |
| Contrato | `direccion.restauracion` → `unidad.juridica` (observa y luego libera) |
| Firma y CLABE | `solicitante` (carga) → `delegacion.toluca` (valida) |
| Informe final (CC) | `solicitante` |
| Verificación y minuta | `delegacion.toluca` |
| Cálculo de apoyo | `finanzas` |

- **Una prueba de punta a punta por programa** (`pruebas/test_flujo_sprint4y5.py`): CC, PS y RHF recorren la tabla anterior completa.
- En cada paso, un rol equivocado recibe 403 (al menos uno por historia).

### 9.2 Pruebas unitarias y de reglas

Puntaje (cada criterio, los tramos y el máximo de 100); algoritmo de 6.3 con el ejemplo y todos sus casos límite; censura de nombres; dígito verificador de la CLABE; `calcular_monto` y las ministraciones; inmutabilidad de dictamen jurídico, acta, publicación y puntaje congelado; privacidad: el nombre completo nunca aparece en el JSON ni en el PDF públicos, y un listado no elegido no sale; migración desde una base vacía y semillas corridas dos veces sin duplicar.

### 9.3 Terminado

- `docker compose exec backend pytest -q`: todas las pruebas nuevas pasan y las fallas siguen siendo solo las 6 ya conocidas.
- `docker compose exec frontend npm run tipos` y `next build` sin errores.
- Los 9 usuarios por rol (los 7 actuales, `unidad.juridica` y `finanzas`) y los solicitantes de demo inician sesión.
- Documentación: `docs/sprint-4/hu-12.md` a `hu-16.md` y `docs/sprint-5/hu-17.md` a `hu-22.md`, `docs/api.md`, `docs/base-de-datos.md`, `docs/decisiones.md` (D1 a D15), la matriz de roles, el `README.md` y el `docs/estado-del-repo.md`.
- Un guion de demostración de 5 a 8 minutos (`docs/guion-demo-sprint4y5.md`) que recorra un programa y muestre la lista de espera por presupuesto.

## 10. Riesgos y lo que sigue por confirmar

| Tema | Qué hacer |
|---|---|
| 70 pts frente a una velocidad de 13 por sprint | Terminar el Sprint 4 antes de empezar el 5. Si no alcanza, recortar en este orden: PDFs de acta y listado (queda la pantalla), PDF de la minuta y CLABE (HU-19). **Nunca** la prueba de punta a punta. |
| Superficie mínima de RHF: 0.25 ha en `poligonos.MINIMOS_HA` y 0.5 ha según el análisis de las RO | **No la cambies**; anótalo en `decisiones.md` como pendiente con el área |
| Mínimos de cumplimiento, topes de PS y RHF, ministraciones de PS y RHF, vigencia del contrato | Constantes con el comentario "por confirmar"; documentadas en `decisiones.md` |
| La regla "una persona por núcleo" de HU-13 en el backlog | Fuera de alcance; se anota como pendiente |
| Puntos tomados como oficiales | Rótulo "valores de referencia" en pantalla y en la documentación |
| Datos personales en la demo | Todo ficticio y marcado así |
