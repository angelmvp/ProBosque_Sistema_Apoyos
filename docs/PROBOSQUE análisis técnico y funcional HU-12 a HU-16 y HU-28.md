# PROBOSQUE: análisis técnico y funcional HU-12 a HU-16 y HU-28

Dec 6, 2026 · @Saul

## 1. Contexto, objetivo y alcance

El objetivo es entregar el 2026-12-07 un flujo completo y funcional, de la publicación de la convocatoria a la consulta del resultado, para **CC, PS y RHF**. Se agregan seis historias de usuario sobre el trabajo de HU-01 a HU-11 (rama `cambios-2026-11-30`): **HU-12, HU-13, HU-14, HU-15, HU-16 y HU-28**.

**Programas.** Son los tres que el backlog v5 marca como priorizados (hoja Parametros, "por confirmar"):

| Clave corta | Clave interna | Programa |
| --- | --- | --- |
| CC | `capturando_carbono` | Capturando Carbono |
| PS | `plantaciones_sustentables` | Plantaciones Sustentables |
| RHF | `restauracion_hidrologico_forestal` | Restauración Hidrológico-Forestal |

**Dentro del alcance:** dictamen jurídico (HU-12), puntaje de priorización (HU-13), priorización, asignación y lista de espera (HU-14), aprobación y acta del comité (HU-15), publicación de resultados (HU-16), consulta del resultado por el solicitante (HU-28), y la base de datos de demostración para que los tres programas recorran el flujo.

**Fuera del alcance:**

- La cita para presentarse. No existe en el backlog y el equipo decidió no agregarla.
- HU-17 a HU-27 y HU-29 a HU-61: contrato, firma, CLABE, pagos, informes, incumplimientos, cierre y variantes por programa.
- Fusionar a `main`. El PR #3 (`cambios-2026-11-30` → `main`) sigue abierto y sin fusionar. El trabajo nuevo va en una **rama nueva**, sin tocar `main`.

**Tamaño.** HU-12 (5 pts) + HU-13 (8) + HU-14 (8) + HU-15 (8) + HU-16 (5) + HU-28 (2) = **36 pts**. El equipo de 4 personas tiene una velocidad supuesta de 13 pts por sprint, así que el alcance solo cabe en una noche en versión simple: un paso por pantalla, datos de demostración y sin casos límite avanzados. La sección 10 propone qué recortar primero si falta tiempo.

## 2. Estado actual y qué se reutiliza

HU-01 a HU-11 ya están implementadas y cubren el ciclo hasta el dictamen técnico. En la rama `cambios-2026-11-30` pasan 91 pruebas, las migraciones y semillas corren, los 6 usuarios de demostración inician sesión, y `tsc` y `next build` terminan bien.

**Stack.** FastAPI, SQLAlchemy 2, Alembic, PostgreSQL 16, Next.js con TypeScript y Docker Compose.

**Arquitectura (obligatoria).** Monolito modular: `modulos` → `servicios` → `nucleo`. Los módulos **nunca se importan entre sí** (lo vigila `pruebas/test_arquitectura.py`); los servicios sí pueden importar otros servicios.

| Etapa | Historias | Qué existe |
| --- | --- | --- |
| Acceso por rol y alcance por delegación | HU-01 | Usuarios, roles, matriz de roles |
| Consultar y publicar convocatorias | HU-02, HU-03 | Publicaciones con vigencia, archivos y PDF; una convocatoria por programa |
| Solicitud y documentos | HU-04, HU-05, HU-06 | Un borrador por usuario; solicitud única; conceptos de superficie (hectáreas); grupos prioritarios; revisión documento por documento |
| Recepción | HU-07 | Prefolio y folio por programa y año; acuse en PDF; expediente |
| Faltantes y plazo | HU-08 | Requerimientos con plazo en días hábiles (10), estado `con_faltantes`, reenvío, vencimiento a `desechada`, bandeja de notificaciones (outbox) con correo opcional |
| Visita y diagnóstico | HU-09 | Roles `coordinador_tecnico` y `tecnico_campo`; visitas; diagnóstico y evidencias |
| Polígono | HU-10 | `poligonos`: área por fórmula de Gauss, tolerancia de ±10 % contra lo declarado, mínimo por programa, lector de CSV |
| Dictamen técnico | HU-11 | `dictamenes_tecnicos`: borrador y emitido (inmutable), criterios automáticos y manuales, regla `recibe_otro_pago_ambiental` → `no_procede`, PDF en el expediente, estado de solicitud `dictaminada` |

**Usuarios de demostración** (contraseña `Probosque2026!`, dominio `@probosque.test`): `solicitante`, `delegacion.toluca`, `direccion.general`, `direccion.restauracion`, `coordinador.tecnico`, `tecnico.campo`, `tecnico.dictaminador`.

**Datos de demostración (`backend/app/semillas/demo.py`).** Publica tres convocatorias de ejemplo: Capturando Carbono (vigente), Plantaciones Sustentables (vigente) y una de `servicios_ambientales_hidrologicos` ya concluida. **No hay convocatoria de RHF.**

**Lo que no existe y hay que crear:**

- Monto solicitado por solicitud, presupuesto y cupos por convocatoria.
- Rol y usuario de la Unidad Jurídica.
- Dictamen jurídico, puntaje, priorización, acta del comité y resultados publicados.
- Catálogo de personas incumplidas o con adeudos.
- Criterios de priorización capturados en el dictamen técnico.

La migración más reciente es `0007`; las nuevas empiezan en `0008`. Antes de programar hay que confirmar en el código los nombres exactos de los estados de solicitud, las claves de `grupos_prioritarios` y los conceptos de superficie que aplican a CC, PS y RHF.

## 3. Decisiones confirmadas

Estas decisiones ya están tomadas con el equipo; no deben reabrirse.

| # | Tema | Decisión |
| --- | --- | --- |
| 1 | Historias | Se hacen HU-12, HU-13, HU-14, HU-15, HU-16 y HU-28. |
| 2 | Cita | No se implementa. No existe como historia. |
| 3 | Tabla de puntaje | Una sola tabla de 100 puntos para los tres programas, tomada de la estructura del ETF de Manejo Forestal Sustentable (reglas PROBOSQUE 2026). Los valores en puntos son arbitrarios, definidos por el equipo, y se marcan como ficticios. Los criterios sí se rescatan de las reglas de operación. |
| 4 | Orden de asignación | Puntaje descendente; empate resuelto por fecha de registro (numeral 8.1.2 de las reglas). |
| 5 | Presupuesto y cupos | Cada convocatoria tiene presupuesto total y número máximo de cupos, ambos arbitrarios. Cada solicitud tiene un monto solicitado. Se evalúa si con el dinero disponible conviene dar prioridad a una solicitud más costosa pero con más puntos. |
| 6 | Lista de espera | Si una solicitud cumple los requisitos pero no cabe por cupo o por presupuesto, pasa **automáticamente** a lista de espera y el proceso sigue con la siguiente (opción A). |
| 7 | Dictamen jurídico | Es obligatorio antes del comité. Se simplifica a un resultado binario, procedente o no procedente, con motivo. Se crea el **rol nuevo Unidad Jurídica**. |
| 8 | Comité | Lo ejecuta el usuario `direccion.general@` en nombre de la Secretaría Técnica del Comité. No se crea rol nuevo para esto. |
| 9 | Privacidad | Las solicitudes no aprobadas no aparecen en el listado público ni en el dictamen público; tienen visibilidad interna restringida. |
| 10 | Resultados públicos | Folio, programa, nombre censurado (solo inicio y final de cada palabra), fecha de solicitud y fecha de emisión de resultados, más el estado. |
| 11 | Criterios técnicos | Si aplican los criterios de viabilidad técnica (punto 4 de la respuesta del equipo), el dictamen técnico debe **marcarlos y registrarlos expresamente**. |

**Interpretación de la decisión 11.** Se entiende que el dictamen técnico (HU-11) agrega casillas para los criterios de priorización que solo el técnico puede juzgar (zona prioritaria, sin sobreposición, primera vez) y un campo de observaciones de viabilidad. Lo marcado queda inmutable al emitir el dictamen y lo consume HU-13. Si el equipo se refería a otra cosa, debe aclararse antes de programar esa parte.

**Base normativa que respalda las decisiones** (resumen del análisis del equipo sobre las reglas de operación 2026):

- **Manejo Forestal Sustentable:** tablas de 100 puntos para ETF y para certificación FSC; ordenamiento descendente y desempate por fecha de registro (numeral 8.1.2).
- **Capturando Carbono:** superficie de 1 a 200 ha, análisis cartográfico, visita y dictamen jurídico; misma regla de asignación; sin tabla de puntos en los fragmentos revisados.
- **Restauración Hidrológico-Forestal:** criterios cualitativos (cobertura arbórea máxima de 49 %, sin cambio de uso de suelo, superficie mínima de 0.5 ha, partes altas de cuencas, origen de manantiales); sin tabla de puntos en los fragmentos revisados.
- **Lista de espera:** las reglas la definen tanto por meta de personas beneficiarias cumplida como por falta de suficiencia presupuestal, así que cortar por cupos es válido.
- **Dictamen jurídico y comité:** el dictamen jurídico lo emite la Unidad Jurídica, de Igualdad de Género y Erradicación de la Violencia y es previo al comité. El Comité aprueba las listas de beneficiarios, de espera y de no factibles, autoriza su publicación y levanta el acta (a cargo de la Secretaría Técnica).
- **Listado oficial:** el de Capturando Carbono 2026 (FO-PB-516) no publica nombres de personas, sino número, delegación, folio, municipio, modalidad, superficie y monto.

## 4. Flujo de extremo a extremo y estados

El flujo completo tiene 14 pasos. Los pasos 1 a 9 ya existen (HU-02 a HU-11); los pasos 10 a 14 son nuevos.

1. La Dirección publica la convocatoria del programa con vigencia, reglas y formatos (HU-03). **Nuevo:** presupuesto total, cupos máximos y tarifa por hectárea.
2. La persona solicitante consulta la convocatoria (HU-02).
3. Llena la solicitud y sube sus documentos (HU-04, HU-05, HU-06).
4. Envía; el sistema asigna folio y emite el acuse (HU-07). La fecha y hora de recepción es la **fecha de registro** que desempata.
5. La delegación revisa documento por documento; si faltan, abre un requerimiento con plazo (HU-08).
6. Se agenda la visita y se registra el diagnóstico (HU-09).
7. Se levanta y valida el polígono (HU-10).
8. El técnico dictaminador emite el dictamen técnico (HU-11). **Cambio:** registra también los criterios de priorización y las observaciones de viabilidad.
9. Una solicitud con dictamen técnico favorable queda `dictaminada`.
10. **HU-12.** La Unidad Jurídica emite el dictamen jurídico. Procedente → la solicitud es **factible**. No procedente → sale del flujo con su motivo.
11. **HU-13.** El sistema calcula el puntaje de cada solicitud factible con la tabla única de 100 puntos.
12. **HU-14.** La Dirección genera la propuesta de priorización: ordena, asigna hasta agotar cupos o presupuesto y envía el resto a lista de espera.
13. **HU-15.** El comité (`direccion.general@`) aprueba o modifica la propuesta y emite el acta de acuerdos.
14. **HU-16 y HU-28.** Se publican los resultados; la persona solicitante consulta su resultado.

**Estados de la solicitud en la parte nueva.** Los nombres son una propuesta: hay que alinearlos con los estados que ya usa el código (en especial `dictaminada`, `con_faltantes` y `desechada`).

| Estado | Se llega cuando | Siguiente paso |
| --- | --- | --- |
| `dictaminada` | Dictamen técnico emitido y favorable (ya existe) | Dictamen jurídico |
| `no_procedente` | Dictamen jurídico no procedente, o técnico con `no_procede` | Solo consulta (HU-28) |
| `factible` | Dictamen jurídico procedente | Cálculo de puntaje |
| `puntuada` | Puntaje calculado | Priorización |
| `en_propuesta` | Incluida en una propuesta de priorización vigente | Comité |
| `aprobada` | Acuerdo del comité: apoyo asignado | Resultados |
| `lista_espera` | Acuerdo del comité: no cupo o no presupuesto, con motivo y orden | Resultados |
| `no_aprobada` | Acuerdo del comité: rechazada, con motivo | Solo consulta (HU-28) |

La solicitud no retrocede de estado. Los resultados se publican una sola vez por convocatoria; los estados `no_procedente` y `no_aprobada` nunca aparecen en lo público.

## 5. Modelo de datos nuevo y migraciones

Las migraciones nuevas parten de `0008` (la última existente es `0007`). Todo el dinero va como `Numeric(14,2)` y se calcula con `Decimal`, nunca con `float`. Las fechas usan `app.nucleo.tiempo`.

**Columnas nuevas en tablas existentes**

| Tabla | Columna | Descripción |
| --- | --- | --- |
| `publicaciones` (convocatoria) | `presupuesto_total` | Dinero disponible para la convocatoria (ficticio) |
| `publicaciones` | `cupos_maximos` | Número máximo de personas beneficiarias (ficticio) |
| `publicaciones` | `tarifa_por_ha` | Monto por hectárea para calcular lo que pide cada solicitud (ficticio) |
| `solicitudes` | `monto_solicitado` | Superficie total × tarifa de la convocatoria; se fija al recibir la solicitud y se recalcula si cambia la superficie |
| `dictamenes_tecnicos` | `zona_prioritaria`, `sin_sobreposicion`, `primera_vez` (booleanos) y `observaciones_viabilidad` (texto) | Criterios de priorización marcados por el técnico; inmutables al emitir |

**Tablas nuevas**

| Tabla | Campos principales | Notas |
| --- | --- | --- |
| `personas_incumplidas` | `identificador` (CURP o RFC de demostración), `tipo` (`incumplimiento` o `adeudo`), `motivo`, `vigente` | Catálogo simple para el dictamen jurídico; con datos ficticios |
| `dictamenes_juridicos` | `solicitud_id`, `estado` (`borrador` o `emitido`), `resultado` (`procedente` o `no_procedente`), `motivo`, `tiene_adeudo`, `en_listado_incumplidos`, `litigio_predio`, `sancion_profepa`, `observaciones`, `emitido_por`, `emitido_en`, `archivo_pdf_id` | Un solo emitido por solicitud; inmutable al emitir |
| `criterios_puntaje` | `clave`, `nombre`, `puntos_max`, `origen` (`automatico`, `dictamen_tecnico`, `dictamen_juridico`), `activo` | Una sola tabla para todos los programas; sembrada; los puntos son ficticios |
| `puntajes` | `solicitud_id`, `total`, `calculado_en`, `calculado_por` | Un puntaje vigente por solicitud |
| `puntaje_detalle` | `puntaje_id`, `criterio_id`, `puntos`, `dato_base` | Desglose por criterio, para explicar el total |
| `priorizaciones` | `publicacion_id`, `estado` (`propuesta`, `enviada_comite`, `cerrada`), `presupuesto_total`, `cupos_maximos` (copias al generar), `generada_por`, `generada_en` | Una vigente por convocatoria |
| `priorizacion_items` | `priorizacion_id`, `solicitud_id`, `posicion`, `puntaje`, `monto`, `resultado_propuesto` (`asignada` o `lista_espera`), `motivo` (`cupo_agotado` o `presupuesto_insuficiente`), `orden_lista_espera`, `presupuesto_restante` | Muestra el efecto de cada asignación en el presupuesto |
| `actas_comite` | `priorizacion_id`, `numero_acuerdo`, `fecha_sesion`, `estado` (`borrador` o `emitida`), `emitida_por`, `emitida_en`, `archivo_pdf_id` | Inmutable al emitir |
| `acuerdos_comite` | `acta_id`, `solicitud_id`, `decision` (`aprobada`, `lista_espera`, `no_aprobada`), `motivo`, `modifica_propuesta` | Un acuerdo por solicitud; todo cambio sobre la propuesta exige motivo |
| `resultados_publicados` | `publicacion_id`, `acta_id`, `fecha_emision`, `publicado_por`, `publicado_en`, `archivo_pdf_id` | Una publicación por convocatoria |
| `resultados_items` | `resultado_id`, `solicitud_id`, `folio`, `programa`, `nombre_censurado`, `fecha_solicitud`, `estado` | Foto del listado al publicar; solo `aprobada` y `lista_espera` |

**Tablas que se reutilizan:** la bandeja de notificaciones (`notificaciones`, HU-08), el expediente digital y la bitácora de acciones.

**Semillas nuevas (idempotentes, marcadas como ficticias):**

- Convocatoria vigente de **RHF**; las de CC y PS con presupuesto, cupos y tarifa.
- Retirar de la demo la convocatoria concluida de `servicios_ambientales_hidrologicos`, o dejarla aparte como histórica.
- Usuario `unidad.juridica@probosque.test` con el rol nuevo.
- Criterios de puntaje.
- Un catálogo breve de personas incumplidas.
- Solicitudes de demostración que cubran: aprobada, lista de espera por cupo, lista de espera por presupuesto, jurídico no procedente y no aprobada.

## 6. Reglas de negocio: puntaje, priorización, presupuesto y cupos

### 6.1 Tabla única de puntaje (100 puntos)

La estructura sale del ETF de Manejo Forestal Sustentable y se aplica igual a CC, PS y RHF. **Los puntos son ficticios** y deben aparecer así en la pantalla y en la documentación; viven en la tabla `criterios_puntaje` para poder cambiarlos sin tocar código.

| Criterio | Pts | Origen | Cómo se obtiene |
| --- | --- | --- | --- |
| Superficie | 20 | Automático | Hectáreas totales declaradas, por tramos: menos de 1 ha = 5; de 1 a menos de 5 = 10; de 5 a menos de 20 = 15; 20 o más = 20 |
| Zona prioritaria (alto potencial, parte alta de cuenca u origen de manantial) | 25 | Dictamen técnico | Casilla `zona_prioritaria` |
| Sin sobreposición con otros apoyos | 15 | Dictamen técnico | Casilla `sin_sobreposicion` (puede apoyarse en el traslape que detecta HU-10) |
| Sin sanciones PROFEPA | 15 | Dictamen jurídico | Casilla `sancion_profepa` en negativo |
| Comunidad indígena | 10 | Automático | Grupo prioritario correspondiente en la solicitud |
| Grupos vulnerables | 10 | Automático | Cualquier otro grupo prioritario aplicable en la solicitud |
| Sin apoyo previo / primera vez | 5 | Dictamen técnico | Casilla `primera_vez` |
| **Total** | **100** |  |  |

Reglas del cálculo:

- Cada criterio da todos sus puntos o ninguno, salvo superficie, que usa los tramos.
- Para los criterios automáticos de grupo hay que mapear las claves reales de `grupos_prioritarios` (verificar en el código cuáles corresponden a indígena y a vulnerables).
- El puntaje solo se calcula para solicitudes `factibles`, cuando existen los dictámenes técnico y jurídico emitidos.
- Se guarda el desglose por criterio y el dato que lo originó, para poder explicar el total.
- Es recalculable mientras la priorización de la convocatoria no esté cerrada; después queda congelado.

### 6.2 Monto solicitado

`monto_solicitado = superficie_total_ha × tarifa_por_ha de la convocatoria`, redondeado a 2 decimales. La superficie total suma los conceptos de superficie que aplican al programa (`superficies_solicitud`). Es el dinero que "necesita" cada solicitud y permite evaluar si conviene priorizar una solicitud más cara.

### 6.3 Algoritmo de priorización y asignación (HU-14)

Entrada: solicitudes `puntuadas` de una convocatoria, más su `presupuesto_total` y `cupos_maximos`.

```text
orden = ordenar(solicitudes, por puntaje DESC, fecha_registro ASC, folio ASC)
cupos_restantes = cupos_maximos
presupuesto_restante = presupuesto_total
lista_espera = 0

para cada s en orden:
    si cupos_restantes == 0:
        resultado = lista_espera, motivo = cupo_agotado
    sino si s.monto > presupuesto_restante:
        resultado = lista_espera, motivo = presupuesto_insuficiente   # y se sigue con la siguiente
    sino:
        resultado = asignada
        cupos_restantes -= 1
        presupuesto_restante -= s.monto
    si resultado == lista_espera: lista_espera += 1; s.orden_lista_espera = lista_espera
    guardar posicion, puntaje, monto, resultado, motivo y presupuesto_restante
```

Notas del algoritmo:

- La lista de espera conserva el orden del ranking. Si después se libera presupuesto o cupo, la primera de la lista tiene prioridad (la sustitución es HU-35 y queda fuera de esta entrega).
- **Se sigue con la siguiente** cuando una solicitud no cabe por presupuesto; así una solicitud barata de menor puntaje puede asignarse antes que una cara de mayor puntaje que no cupo. La pantalla debe mostrarlo (columna `motivo` y `presupuesto_restante`).
- Generar la propuesta es repetible mientras no se envíe al comité; cada generación reemplaza la anterior de esa convocatoria.
- Casos límite que deben tener prueba: empate de puntaje (gana la fecha de registro más antigua), cupos en 0, presupuesto en 0, ninguna solicitud factible, monto 0, y una sola solicitud que excede todo el presupuesto.

**Ejemplo de referencia** (presupuesto $1,000,000 y 3 cupos):

| Posición | Solicitud | Puntos | Monto | Resultado | Presupuesto restante |
| --- | --- | --- | --- | --- | --- |
| 1 | A | 90 | $400,000 | Asignada | $600,000 |
| 2 | B | 85 | $700,000 | Lista de espera #1 (presupuesto insuficiente) | $600,000 |
| 3 | C | 80 | $300,000 | Asignada | $300,000 |
| 4 | D | 70 | $200,000 | Asignada (último cupo) | $100,000 |
| 5 | E | 60 | $50,000 | Lista de espera #2 (cupo agotado) | $100,000 |

### 6.4 Dictamen jurídico (reglas de HU-12)

- Resultado binario: `procedente` o `no_procedente`.
- Es **no procedente** si ocurre cualquiera de estas condiciones: la persona está en el catálogo de incumplidas, tiene adeudo, hay litigio o conflicto en el predio, o documentos legales sin validez. El motivo es obligatorio.
- La sanción PROFEPA **no** vuelve no procedente a la solicitud por sí sola en esta versión; solo resta los 15 puntos del criterio. (Hay que confirmarlo con el equipo; ver sección 10.)
- Una solicitud `no_procedente` no avanza a puntaje.

### 6.5 Comité (reglas de HU-15)

- El comité parte de la propuesta de HU-14 y puede aceptar, mover entre asignada y lista de espera, o rechazar solicitudes.
- Cada cambio respecto a la propuesta exige motivo y queda marcado en el acta.
- Las asignadas no pueden superar cupos ni presupuesto; el sistema lo valida antes de emitir el acta.
- El acta emitida es inmutable y lleva número de acuerdo y fecha de sesión.

## 7. Especificación por historia de usuario

Cada criterio de aceptación (CA) es una afirmación verificable con Sí o No, como en el backlog v5. El rol "Unidad Jurídica" es el nuevo `unidad_juridica`.

### HU-12 · Emitir dictamen jurídico (5 pts)

**Como** persona de la Unidad Jurídica, **quiero** emitir el dictamen jurídico de una solicitud con dictamen técnico favorable, **para** que solo avancen al comité las solicitudes legalmente procedentes.

- **CA-1.** Solo las solicitudes en estado `dictaminada` aparecen en la bandeja jurídica.
- **CA-2.** El dictamen se puede guardar como borrador y editar hasta emitirlo.
- **CA-3.** El sistema marca de oficio si la persona está en `personas_incumplidas` (incumplimiento o adeudo) y el jurista puede confirmar o corregir la marca con motivo.
- **CA-4.** El resultado `no_procedente` exige motivo; sin motivo no se emite.
- **CA-5.** Al emitir, la solicitud pasa a `factible` si es procedente, o a `no_procedente` si no lo es.
- **CA-6.** Un dictamen emitido no se puede editar ni borrar.
- **CA-7.** Se genera un PDF del dictamen, se agrega al expediente y se registra en la bitácora.
- **CA-8.** Solo el rol `unidad_juridica` emite; los demás roles reciben 403.
- **CA-9.** La persona solicitante recibe una notificación con el resultado y, si fue no procedente, con el motivo.

### HU-13 · Calcular puntaje de priorización (8 pts)

**Como** persona de la Dirección, **quiero** que cada solicitud factible tenga un puntaje explicable, **para** ordenarlas con un criterio único y verificable.

- **CA-1.** El puntaje se calcula con la tabla de `criterios_puntaje` y suma como máximo 100.
- **CA-2.** Los criterios automáticos (superficie, comunidad indígena, grupos vulnerables) salen de los datos de la solicitud sin captura manual.
- **CA-3.** Los criterios manuales salen de lo marcado en los dictámenes emitidos (técnico y jurídico).
- **CA-4.** El desglose por criterio, con el dato de origen, se puede consultar.
- **CA-5.** No se calcula el puntaje de una solicitud que no esté `factible`.
- **CA-6.** El mismo conjunto de datos siempre da el mismo puntaje.
- **CA-7.** Se puede recalcular mientras la priorización no esté cerrada; después queda congelado.
- **CA-8.** La pantalla indica que los puntos son ficticios.

### HU-14 · Priorizar, asignar según presupuesto y mantener lista de espera (8 pts)

**Como** persona de la Dirección, **quiero** generar una propuesta ordenada de asignación, **para** llevarla al comité con el efecto de cada asignación en el presupuesto.

- **CA-1.** La propuesta ordena por puntaje descendente y desempata por fecha de registro.
- **CA-2.** Asigna mientras haya cupos y presupuesto, según el algoritmo de la sección 6.3.
- **CA-3.** Una solicitud que no cabe por cupo o por presupuesto pasa automáticamente a lista de espera, con motivo y orden.
- **CA-4.** La pantalla muestra el presupuesto restante después de cada fila.
- **CA-5.** La suma de montos asignados nunca excede el presupuesto, y las asignadas nunca exceden los cupos.
- **CA-6.** Se puede regenerar mientras no se envíe al comité.
- **CA-7.** Al enviarla al comité, la propuesta ya no cambia.
- **CA-8.** Solo la Dirección (`direccion.general@` y la Dirección de programa que corresponda) puede generarla y enviarla.

### HU-15 · Aprobar solicitudes y registrar acuerdos del comité (8 pts)

**Como** Secretaría Técnica del comité, **quiero** aprobar o modificar la propuesta y registrar el acta, **para** dar validez formal al resultado.

- **CA-1.** El comité parte de la propuesta enviada y puede mantener, mover a lista de espera, aprobar o rechazar cada solicitud.
- **CA-2.** Todo cambio respecto a la propuesta exige motivo y queda marcado.
- **CA-3.** El sistema impide emitir un acta que supere cupos o presupuesto.
- **CA-4.** El acta lleva número de acuerdo y fecha de sesión.
- **CA-5.** Al emitir el acta, las solicitudes pasan a `aprobada`, `lista_espera` o `no_aprobada`.
- **CA-6.** El acta emitida es inmutable y se genera su PDF en el expediente de cada solicitud afectada.
- **CA-7.** Solo `direccion.general@` ejecuta la aprobación.

### HU-16 · Publicar listados de resultados y lista de espera (5 pts)

**Como** persona de la Dirección, **quiero** publicar los resultados de la convocatoria, **para** que las personas solicitantes y el público los conozcan.

- **CA-1.** Solo se puede publicar cuando existe un acta emitida de esa convocatoria.
- **CA-2.** El listado público incluye únicamente solicitudes `aprobada` y `lista_espera`.
- **CA-3.** Cada fila muestra folio, programa, nombre censurado, fecha de solicitud y estado; el listado muestra una sola fecha de emisión de resultados.
- **CA-4.** Las solicitudes `no_procedente` y `no_aprobada` no aparecen en el listado público ni en el PDF.
- **CA-5.** La publicación ocurre una sola vez por convocatoria y no se edita.
- **CA-6.** El listado se puede consultar sin iniciar sesión y descargar en PDF.
- **CA-7.** Al publicar, cada persona solicitante recibe una notificación, incluidas las no aprobadas, que solo ven su propio resultado.

### HU-28 · Consultar el resultado de mi solicitud (2 pts)

**Como** persona solicitante, **quiero** ver el estado de mi solicitud, **para** saber en qué etapa va y qué resultó.

- **CA-1.** Solo la persona dueña de la solicitud la consulta; otra persona recibe 403.
- **CA-2.** Muestra el estado actual y los hitos ya cumplidos (recibida, dictaminada, factible, resultado).
- **CA-3.** Antes de publicar resultados no muestra puntaje ni posición.
- **CA-4.** Una vez publicados, muestra su resultado (aprobada, lista de espera con su lugar, no aprobada con motivo, o no procedente con motivo).
- **CA-5.** Muestra el puntaje y su desglose solo después de la publicación.
- **CA-6.** No muestra datos de otras personas solicitantes.

## 8. Roles, permisos, API y pantallas

### 8.1 Roles y permisos

Se agrega un solo rol, `unidad_juridica`, con el usuario de demostración `unidad.juridica@probosque.test` (misma contraseña que los demás). Hay que actualizar la matriz de roles (`docs/matriz-de-roles.xlsx`) y `docs/hu-01.md`.

| Acción | Rol que puede hacerla |
| --- | --- |
| Marcar criterios de priorización en el dictamen técnico | `tecnico_dictaminador` (el que ya emite HU-11) |
| Emitir dictamen jurídico | `unidad_juridica` |
| Calcular y consultar puntaje | Dirección (`direccion.general@` y `direccion.restauracion@`); lectura para `unidad_juridica` |
| Generar y enviar la propuesta de priorización | Dirección |
| Aprobar, emitir acta del comité | Solo `direccion.general@` |
| Publicar resultados | Dirección |
| Ver el listado público | Cualquier persona, sin sesión |
| Ver el resultado de una solicitud | Solo su dueña, y roles internos con alcance |

El alcance por delegación de HU-01 sigue aplicando a los roles de delegación; los roles de Dirección ven todas las delegaciones de su programa.

### 8.2 API propuesta

El prefijo y la forma de las rutas deben seguir lo que ya usa el código (por ejemplo `/api/poligonos/pendientes` y `/api/seguimiento/plazos`). Las siguientes rutas son una propuesta; hay que revisar `docs/api.md` y ajustar.

| Método y ruta | Historia | Descripción |
| --- | --- | --- |
| `GET /api/juridico/pendientes` | HU-12 | Solicitudes `dictaminada` por dictaminar jurídicamente |
| `POST /api/juridico/solicitudes/{id}/dictamen` | HU-12 | Crea o actualiza el borrador |
| `POST /api/juridico/solicitudes/{id}/dictamen/emitir` | HU-12 | Emite; inmutable |
| `GET /api/juridico/solicitudes/{id}/dictamen/pdf` | HU-12 | Descarga el PDF |
| `POST /api/priorizacion/solicitudes/{id}/puntaje` | HU-13 | Calcula o recalcula |
| `GET /api/priorizacion/solicitudes/{id}/puntaje` | HU-13 | Total y desglose |
| `POST /api/priorizacion/convocatorias/{id}/propuesta` | HU-14 | Genera o regenera la propuesta |
| `GET /api/priorizacion/convocatorias/{id}/propuesta` | HU-14 | Consulta la propuesta con presupuesto restante |
| `POST /api/priorizacion/convocatorias/{id}/propuesta/enviar` | HU-14 | Envía al comité |
| `GET /api/comite/convocatorias/{id}` | HU-15 | Propuesta enviada y acuerdos en curso |
| `PUT /api/comite/convocatorias/{id}/acuerdos` | HU-15 | Registra decisiones y motivos |
| `POST /api/comite/convocatorias/{id}/acta/emitir` | HU-15 | Emite el acta; valida cupos y presupuesto |
| `POST /api/resultados/convocatorias/{id}/publicar` | HU-16 | Publica una sola vez |
| `GET /api/publico/resultados/{convocatoria_id}` | HU-16 | Listado público sin sesión |
| `GET /api/publico/resultados/{convocatoria_id}/pdf` | HU-16 | PDF del listado |
| `GET /api/solicitudes/{id}/resultado` | HU-28 | Resultado para su dueña |

Errores: se usa el mismo formato que ya tiene el proyecto (código, mensaje y lista de campos). Un estado que no corresponde devuelve 409; un rol sin permiso, 403; una solicitud ajena, 404 o 403 igual que en HU-04.

### 8.3 Pantallas (Next.js, `frontend/src/app/...`)

| Ruta | Rol | Contenido |
| --- | --- | --- |
| `/juridico` y `/juridico/[id]` | Unidad Jurídica | Bandeja y formulario del dictamen jurídico |
| `/dictamenes/...` (existente) | Técnico | Se agregan las casillas de criterios y observaciones de viabilidad |
| `/priorizacion` y `/priorizacion/[convocatoria]` | Dirección | Puntajes y propuesta con presupuesto restante por fila |
| `/comite` y `/comite/[convocatoria]` | `direccion.general@` | Acuerdos, motivos y emisión del acta |
| `/resultados` y `/resultados/[convocatoria]` | Público | Listado con nombres censurados |
| `/solicitudes/[id]/resultado` | Solicitante | Su estado y su resultado |

Al subir los archivos por el navegador hay un límite de 7 niveles de carpetas; las rutas del frontend deben quedar por debajo de eso (la ruta `solicitudes/[id]/paso/[numero]/page.tsx` ya dio problemas).

## 9. Privacidad, inmutabilidad y arquitectura

### 9.1 Privacidad de los resultados

- **Quién aparece en lo público:** solo solicitudes `aprobada` y `lista_espera`. Las `no_procedente` y `no_aprobada` quedan fuera del listado, del PDF y del dictamen público, y solo las ven su dueña y los roles internos con alcance.
- **Qué se muestra:** folio, programa, nombre censurado, fecha de solicitud, fecha de emisión de resultados y estado. No se muestran CURP, domicilio, correo, teléfono ni montos individuales.
- **Nombre censurado:** de cada palabra del nombre se conserva la primera y la última letra, con tres asteriscos en medio para no revelar la longitud. Una palabra de dos letras o menos conserva solo la primera. Ejemplo: "María López" → `M***a L***z`. Se calcula al publicar y se guarda en `resultados_items`; el endpoint público nunca lee el nombre completo.
- **Filtro en el servidor:** el endpoint público filtra por estado en la consulta; no se confía en que la pantalla oculte filas.
- **Pruebas obligatorias:** una solicitud `no_aprobada` y una `no_procedente` no aparecen en el JSON ni en el PDF público; una persona no ve el resultado de otra; el nombre completo no aparece en ninguna respuesta pública.

### 9.2 Inmutabilidad y bitácora

- Una vez emitidos son inmutables: dictamen jurídico, acta del comité, puntaje congelado y resultados publicados. Se aplica en el servicio (no solo en la pantalla) y con prueba.
- Una corrección posterior requeriría un nuevo documento; eso queda fuera de esta entrega.
- Cada paso importante escribe en la bitácora existente: quién, qué, cuándo y sobre qué solicitud.
- Los PDFs (dictamen jurídico, acta, listado) se generan con el mismo mecanismo de PDF que ya usan los acuses y el dictamen técnico, y los de una solicitud se agregan a su expediente.

### 9.3 Reglas de arquitectura

- Servicios nuevos: `servicios/juridico`, `servicios/priorizacion` (puntaje y propuesta), `servicios/comite` y `servicios/resultados`, cada uno con `modelos.py` y `servicio.py` como los ya existentes.
- Módulos nuevos: `modulos/juridico`, `modulos/priorizacion`, `modulos/comite` y `modulos/resultados`, con sus rutas y esquemas.
- Un módulo **no importa** a otro módulo. Si dos pantallas necesitan lo mismo, lo comparte un servicio. `pruebas/test_arquitectura.py` debe seguir pasando.
- Las notificaciones usan la bandeja que ya existe (`notificaciones`) y no envían correo si no hay SMTP configurado.
- Las reglas de negocio (algoritmo, estados, tabla de puntos) viven en servicios, nunca en las rutas ni en el frontend.
- Dinero con `Decimal`; fechas con `app.nucleo.tiempo`; respuestas de error con el formato del proyecto.

## 10. Plan de ejecución, pruebas, supuestos y riesgos

### 10.1 Orden de trabajo

Rama nueva a partir de `cambios-2026-11-30` (nombre sugerido: `entrega-1-2026-12-07`). No se toca `main` ni se fusiona el PR #3. Si los comandos de GitHub no permiten empujar (antes dieron 403), se entrega el código como se hizo la vez anterior, por la web de GitHub.

| Paso | Contenido | Prioridad |
| --- | --- | --- |
| 0 | Base: convocatoria de RHF, campos de presupuesto, cupos y tarifa, `monto_solicitado`, rol y usuario `unidad_juridica`, ajuste de los criterios en el dictamen técnico, migración `0008` | P0 |
| 1 | HU-12 dictamen jurídico (servicio, rutas, pantalla, PDF, pruebas) | P0 |
| 2 | HU-13 puntaje y su desglose | P0 |
| 3 | HU-14 propuesta de priorización y lista de espera | P0 |
| 4 | HU-15 comité y acta | P1 |
| 5 | HU-16 publicación y listado público | P1 |
| 6 | HU-28 consulta de mi resultado | P1 |
| 7 | Prueba de extremo a extremo de CC, PS y RHF, guion de demostración y documentación | P0 |

**Si falta tiempo, recortar en este orden:** primero los PDFs de acta y listado (el listado queda en pantalla y JSON), después las notificaciones por correo (se conserva la bandeja), después HU-28 en su versión mínima (solo el estado), y por último la edición de acuerdos del comité (el comité solo aprobaría o rechazar la propuesta completa). No se recorta la prueba de extremo a extremo.

### 10.2 Pruebas y criterio de terminado

- Las 91 pruebas existentes siguen pasando y se agregan las nuevas; `test_arquitectura.py` incluido.
- Pruebas unitarias del cálculo de puntaje (cada criterio, tramos de superficie y total máximo de 100).
- Pruebas del algoritmo de asignación con el ejemplo de la sección 6.3 y con los casos límite listados allí.
- Pruebas de permisos (403 por rol), de inmutabilidad (dictamen, acta, publicación), de estados inválidos (409) y de privacidad pública.
- **Una prueba de extremo a extremo por programa** (CC, PS y RHF): publicar convocatoria, postular con documentos, recibir, revisar, visitar, poligóno, dictamen técnico, dictamen jurídico, puntaje, propuesta, acta, publicación y consulta.
- `alembic upgrade head` funciona desde una base vacía y las semillas se pueden correr dos veces sin duplicar datos.
- `tsc` y `next build` terminan sin errores, y los 7 usuarios de demostración inician sesión.
- Documentación actualizada: `docs/hu-12.md` a `hu-16.md`, `hu-28.md`, `docs/api.md`, `docs/base-de-datos.md`, `docs/decisiones.md`, `docs/matriz-de-roles.xlsx` y el `README.md`.
- Un guion de demostración de 5 a 8 minutos que recorra un programa completo y muestre la lista de espera por presupuesto.

### 10.3 Supuestos que hay que confirmar

| # | Supuesto | Estado |
| --- | --- | --- |
| 1 | Los tres programas son CC, PS y RHF | Propuesto por el backlog; falta confirmación del equipo |
| 2 | La decisión 11 (criterios de viabilidad técnica) se refiere a las casillas y observaciones en el dictamen técnico | Interpretación mía; confirmar |
| 3 | La sanción PROFEPA solo resta 15 puntos y no vuelve no procedente la solicitud | Supuesto; confirmar |
| 4 | Quién marca la sanción PROFEPA: la Unidad Jurídica | Supuesto razonable; confirmar |
| 5 | El monto solicitado se calcula como hectáreas × tarifa del programa | Supuesto de demostración; el equipo dijo que es arbitrario |
| 6 | Los valores de puntos, tramos, presupuesto, cupos y tarifa son ficticios | Confirmado por el equipo (arbitrarios) |
| 7 | La Dirección de programa (`direccion.restauracion@`) puede generar propuestas de RHF, y `direccion.general@` las aprueba | Supuesto; confirmar |

### 10.4 Riesgos

| Riesgo | Efecto | Mitigación |
| --- | --- | --- |
| 36 pts en una noche | Entrega incompleta | Orden P0/P1 y lista de recortes de 10.1; se avisa lo que quede pendiente |
| La superficie mínima de RHF no coincide: HU-10 aplica 0.25 ha y el análisis del equipo de las reglas 2026 dice 0.5 ha | Se aceptarían predios que las reglas rechazan | Revisar y alinear el valor (está parametrizado) antes de la demostración |
| Los estados propuestos chocan con los que ya existen | Pruebas rotas | Leer el código antes de nombrar y mantener las 91 pruebas |
| Con "seguir con la siguiente" una solicitud de menor puntaje puede entrar antes que otra de mayor puntaje | Un revisor puede verlo como un error | Explicarlo en pantalla (motivo y presupuesto restante) y en el guion |
| Puntos ficticios tomados como reales | Mala interpretación en la entrega | Etiqueta visible "valores de ejemplo" en pantalla y documentación |
| Datos de personas reales en la demostración | Problema de privacidad | Todos los nombres, CURP y folios de la semilla son ficticios y se marcan así |
| Subida por la web de GitHub | Límites de 100 archivos por carga, sin archivos vacíos ni ocultos, y rutas de más de 7 niveles | Mismo método de la vez anterior (por carpeta); rutas del frontend cortas |
