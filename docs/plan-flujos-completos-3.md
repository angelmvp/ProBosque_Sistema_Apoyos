# Plan de construcción · 3 programas completos (rama `3ProgramasCompletos`)

> **Para quién:** el agente que lo va a construir y el equipo.
> **Qué es:** el **camino crítico** para que cada solicitud de Capturando Carbono (CC), Plantaciones Sustentables (PS) y Restauración Hidrológico-Forestal (RHF) recorra su **ciclo de vida completo**, de la convocatoria al cierre. Junta el Sprint 5 del backlog (HU-17 a HU-22) con la etapa de pago y cierre (HU-23 a HU-26, HU-28 y HU-35).
> **Prioridad:** ya **no** se entrega por sprints, sino por ciclos de vida: la meta es presentar pronto **al menos 3 ciclos de vida completos** (CC, PS y RHF), más masa forestal.
> **Reglas generales:** las del `docs/plan-sprint4y5.md` (estilo, decisiones D1 a D15, pruebas con varios roles). Las reglas de HU-17 a HU-22 siguen en ese plan (secciones 5.2, 6.7 a 6.11 y 7); aquí se ordenan y se completan.
> **Corte:** 2026-12-07. Decidió: Daniel8966.

## 0. Por qué cambió el plan

El plan anterior ponía el Sprint 5 completo como requisito y dejaba el pago y el cierre para después. Al revisarlo se vio que **el Sprint 5 es la mitad del flujo**: sin contrato (HU-17), firma (HU-18), verificación (HU-21) y ministraciones (HU-22) no hay nada que pagar (HU-23 y HU-24) ni nada que cerrar (HU-26). Por eso no se puede posponer: se junta con la etapa de pago y cierre en un solo camino, y se construye siguiendo los estados de la solicitud.

Lo que sí se pospone son las historias que **no** están en el camino hacia `concluida`: HU-19 (CLABE), HU-25 (incumplimientos), HU-28 (consulta) y HU-35 (sustitución). Pasan a la segunda entrega.

**Cómo se presenta:** como "ciclo de vida completo de la solicitud en CC, PS y RHF". Las historias que hacen distinto a cada programa (PTRFI de RHF, monitoreo de carbono de CC, vale de planta) siguen documentadas en la sección 7 y **no** entran aquí.

## 1. Rama y orden de entregas

1. **Rama nueva `3ProgramasCompletos`**, hermana de `Sprint4y5`. Sale de la **punta de `Sprint4y5`**, con el Sprint 4 (HU-12 a HU-16) terminado, **aunque el Sprint 5 no esté hecho**: el Sprint 5 se construye en esta rama nueva.
2. `Sprint4y5` se cierra con el Sprint 4 y se entrega por PR a `main`. El trabajo pendiente de HU-16 tiene que estar en un commit antes de crear la rama nueva (cuando se pida).
3. El PR de `3ProgramasCompletos` se abre cuando `Sprint4y5` ya esté en `main`.
4. La rama `flujosCompletos3` del plan anterior **ya no se crea**: la sustituye esta.
5. Migraciones a partir de `0009`: `0009_contratos_cumplimiento_apoyos.py` (lo que el plan anterior llamaba "Sprint 5", sección 5.2) y `0010_pagos_incidencias_cierre.py`.
6. Mismas reglas: sin commit ni push hasta que lo pidan, sin coautoría de Claude, sin merge y todo en español.

| Entrega | Historias | Pts | Resultado |
|---|---|---|---|
| **1 · Camino feliz** | HU-17, 18, 22, 23, 24, 20 (solo CC), 21 y 26 | 49 | Una solicitud de cada programa llega a `concluida`; pago por **cheque** |
| **2 · Caminos alternos** | HU-25, 35, 19 y 28 | 17 | Baja con sustitución, pago por depósito con CLABE y consulta del resultado |
| | **Total** | **66** | |

**Relación con el backlog:** HU-17 a 22 son del Sprint 5 y HU-23 a 26 y 28 del Sprint 6 de la hoja Sprints; HU-35 es posterior. La trazabilidad se lleva por HU y por criterio de aceptación (`HU-XX-CA-N`), no por número de sprint.

## 2. Ciclo de vida de la solicitud por programa

### 2.1 Tramo común (ya construido: HU-01 a HU-16)

| # | Etapa | HU | Rol | Estado al terminar |
|---|---|---|---|---|
| 1 | Publicar la convocatoria con presupuesto, cupos y tarifa | HU-03 | `direccion_general` | (convocatoria vigente) |
| 2 | Consultar convocatorias en el portal | HU-02 | Público | — |
| 3 | Llenar la solicitud (FO-PB-501A y 502) | HU-04 | `solicitante` | `borrador` |
| 4 | Cargar documentos de identidad | HU-05 | `solicitante` | `borrador` |
| 5 | Propiedad, requisitos y envío con acuse | HU-06 | `solicitante` | `enviada` |
| 6 | Recepción regional, folio y acuse | HU-07 | `delegacion_regional` | `recibida` |
| 7 | Documentos faltantes y plazo | HU-08 | `delegacion_regional` / `solicitante` | `con_faltantes` → `recibida` o **`desechada`** (final) |
| 8 | Visita técnica y diagnóstico | HU-09 | `coordinador_tecnico`, `tecnico_campo` | `recibida` |
| 9 | Polígono georreferenciado | HU-10 | `tecnico_campo` | `recibida` |
| 10 | Dictamen técnico con casillas de viabilidad | HU-11 | `tecnico_dictaminador` | `dictaminada` o **`no_procedente`** (final) |
| 11 | Dictamen jurídico | HU-12 | `unidad_juridica` | `factible` o **`no_procedente`** (final) |
| 12 | Puntaje | HU-13 | Dirección | `factible` |
| 13 | Priorización y lista de espera | HU-14 | Dirección | `factible` |
| 14 | Comité con votos y acta | HU-15 | `direccion_general` | `aprobada`, `lista_espera` o **`no_aprobada`** (final) |
| 15 | Publicación de resultados | HU-16 | Dirección | (sin cambio de estado) |

### 2.2 Tramo nuevo (esta rama)

| # | Etapa | HU | Entrega | Rol | Estado al terminar |
|---|---|---|---|---|---|
| 16 | Elaborar el contrato; Jurídica lo observa o lo libera | HU-17 | 1 | Dirección → `unidad_juridica` | `aprobada` (contrato `liberado`) |
| 17 | Firma autógrafa digitalizada y validación | HU-18 | 1 | `solicitante` → `delegacion_regional` | `contratada`, o **`baja`** si vence el plazo |
| 18 | Cálculo del apoyo y calendario de ministraciones | HU-22 | 1 | `finanzas` | `contratada` |
| 19 | Solicitud de pago y pago de la 1.ª ministración (condición `firma_contrato`) | HU-23, HU-24 | 1 | Dirección → `finanzas` | `contratada` (con pago parcial) |
| 20 | Informe final con evidencias | HU-20 | 1 | `solicitante` | `contratada` (solo CC) |
| 21 | Verificación en campo y minuta | HU-21 | 1 | `delegacion_regional` | `verificada` o `posible_incumplimiento` |
| 22 | Solicitud de pago y pago de la última ministración (condición `verificacion`) | HU-23, HU-24 | 1 | Dirección → `finanzas` | `pagada` |
| 23 | Cierre del ejercicio de la convocatoria | HU-26 | 1 | Dirección | **`concluida`** (final) |
| — | Registrar la CLABE (habilita el pago por depósito) | HU-19 | 2 | `solicitante` | (sin cambio) |
| — | Incumplimiento, suspensión o baja con evidencia | HU-25 | 2 | `unidad_juridica` | `suspendida` o **`baja`** (final) |
| — | Sustitución con la lista de espera | HU-35 | 2 | `direccion_general` | la sustituta pasa a `aprobada` y vuelve a la etapa 16 |
| — | Consulta del resultado por folio | HU-28 | 2 | `solicitante` | (consulta, en cualquier momento) |

### 2.3 Diferencias por programa

| Programa | Recorrido de la entrega 1 | Informe final (HU-20) | Ministraciones (HU-22) | Mínimo de cumplimiento (HU-21) | Tope de superficie |
|---|---|---|---|---|---|
| **CC** | 1 a 15 → 16, 17, 18 → (si > 5 ha: 19) → **20** → 21 → 22 → 23 | **Sí**, antes de la verificación | Hasta 5 ha: una del 100 % tras la verificación. Más de 5 ha: 70 % al firmar y 30 % tras la verificación | 70 % (ficticio) | 200 ha (RO) |
| **PS** | 1 a 15 → 16, 17, 18, 19, 21, 22, 23 | No | 70 % al firmar y 30 % tras la verificación (por confirmar) | 100 % de la superficie plantada | 50 ha (ficticio) |
| **RHF** | 1 a 15 → 16, 17, 18, 19, 21, 22, 23 | No | 70 % al firmar y 30 % tras la verificación (por confirmar) | 70 % | 50 ha (ficticio) |

En CC con 5 ha o menos no hay pago al firmar: el único pago es la etapa 22.

### 2.4 Estados finales

Cada solicitud de CC, PS y RHF termina en uno de estos: `concluida`, `baja`, `no_aprobada`, `no_procedente` o `desechada`, o se queda en `lista_espera` sin atender, y así queda registrado al cierre. `suspendida` y `posible_incumplimiento` **no** son finales: el cierre (HU-26) se bloquea mientras haya alguna.

En la entrega 1, el escenario de demostración no debe dejar casos en `posible_incumplimiento`, porque sin HU-25 no se pueden resolver y bloquean el cierre. La verificación por debajo del mínimo se prueba en pruebas automáticas, pero en una convocatoria que no se cierra.

## 3. Estados nuevos

Se agregan a `ESTADOS` en `app/servicios/solicitudes/servicio.py`:

```
aprobada ──HU-18 firma validada──▶ contratada ──HU-21 cumple──▶ verificada
    └──HU-18 plazo vencido──▶ baja         └──HU-21 no cumple──▶ posible_incumplimiento
contratada ──HU-23/24 1.ª ministración──▶ contratada (con pago parcial)
verificada ──HU-23/24 última ministración──▶ pagada ──HU-26──▶ concluida
contratada | verificada | posible_incumplimiento ──HU-25──▶ suspendida | baja
baja ──HU-35──▶ (libera el recurso; la primera de lista_espera pasa a aprobada → HU-17)
```

`suspendida` puede volver a `contratada` si la Unidad Jurídica levanta la suspensión con motivo. Es la **única** vuelta atrás que se permite, y queda en la bitácora.

## 4. Reglas por historia

### HU-17 a HU-22
Siguen tal como están en `docs/plan-sprint4y5.md`: modelo de datos en 5.2, reglas en 6.7 a 6.11 y criterios de aceptación en la sección 7. Hay dos ajustes por el nuevo orden:
- **HU-19 pasa a la entrega 2.** En la entrega 1, HU-24 solo acepta el medio `cheque`.
- **HU-22:** "recalculable hasta que exista un pago" ahora se cumple en la misma rama: al registrarse el primer pago (HU-24), el cálculo queda fijo.

### HU-23 · Solicitud de pago (entrega 1)
- Se genera por ministración programada (HU-22). La de condición `firma_contrato` exige el contrato `firmado`; la de condición `verificacion` exige además `pago_solicitado_en` en la verificación (HU-21).
- El soporte se arma solo, con referencias al expediente: el oficio PDF generado, el contrato firmado, la identificación, los dictámenes técnico y jurídico y, en su caso, la minuta. Si falta alguno, se bloquea con la lista de faltantes.
- Sin contrato firmado responde 409 (HU-23-CA-2).
- Tabla `solicitudes_pago`: `ministracion_id` (único), `estado` (`solicitada`, `pagada` o `vencida`), `solicitada_en`, `fecha_limite_pago` (5 días hábiles), `oficio_archivo_id`.

### HU-24 · Pago (entrega 1; depósito en la entrega 2)
- `finanzas` registra la fecha, el monto (igual al de la ministración, con `Decimal`), el medio y la referencia. En la entrega 1 el medio es `cheque`. En la entrega 2 se agrega `deposito`, que exige la CLABE (HU-19).
- Si una solicitud de pago no se atiende en 5 días hábiles, se marca `vencida`, igual que en HU-08 (HU-24-CA-2). **Aún se puede pagar**, y el retraso queda registrado.
- Al pagarse la última ministración, la solicitud pasa a `pagada`. Desde ahí no se puede recalcular HU-22 ni, en la entrega 2, editar la CLABE.
- **Nota:** en el backlog, HU-24 no está marcada para CC, PS ni RHF, y su rol es la Fiduciaria del FIPASAHEM, que corresponde a SAH. Sin un pago registrado el flujo no se cierra, así que aquí lo registra `finanzas`. Anótalo en `decisiones.md` como pendiente con el área: quién paga en CC, PS y RHF.

### HU-26 · Cierre del ejercicio (entrega 1)
- Se cierra por convocatoria. Se bloquea si hay solicitudes de pago `solicitada` o `vencida` sin pagar, o casos en `posible_incumplimiento` o `suspendida` sin resolver (HU-26-CA-2).
- Consolida: beneficiarias, monto pagado, bajas, reintegros pendientes (solo se cuentan; HU-34 queda fuera) y lista de espera no atendida. Pasa las `pagada` a `concluida`. Genera un PDF de resultados; si falta tiempo, primero la pantalla y después el PDF.
- Una vez cerrada, la convocatoria no admite más operaciones (409).

### HU-25 · Incumplimientos, suspensiones y bajas (entrega 2)
- La Unidad Jurídica registra la incidencia: causa (catálogo constante: "no firmó en plazo", "cumplimiento menor al mínimo", "documentación falsa" u "otra"), descripción y **evidencia obligatoria** de al menos un archivo (HU-25-CA-2). La decisión es `suspendida` o `baja`.
- La bandeja muestra primero las `posible_incumplimiento` de HU-21.
- Una baja por incumplimiento agrega a la persona a `personas_incumplidas` (S4), para que el siguiente dictamen jurídico la detecte. Es el enlace con HU-36.
- Las ministraciones no pagadas de una baja pasan a `canceladas` y su monto se libera para HU-35.

### HU-35 · Sustitución con la lista de espera (entrega 2)
- Cuando hay una baja (por plazo vencido en HU-18 o por HU-25), `direccion_general` aplica la sustitución en la convocatoria. Toma la **primera** de la lista de espera (por `orden_lista_espera`) cuyo monto quepa en el presupuesto liberado más el sobrante. Si la primera no cabe, se sigue con la siguiente, con la misma regla que en HU-14, y queda registrado.
- La elegida pasa a `aprobada` con un acuerdo nuevo y el motivo "sustitución de <folio>", y entra al flujo de contrato (HU-17).
- Si no hay candidatas, responde "no hay candidatos en la lista de espera" (HU-35-CA-2).
- Se registra en `sustituciones` (`baja_solicitud_id`, `sustituta_solicitud_id`, `monto_liberado`, `aplicada_por_id`, `aplicada_en`). Los resultados ya publicados **no** se editan (HU-16-CA-5): la sustitución se ve en HU-28 y en el cierre.

### HU-19 · CLABE (entrega 2)
Sin cambios frente a `plan-sprint4y5.md` 6.8. Se puede corregir mientras no exista un pago por depósito.

### HU-28 · Consultar mi resultado (entrega 2; con sesión y por folio)
- La solicitante inicia sesión y consulta escribiendo el folio o desde su lista de solicitudes.
- Un folio **ajeno** responde exactamente igual que uno inexistente: "No se encontró una solicitud con ese folio" (HU-28-CA-2).
- Antes de publicar los resultados (HU-16) solo se ven el estado y los hitos (recibida, dictaminada, factible), sin puntaje ni posición. Después se ve el resultado con su motivo (aprobada, lista de espera con su lugar, no aprobada o no procedente), el puntaje con su desglose y **los siguientes pasos**: firmar el contrato, registrar la CLABE, entregar el informe o esperar un lugar (HU-28-CA-1). Con esta rama también se ven el contrato, los pagos y el cierre.
- Ruta: `GET /api/solicitudes/resultado?folio=...` y la pantalla `/mi-resultado`.

## 5. Orden de construcción (entrega 1)

Se construye siguiendo los estados, y la prueba de punta a punta crece con cada historia. Así, a mitad del trabajo ya hay un tramo que se puede mostrar.

1. **Migración 0009** y modelos de contratos, cumplimiento y apoyos; permisos y semillas de `finanzas`.
2. **HU-17 → HU-18:** la prueba llega a `contratada` en los 3 programas, más el vencimiento a `baja`.
3. **HU-22:** cálculo y calendario por programa.
4. **Migración 0010**, **HU-23 → HU-24** para la 1.ª ministración (PS, RHF y CC de más de 5 ha).
5. **HU-20** (CC) **→ HU-21:** la prueba llega a `verificada`.
6. **HU-23 → HU-24** para la última ministración: la prueba llega a `pagada`.
7. **HU-26:** la prueba llega a `concluida`. **Aquí termina la entrega 1.**

Si falta tiempo, se recorta en este orden: el PDF de cierre (queda la pantalla), el PDF de la minuta (queda el registro) y el oficio PDF de la solicitud de pago. **Nunca** la prueba de punta a punta ni los CA-1 y CA-2 del backlog. El PDF del contrato **no** se recorta: la beneficiaria lo descarga para firmarlo.

**Referencia de pantallas:** al construir cualquier pantalla de este plan, la referencia son los mockups del equipo (`mockupsIMG/Mockups_HTML/HUxx*.dc.html`), no la tabla de rutas por sí sola. La entrega 1 se hizo sin compararlos y esa comparación está pendiente (ver `estado-del-repo.md`). La entrega 2 se hizo abriendo los mockups antes de cada pantalla.

## 6. Pruebas

- **Una prueba de punta a punta por programa** (`pruebas/test_ciclo_de_vida.py`), encadenando sesiones con `como(...)` y sin atajos en la base. Parte de las ayudas de `Sprint4y5` (`hasta_acta`, por ejemplo) y agrega `hasta_contratada`, `hasta_verificada` y `hasta_pagada`. Recorre las etapas 16 a 23 de la sección 2.2 con el orden de su programa (2.3) y termina en `concluida`:
  - **PS y RHF:** `direccion.restauracion` (contrato) → `unidad.juridica` (libera) → `solicitante` (sube el firmado) → `delegacion.toluca` (valida) → `finanzas` (calcula) → `direccion.restauracion` (solicita la 1.ª) → `finanzas` (paga con cheque) → `delegacion.toluca` (verifica) → `direccion.restauracion` (solicita la 2.ª) → `finanzas` (paga) → `direccion.general` (cierra).
  - **CC de 5 ha o menos:** igual, pero sin pago al firmar y con el informe final de `solicitante` antes de la verificación.
  - **CC de más de 5 ha:** 70/30, con el informe final antes de la verificación.
- En cada paso, un rol equivocado recibe 403 (al menos uno por historia).
- Entrega 1: plazo de firma vencido → `baja`; pago vencido después de 5 días hábiles (con fecha controlada, sin `date.today()`); cierre bloqueado con pagos pendientes; convocatoria cerrada responde 409.
- Entrega 2: el camino de baja y sustitución (una contratada no cumple → `unidad.juridica` la da de baja con evidencia → `direccion.general` sustituye → la sustituta llega a `aprobada` y recibe contrato); pago por depósito sin CLABE responde 409; HU-28 con folio propio, ajeno e inexistente, antes y después de la publicación.
- CA-1 y CA-2 textuales del backlog en el docstring de cada prueba, y del CA-3 en adelante los que hagan falta.

## 7. Variantes por programa (documentadas, fuera de esta rama)

Quedan registradas para no perderlas. **No se construyen aquí.** Son las que harían que cada programa tenga su parte propia, más allá del ciclo de vida común.

| HU | Programa | Qué agrega | Pts | Depende de |
|---|---|---|---|---|
| HU-29 | RHF | Cargar y revisar el Proyecto Técnico de Restauración Forestal Integral (PTRFI) con la solicitud | 5 | HU-04 |
| HU-31 | RHF | Entregar el PTRFI ajustado al firmar el contrato | 3 | HU-29, HU-18 |
| HU-33 | CC | Capturar el monitoreo de carbono | 5 | HU-18 |
| HU-39 | PS, RHF | Control y entrega de planta (Vale de Planta); por confirmar a qué módulo pertenece (¿M05?) | 8 | HU-18 |
| HU-27 | PS | Integrar, revisar y digitalizar expedientes en oficinas centrales | 5 | HU-07 |
| HU-30 | CC, PS, RHF | Padrón de personas beneficiarias | 5 | HU-16 |
| HU-32 | CC, PS, RHF | Control de lo pagado y lo pendiente por beneficiario | 5 | HU-24 |
| HU-34 | CC, PS, RHF | Reintegros | 5 | HU-25, HU-24 |
| HU-36 | PS | Mantener y consultar el listado de incumplidos (el catálogo ya existe desde S4 y HU-25 lo alimenta) | 2 | HU-25 |
| HU-37 | PS, RHF | Informe anual del programa | 3 | HU-30 |

Cuando se retomen, el orden sugerido es HU-29 y 31 (RHF), HU-33 (CC) y HU-39 (PS y RHF), porque son las que hacen distinto a cada programa. Después van HU-30, 32 y 34, que son transversales.

## 8. Datos de demostración

El escenario de demostración (`app/semillas/flujo_demo.py`) crece por tramos, recorriendo los **servicios** (nunca con inserts directos). Primero llega hasta `aprobada`, que es lo que hay en `Sprint4y5`. Con cada historia de la entrega 1 se extiende para dejar, en cada programa, solicitudes en `contratada`, `verificada`, `pagada` y, en una convocatoria cerrada, `concluida`. No se dejan casos en `posible_incumplimiento` en una convocatoria que se va a cerrar (ver 2.4).

## 9. Terminado

**Entrega 1** (se puede presentar):
- Las tres pruebas de punta a punta (CC, PS y RHF) llegan a `concluida`, y CC se prueba con 5 ha o menos y con más de 5 ha.
- `docker compose exec backend pytest -q` sin fallas nuevas (solo las ya conocidas en `estado-del-repo.md`); `npm run tipos` y `next build` sin errores.
- Un guion de demostración (`docs/guion-demo-3-programas.md`) que lleve una solicitud de cada programa de la convocatoria a `concluida`, más masa forestal.

**Entrega 2** (construida el 2026-12-07): el camino de baja y sustitución, el pago por depósito con CLABE y la consulta del resultado, con sus pruebas (`test_entrega2.py`). Las diferencias frente a los mockups y frente a este plan están en `decisiones.md`: la sustitución no edita el acta (se guarda en `sustituciones`), las acciones de HU-25 son suspensión y baja, y HU-35 permite elegir otra candidata con motivo.

**Documentación** (en las dos entregas): `docs/3-programas-completos/hu-17.md` a `hu-26.md`, `hu-28.md` y `hu-35.md`; `api.md`, `base-de-datos.md`, `decisiones.md` (con la nota de HU-24 y las constantes "por confirmar"); la matriz de roles; el `README.md`; el `estado-del-repo.md`, y la sección de `pruebas-manuales.md` para estas historias.
