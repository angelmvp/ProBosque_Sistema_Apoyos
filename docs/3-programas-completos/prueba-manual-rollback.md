#  Prueba manual de las pantallas rehechas contra los mockups (HU-17 a HU-26)
Cubre solo las pantallas del rollback: HU-17, 18, 20, 21, 22, 23, 24 y 26. Los mockups de referencia están en `mockupsIMG/Mockups_HTML/` (`HU17`, `HU17b`, `HU18`, `HU20`, `HU21`, `HU21b`, `HU22`, `HU23`, `HU24`, `HU26`). Lo que no coincida con el backend se anota en `docs/decisiones.md` y se migra después de esta prueba.

Contraseña de todos los usuarios: `Probosque2026!` · Portal <http://localhost:3000> · Los datos ya están cargados (escenario de demostración).

## Datos de partida

| Solicitud | Programa | Persona | Estado | Para qué sirve |
|---|---|---|---|---|
| 8 · `PS2026-02` | PS | `solicitante2` | aprobada, contrato `en_revision` (id 5) | HU-17 revisión |
| 9 · `PS2026-03` | PS | `solicitante3` | aprobada, contrato `liberado` (id 6) | HU-18 firma, HU-22 |
| 7 · `PS2026-01` | PS | `solicitante` | contratada, apoyo calculado, sin CLABE | HU-23 «al firmar», HU-24 |
| 2 · `CC2026-02` | CC | `solicitante2` | verificada, pago final por solicitar | HU-23 «tras la verificación» |
| 4 · `CC2026-04` | CC | `solicitante4` | contratada, apoyo, CLABE registrada, sin informe | HU-20, HU-21, HU-24 |
| 3 · `CC2026-03`, 10 y 11 | | | lista de espera | para obtener una aprobada sin contrato (paso 9) |

Ninguna solicitud está hoy «aprobada sin contrato», por eso la pantalla de elaboración (HU-17, primera vista) se prueba al final (paso 9).

## Pasos (en este orden)

**1. HU-17 · Revisión jurídica** · `unidad.juridica` · `/contratos` → solicitud 8 → Abrir (`/contratos/5`)
- [ ] Título «Revisión jurídica del contrato»; a la izquierda «Visor del contrato» con el PDF; a la derecha «Observaciones» y los botones «Devolver con observaciones» y «Liberar para firma». Al pie, «Verifica: HU-17-CA-1 · HU-17-CA-2».
- [ ] «Devolver con observaciones» sin texto: error. Con texto: el contrato pasa a `observado`.
- [ ] Entra como `direccion.restauracion`, abre `/contratos/5`: se ve «Convenio o contrato con el beneficiario», «Datos que se insertan» (beneficiario, monto, vigencia, plantilla) y el campo de actividades. Cambia el texto, «Guardar» y «Generar convenio» (queda `en_revision`).
- [ ] De nuevo `unidad.juridica`: «Liberar para firma». El contrato queda `liberado`.

**2. HU-18 · Firma** · `solicitante3` y `delegacion.toluca`
- [ ] `solicitante3` en `/solicitudes` → solicitud PS2026-03 → «Mi contrato» (`/solicitudes/9/contrato`): descarga el PDF y súbelo como «Contrato firmado» (el mismo PDF sirve para la prueba).
- [ ] `delegacion.toluca` en `/contratos/6`: título «Registro del convenio firmado»; «Documento firmado», «Fecha de firma» y «Firmantes». «Rechazar firma» sin motivo: error; con motivo, vuelve a `liberado`. Repite la subida y pulsa «Registrar firma»: queda `firmado` y la solicitud `contratada`.

**3. HU-22 · Cálculo del apoyo** · `finanzas` · `/apoyos`
- [ ] La solicitud 9 aparece por calcular. En `/apoyos/9`: «Desglose» (concepto, cantidad, tarifa, importe), «Monto total a pagar» y las ministraciones (PS: 70 % al firmar y 30 % tras la verificación). «Confirmar cálculo» lo guarda.
- [ ] `/apoyos/7`: ya calculado; se puede «Recalcular y confirmar» mientras no haya solicitud de pago.

**4. HU-23 · Solicitud de pago** · `direccion.restauracion` · `/pagos`
- [ ] En «Ministraciones por solicitar», la ministración 1 de PS2026-01 (al firmar) dice «Solicitar pago»; la 2 «Aún no cumple su condición».
- [ ] `/pagos/solicitar/4`: «Condiciones para solicitar el pago» (convenio firmado, datos bancarios, verificación, monto calculado), «Resumen» y los botones «Ver expediente» y «Solicitar pago». Pulsa «Solicitar pago»: regresa a `/pagos` y aparece en «Solicitudes de pago».
- [ ] Repite con CC2026-02 (`/pagos/solicitar/2`, tras la verificación).

**5. HU-24 · Pago** · `finanzas` · `/pagos`
- [ ] En «Solicitudes de pago» abre «Registrar pago» de PS2026-01 (`/pagos/registrar/…`): «Resumen del apoyo» (monto, verificación, cuenta, fecha límite) y «Registrar pago» (medio, referencia, fecha) con «Confirmar pago».
- [ ] Medio **Depósito** sin CLABE: error. Entra como `solicitante` y registra la CLABE en `/solicitudes/7/datos-bancarios`; vuelve a intentar: se registra.
- [ ] Paga CC2026-02 con **cheque**: queda `pagada` y la solicitud `pagada`.

**6. HU-20 · Informe de actividades** · `solicitante4` · `/solicitudes` → CC2026-04 → «Mi contrato»
- [ ] Aparece la tarjeta «Informe de actividades» con periodo, actividades, informe (PDF) y «Evidencia fotográfica». «Enviar informe» sin evidencia: error; con informe PDF y una foto: queda entregado. En una solicitud de PS la tarjeta no aparece.

**7. HU-21 · Verificación** · `delegacion.toluca` · `/verificaciones` → CC2026-04
- [ ] «Verificación de cumplimiento»: tres comprobaciones, observaciones, porcentaje y «Registrar verificación». Con 80 %: título «Minuta de verificación y solicitud de pago», «Minuta firmada» (PDF) y «Solicitud de pago» con «Cumple».
- [ ] (Opcional, deja un caso en `posible_incumplimiento`) con otra solicitud: 69 % en CC → «No cumple», sin solicitud de pago.

**8. HU-23/24 de CC2026-04 y HU-26 · Cierre** · `direccion.restauracion`, `finanzas`, `direccion.general`
- [ ] Solicita (HU-23) y paga (HU-24) la ministración de CC2026-04.
- [ ] Antes de pagarla, `direccion.general` en `/cierre` → convocatoria de Capturando Carbono: «Condiciones de cierre» dice «No cumple» y lista el bloqueo; «Cerrar el ejercicio» está deshabilitado.
- [ ] Con todo pagado: «Cumple», resumen en «Historial del trámite»; «Cerrar el ejercicio» pide confirmación, genera el PDF de resultados y las pagadas pasan a `concluida`.

**9. HU-17 · Elaboración (necesita una aprobada sin contrato)** · `unidad.juridica`, `direccion.general`
- [ ] Antes del paso 8, da de baja la solicitud 9 ya `contratada` (HU-25 en `/incumplimientos`, con evidencia) y reasigna el recurso (HU-35 en `/sustituciones`): una de las listas de espera de PS (10 u 11) queda `aprobada` sin contrato. En `/contratos`, «Aprobadas sin contrato» → elaborar → `/contratos/{id}`: se ve «Vista previa del documento», «Datos que se insertan», «Descargar borrador» y «Generar convenio».
- Si no quieres afectar la solicitud 9, haz el paso 9 con la 7 una vez terminados los pasos 4 y 5.

## Qué anotar
Marca cada casilla con fecha y quién probó. Si algo se ve distinto del mockup o el backend no lo permite, anótalo aquí: es la lista de migraciones por hacer. Acceso denegado: `/pagos` y `/cierre` con `solicitante`.
