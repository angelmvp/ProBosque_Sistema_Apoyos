# Decisiones y pendientes

## Decisiones tomadas
- Frontend React + Next.js; backend FastAPI; PostgreSQL en Docker con pgAdmin; todo local por ahora.
- Todo el código, nombres y documentación en español.
- Solo 4 roles. Región = Delegación Regional Forestal.
- Sesión de 30 minutos de inactividad.
- Una publicación puede contener varios archivos PDF, DOCX o XLSX. Cada archivo tiene tipo y etiqueta visible.
- Formatos descargables en `docs/formatos/` (.docx).
- Sin "masa forestal" ni sistemas externos; los módulos no se llaman entre sí.

## Por confirmar
- Nombres legales reales de los usuarios; las semillas usan personas ficticias identificables.
- Apellidos maternos reales y regla futura de edición de perfil.
- Dominio completo de etiquetas y permisos adicionales que no estén definidos por las HU actuales.
- Domicilio, teléfono y horario de las 9 delegaciones.
- Lista completa de municipios (la entregada es parcial).
- Formato FO-PB-520-B (falta); si el 502 aplica a Guardabosques.
- Fechas del sprint y responsables.
- Contraseñas reales y alta/recuperación de usuarios.

## Límites conocidos del Sprint 1
- Los usuarios y contraseñas son de prueba; la `CLAVE_SECRETA` del compose es de desarrollo.
- Expedientes y dictámenes son marcadores mínimos para demostrar roles.
- Los PDFs se guardan en disco local.
## Sprint 2

- Los programas habilitados para solicitud en línea son Capturando Carbono, Plantaciones Sustentables y Restauración Hidrológico-Forestal. PSAHEM queda catalogado, pero no se habilita.
- El asistente omite el paso FO-PB-520-B, el programa Guardabosques (el correo y el plazo de subsanación ya existen: ver HU-08).
- Prefolio al crear el borrador (`PRE-CC2026-01`) y folio al recibir (`CC2026-01`): consecutivo por programa y año de convocatoria, mínimo 2 dígitos. El expediente usa el mismo folio. La recepción genera el acuse PDF persistente.
- Una sola convocatoria activa por programa (409 al publicar si se traslapa) y un solo borrador por usuario; se solicita solo con convocatoria vigente.
- La revisión de la Delegación es por documento (✓/✗ con observación); se eliminaron los tres checks globales.
- El año de la convocatoria es el de su fecha de inicio de vigencia; de él salen el año de prefolio/folio y los tres años previos de refrendo.
- Los archivos de solicitudes aceptan PDF/JPG/PNG, máximo configurable de 10 MB (`TAMANO_MAXIMO_DOCUMENTO_MB`). Publicaciones conservan DOCX/XLSX.
- El backend valida tipo y firma real del archivo; PDF por `%PDF`, JPG por firma JPEG, PNG por firma PNG.
- Condiciones implementadas: identificación/CURP/propiedad para todos; documentos 5 y 6 para núcleo agrario; 7 para sociedad; documento 8 opcional; 9 para RHF; 10 para Capturando Carbono y mantenimiento navideño; 11 permanece no habilitado con PSAHEM.

### Por confirmar con PROBOSQUE / profesor

- Claves cortas de SAH, MFS y PEG (propuestas); si el límite de un borrador debe ser por usuario o por programa; formato exacto del prefolio (`PRE-CC2026-01` es propuesta).
- Tipo de persona «otro»: se muestran todas las personas como opcionales; dependencia exacta de PMF/certificado; si el código postal debe autocompletar domicilio.
- Con la convocatoria en Plantaciones Sustentables la diferencia de superficie se captura en «Otros»; en CC y RHF debe cuadrar exacto.
- Significado de «borrar la programación, dejarlo con cola» (nota del profesor, siguiente sprint).
- Domicilio, teléfono y horario de las 9 delegaciones; municipios fuera de la lista; FO-PB-520-B.

- Variantes finales del FO-PB-501-A, obligatoriedad legal de campos del 501/502 y representación digital de la firma.
- Confirmar si todos los campos impresos del 502 deben ser obligatorios; en esta versión son opcionales número interior, referencias, teléfono fijo y red social. Ambos apellidos son obligatorios.
- Requisitos adicionales según especie, tipo de persona, refrendo, modalidad o convocatoria; documento 8 se muestra como opcional y no bloquea.
- Comprobante de domicilio cuando la identificación no muestra domicilio; reglas definitivas para refrendos (por ahora no se implementa sustituir anexos por folio).
- El límite/formato de 10 MB es el valor de desarrollo pedido; confirmar límites oficiales y formatos con PROBOSQUE.
- Regla de redondeo y tratamiento de superficies; se exige que la suma de conceptos sea igual a la superficie total (tolerancia 0.0005 ha). PSAHEM mantiene año de convenio/observaciones como conceptos no habilitados.
- La pantalla de confirmación muestra el folio pendiente hasta recepción; validar el texto/estado final de acuse con operación.
- Enviar correo y establecer plazo de atención para documentos faltantes pertenecen a HU-08.

## HU-08 a HU-11 (2026-11-30)
- Los correos se guardan siempre en `notificaciones` y se envían por SMTP solo si hay servidor configurado; así el flujo funciona en local sin correo.
- El vencimiento del plazo se aplica al consultar y con un endpoint explícito; no se añadió un planificador porque todo corre en local. Un cron puede llamar `POST /api/seguimiento/vencimientos`.
- La etapa técnica se refleja en `expedientes.estado` (visita, polígono, dictamen) para no ensanchar los estados de la solicitud antes de recibirla.
- Se agregaron tres roles de prueba (Coordinador técnico, Técnico de campo, Técnico dictaminador) para separar permisos según los mockups HU-09, HU-10 y HU-11; la matriz de roles se regenera con `scripts/generar_matriz_roles.py`.
- Notificar a la persona no aprobada (HU-51), shapefile (HU-46) y traslapes entre programas quedan fuera de este alcance.
