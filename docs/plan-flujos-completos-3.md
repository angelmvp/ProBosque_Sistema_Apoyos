# Plan de construcción · Flujos completos de 3 programas (rama `flujosCompletos3`)

> **Para quién:** el agente que lo va a construir (Sonnet) y el equipo.
> **Qué es:** la segunda etapa. **No es un sprint del backlog**: es el avance para que CC, PS y RHF recorran el ciclo de vida completo de una solicitud, del pago al cierre.
> **Requisito:** que `docs/plan-sprint4y5.md` (rama `Sprint4y5`) esté terminado. Las reglas generales, el estilo, las decisiones D1 a D15 y la forma de probar con varios roles **son las mismas**: léelo primero.
> **Corte:** 2026-12-06. Decidió: Daniel8966.

## 0. Rama y orden de entregas

1. Primero se entrega `Sprint4y5` (Sprint 4 y 5 del backlog) por PR a `main`.
2. `flujosCompletos3` es una rama **hermana**. Se crea **después**, desde la versión más reciente: de `main` si el PR de `Sprint4y5` ya se fusionó; si no, desde la punta de `Sprint4y5`. Así trae los cambios más recientes. En el segundo caso, su PR se abre cuando `Sprint4y5` ya esté en `main`.
3. Migraciones a partir de `0010`.
4. Mismas reglas: sin commit ni push hasta que lo pidan, sin coautoría de Claude y sin merge.

## 1. Alcance

Con esto, cada solicitud de CC, PS y RHF llega a un **estado final**: `concluida`, `baja`, `no_aprobada`, `no_procedente`, `desechada` o lista de espera cerrada.

| HU | Título | Pts | Rol (backlog) | Rol en el sistema |
|---|---|---|---|---|
| HU-23 | Generar solicitud de pago con soporte, solo con contrato firmado | 5 | Dirección de Restauración (R07) | `direccion_restauracion`, `direccion_general` |
| HU-24 | Emitir pagos por cheque o depósito en máximo cinco días hábiles | 5 | Fiduciaria del FIPASAHEM (R23) | `finanzas` (ver nota) |
| HU-25 | Registrar incumplimientos, suspensiones y bajas | 8 | Unidad Jurídica (R08) | `unidad_juridica` |
| HU-26 | Cerrar resultados del ejercicio | 5 | Dirección de Restauración (R07) | `direccion_restauracion`, `direccion_general` |
| HU-28 | Consultar el resultado de mi solicitud | 2 | Persona solicitante | `solicitante` |
| HU-35 | Sustituir beneficiarios con la lista de espera y reasignar recursos | 5 | Comité (R10) | `direccion_general` (D8) |
| | **Total** | **30** | | |

**Nota sobre HU-24:** en el backlog, HU-24 no está marcada para CC, PS ni RHF, y su rol es la Fiduciaria del FIPASAHEM, que corresponde a SAH. Sin un pago registrado el flujo de estos tres programas no se cierra, así que aquí lo registra `finanzas`. Anótalo en `decisiones.md` como pendiente con el área: quién paga en CC, PS y RHF.

## 2. Estados nuevos

```
contratada ──HU-24 1.ª ministración──▶ contratada (con pago parcial)
verificada ──HU-23 + HU-24 última ministración──▶ pagada ──HU-26──▶ concluida
contratada | verificada | posible_incumplimiento ──HU-25──▶ suspendida | baja
baja ──HU-35──▶ (libera el recurso; la primera de lista_espera pasa a aprobada → HU-17)
```

`suspendida` puede volver a `contratada` si la Unidad Jurídica levanta la suspensión con motivo. Es la **única** vuelta atrás que se permite, y queda en la bitácora.

## 3. Reglas por historia

### HU-23 · Solicitud de pago
- Se genera por ministración programada (HU-22): la de condición `firma_contrato` exige el contrato `firmado`; la de condición `verificacion` exige además `pago_solicitado_en` en la verificación (HU-21).
- El soporte se arma solo, con referencias al expediente: oficio PDF generado, contrato firmado, identificación, dictámenes técnico y jurídico y, en su caso, la minuta. Si falta alguno, se bloquea con la lista de faltantes.
- Sin contrato firmado, 409 (HU-23-CA-2).
- Tabla `solicitudes_pago`: `ministracion_id` (único), `estado` (`solicitada`, `pagada` o `vencida`), `solicitada_en`, `fecha_limite_pago` (5 días hábiles), `oficio_archivo_id`.

### HU-24 · Pago
- `finanzas` registra fecha, monto (igual al de la ministración, con `Decimal`), medio (`cheque` o `deposito`) y referencia. Exige que exista la CLABE (HU-19) si el medio es depósito.
- Una solicitud de pago no atendida dentro de 5 días hábiles se marca `vencida`, igual que en HU-08 (HU-24-CA-2), pero **aún se puede pagar**; queda el registro del retraso.
- Al pagarse la última ministración, la solicitud pasa a `pagada`. Ya no se puede editar la CLABE ni recalcular HU-22.

### HU-25 · Incumplimientos, suspensiones y bajas
- La Unidad Jurídica registra la incidencia: causa (catálogo constante, por ejemplo "no firmó en plazo", "cumplimiento menor al mínimo", "documentación falsa" u "otra"), descripción y **evidencia obligatoria**, de al menos un archivo (HU-25-CA-2). La decisión es `suspendida` o `baja`.
- La bandeja trae primero las `posible_incumplimiento` de HU-21.
- Una baja por incumplimiento agrega a la persona a `personas_incumplidas` (S4), así el siguiente dictamen jurídico la detecta. Es el enlace con HU-36.
- Las ministraciones no pagadas de una baja pasan a `canceladas` y su monto se libera para HU-35.

### HU-26 · Cierre del ejercicio
- Se cierra por convocatoria. Se bloquea si hay solicitudes de pago `solicitada` o `vencida` sin pagar, o casos en `posible_incumplimiento` o `suspendida` sin resolver (HU-26-CA-2).
- Consolida: beneficiarias, monto pagado, bajas, reintegros pendientes (solo se cuentan; HU-34 queda fuera) y lista de espera no atendida. Genera un PDF de resultados y pasa las `pagada` a `concluida`.
- Una vez cerrada, la convocatoria no admite más operaciones (409).

### HU-28 · Consultar mi resultado (decidido: con sesión y por folio)
- La solicitante inicia sesión y consulta escribiendo el folio o desde su lista de solicitudes.
- Un folio **ajeno** responde exactamente igual que uno inexistente: "No se encontró una solicitud con ese folio" (HU-28-CA-2). Así no se puede saber si un folio existe.
- Antes de publicar los resultados (HU-16) se ven solo el estado y los hitos (recibida, dictaminada, factible): ni puntaje ni posición. Después, el resultado (aprobada, lista de espera con su lugar, no aprobada o no procedente, cada uno con su motivo), el puntaje con su desglose y **los siguientes pasos**: firmar el contrato, registrar la CLABE, entregar el informe o esperar un lugar (HU-28-CA-1).
- Ruta: `GET /api/solicitudes/resultado?folio=...` y la pantalla `/mi-resultado`.

### HU-35 · Sustitución con la lista de espera
- Al haber una baja (HU-18 por plazo vencido o HU-25), `direccion_general` aplica la sustitución en la convocatoria: toma la **primera** de la lista de espera (por `orden_lista_espera`) cuyo monto quepa en el presupuesto liberado más el sobrante. Si la primera no cabe, se sigue con la siguiente, con la misma regla que en HU-14, y queda registrado.
- La elegida pasa a `aprobada` con un acuerdo nuevo y motivo "sustitución de <folio>", y entra al flujo de contrato (HU-17).
- Sin candidatas, responde "no hay candidatos en la lista de espera" (HU-35-CA-2).
- Se registra en `sustituciones` (`baja_solicitud_id`, `sustituta_solicitud_id`, `monto_liberado`, `aplicada_por_id`, `aplicada_en`). Los resultados ya publicados **no** se editan (HU-16-CA-5): la sustitución se ve en HU-28 y en el cierre.

## 4. Pruebas

- **Una prueba de punta a punta por programa** (`pruebas/test_flujo_completo.py`): parte de las ayudas de `Sprint4y5` (`hasta_contratada`, por ejemplo) y termina en `concluida`. Por roles: `direccion.restauracion` (solicitud de la 1.ª ministración) → `finanzas` (pago) → `delegacion.toluca` (verificación, con la ayuda de S5) → `direccion.restauracion` (solicitud de la 2.ª) → `finanzas` (pago) → `direccion.general` (cierre). En CC con 5 ha o menos hay una sola ministración, después de la verificación.
- **Camino de baja y sustitución:** una contratada no cumple → `unidad.juridica` la da de baja con evidencia → `direccion.general` sustituye → la sustituta llega a `aprobada` y recibe contrato.
- Pago vencido después de 5 días hábiles (con fecha controlada, sin `date.today()`); cierre bloqueado con pagos pendientes; HU-28 con folio propio, ajeno e inexistente, y antes y después de la publicación.
- CA-1 y CA-2 textuales del backlog en el docstring de cada prueba, más los extra que necesites a partir de CA-3.

## 5. Variantes por programa (documentadas, fuera de esta rama)

Quedan registradas para no perderlas. **No se construyen aquí.**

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

## 6. Terminado

- Todas las pruebas nuevas pasan, con las mismas 6 fallas ya conocidas como únicas fallas, y `npm run tipos` y `next build` sin errores.
- Documentación: `docs/flujos-completos/hu-23.md` a `hu-26.md`, `hu-28.md` y `hu-35.md`, `api.md`, `base-de-datos.md`, `decisiones.md` (incluida la nota de HU-24), la matriz de roles, el `README.md` y el `estado-del-repo.md`.
- Un guion de demostración que lleve una solicitud de un programa de la convocatoria a `concluida`, más el caso de baja y sustitución.
