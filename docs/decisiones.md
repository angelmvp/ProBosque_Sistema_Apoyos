# Decisiones y pendientes

## Decisiones tomadas
- Frontend React + Next.js; backend FastAPI; PostgreSQL en Docker con pgAdmin; todo local por ahora.
- Todo el código, nombres y documentación en español.
- Solo 4 roles. Región = Delegación Regional Forestal.
- Sesión de 30 minutos de inactividad.
- Una publicación puede contener varios archivos PDF, DOCX o XLSX. Cada archivo tiene tipo y etiqueta visible.
- Formatos descargables en `docs/formatos/` (.docx).
- Sin "masa forestal" ni sistemas externos; los módulos no se llaman entre sí.
- **Jerarquía para las pantallas y el comportamiento (2026-12-09):** 1) las correcciones del profesor, 2) los mockups del equipo (`mockupsIMG/Mockups_HTML/`), 3) lo que propongamos nosotros. Una corrección del profesor que se aparta del mockup es decisión tomada, no diferencia por confirmar; solo lo que proponemos sin mockup ni indicación del profesor queda por confirmar.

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

## HU-12 a HU-16 (Sprint 4, 2026-12-07)
- **D7:** el dictamen jurídico es binario (`procedente` o `no_procedente`). Con litigio, documentos sin validez, adeudo o listado de incumplidos siempre es `no_procedente` y exige motivo; la sanción PROFEPA no cambia el resultado y solo se aclara.
- **D8:** el comité lo opera `direccion.general` como Secretaría Técnica, con votos y quórum (presentes > la mitad de los activos). Los integrantes son cinco vocales y la Dirección General (ver «Correcciones recibidas a HU-15», 2026-12-14).
- **D9:** tres listados de resultados (aprobados, lista de espera, no procedentes) que se eligen al publicar; nombre censurado, sin motivos ni montos; una sola vez por convocatoria. Emitir el acta autoriza la publicación.
- **D10:** el dictamen técnico guarda `zona_prioritaria`, `sin_sobreposicion`, `primera_vez` y `observaciones_viabilidad` en `criterios`. **D14:** un dictamen técnico «no procede» deja la solicitud en `no_procedente`.
- La superficie apoyable del monto excluye los conceptos de preservación (RHF) y mantenimiento (PS) de los tres años previos; el puntaje usa la superficie total declarada.
- `unidad_juridica` y `finanzas` nacieron sin permisos; cada uno se asigna con su módulo. Los montos viajan como texto con dos decimales.
- **Pantallas contra mockups:** se compararon con `HU-11` a `HU-16` y se ajustaron etiquetas y columnas (ver `sprint-4/avance-sprint4.md`, sección 6). Lo que los mockups dejan «por confirmar» sigue así: criterios jurídicos, tabla de puntos, desempate y datos personales públicos.
- Pendientes con el área: superficie mínima de RHF (0.25 ha en el código frente a 0.5 ha según las RO), tabla de puntaje y valores del comité. Regla «una persona por núcleo» (HU-13): fuera de alcance.

## HU-17 a HU-26 (3 programas completos, entrega 1, 2026-12-07)
- **Constantes por confirmar con el área** (marcadas así en el código): vigencia del contrato (6 meses), calendario de ministraciones de PS y RHF (70/30) y de CC (100 % hasta 5 ha; 70/30 con más), topes de PS y RHF (50 ha), mínimos de cumplimiento (RHF 70 %, PS 100 %, CC 70 %) y plazos (10 días hábiles para firmar; 5 para pagar).
- **HU-24, quién paga:** en el backlog es de la Fiduciaria del FIPASAHEM (SAH) y no está marcada para CC, PS ni RHF. Para cerrar el ciclo, aquí registra el pago `finanzas`, solo con cheque. Pendiente con el área: quién paga en CC, PS y RHF.
- **HU-22, cálculo fijo:** el plan decía «recalculable hasta que exista un pago»; se fija desde la **primera solicitud de pago** para no dejar solicitudes apuntando a ministraciones que cambian. Al recalcular se conservan las filas de las ministraciones.
- **HU-22 solo con `contratada`:** cuando la solicitud avanza a `verificada` ya no se calcula; el flujo calcula justo después de la firma.
- **HU-26:** las solicitudes que se quedan en `aprobada`, `contratada` o `verificada` al cerrar no pasan a `concluida` y se cuentan como «sin concluir». Los reintegros pendientes solo se cuentan (HU-34 queda fuera).
- Una verificación por debajo del mínimo deja `posible_incumplimiento`; sin HU-25 (entrega 2) bloquea el cierre. El escenario de demostración no deja casos así.
- `scripts/generar_matriz_roles.py` no traía la descripción de `unidad_juridica` ni de `finanzas` y fallaba; se agregaron.

## HU-19, HU-25, HU-28 y HU-35 (3 programas completos, entrega 2, 2026-12-07)

Las pantallas se hicieron abriendo antes sus mockups (`HU19`, `HU25`, `HU28` y `HU35`). Todo lo que sigue es una **diferencia por confirmar** con el equipo.

**Diferencias contra los mockups**
- **HU-19:** el mockup no trae cobeneficiario y el plan lo tenía opcional: no se construyó. La carátula bancaria es **opcional** (el mockup la muestra sin decir si es obligatoria). La regla «el titular debe coincidir con el beneficiario del convenio» sigue por confirmar, como dice el mockup: no se valida.
- **HU-25:** el mockup ofrece tres acciones (Suspensión del pago, Requerimiento al beneficiario y Reintegro). Se construyeron **Suspensión del pago y Baja**, que son las del plan. El **reintegro** es HU-34 (fuera de esta rama) y el **requerimiento** no tiene plazos definidos: el propio mockup dice que acciones y plazos están por confirmar con jurídico. El catálogo de causas es el del plan (el mockup dice «catálogo por confirmar»).
- **HU-25, evidencia:** el mockup no tiene campo de archivo, pero el CA-2 del backlog la exige: se agregó «Evidencia» a la tarjeta de la causa.
- **HU-25, rol:** el mockup dice «Técnico verificador / Jurídico». Registra la **Unidad Jurídica** (como en el plan); la Delegación hace la verificación (HU-21) y de ahí nace el caso. La bandeja también la ven `direccion_general` y `direccion_restauracion`.
- **HU-28:** el mockup solo muestra folio, estado y siguiente paso. Se agregaron hitos, y después de publicar, resultado con motivo, puntaje con desglose, contrato, pagos y cierre, porque así lo piden el plan y el CA-1. El texto de error es el del plan («No se encontró una solicitud con ese folio.»), distinto del de la maqueta. «Datos personales visibles al consultar» sigue por confirmar: solo ve lo suyo.
- **HU-35:** el plan decía que se toma la primera candidata automáticamente; el mockup tiene un botón «Elegir» por candidata. Se hicieron las dos cosas: la primera que cabe viene preseleccionada y se puede elegir **otra que quepa, con motivo** (como en el comité). El mockup dice «Dirección de programa»: aplican `direccion_general` y `direccion_restauracion` (el plan solo decía `direccion_general`).

**Decisiones de diseño**
- **La sustitución no edita el acta ni los resultados publicados** (HU-16-CA-5). El plan hablaba de «un acuerdo nuevo»; en lugar de eso se guarda en `sustituciones` y el contrato de la sustituta toma de ahí su monto. La sustituta sigue figurando en lista de espera en lo publicado y HU-28 muestra la sustitución.
- **Presupuesto libre** de la sustitución = presupuesto de la convocatoria menos lo comprometido por las solicitudes vivas. Si la primera de la lista no cabe se sigue con la siguiente y queda como omitida.
- **Baja con pagos hechos:** el recurso liberado es lo aprobado menos lo ya pagado; lo pagado queda como reintegro pendiente (HU-34).
- **Levantar una suspensión** devuelve la solicitud a donde estaba; si venía de `posible_incumplimiento`, a `contratada` para verificarla de nuevo. El plan decía siempre `contratada`; así no se pierde una verificación favorable.
- **Pago detenido:** con la solicitud `suspendida`, `posible_incumplimiento` o en `baja`, no se solicita ni se registra pago (409), tampoco el ya solicitado.
- Una baja por HU-25 agrega a la persona a `personas_incumplidas` (CURP o RFC): el siguiente dictamen jurídico la detecta (HU-12) y HU-36 lo mantendrá.
- **Módulos nuevos:** M13 Incumplimientos y bajas, M14 Sustitución de beneficiarios (los números siguen a M12 Cierre; por confirmar con el equipo).
- Antes de publicar los resultados, HU-28 muestra «En evaluación del comité» para `aprobada`, `lista_espera` y `no_aprobada`, para no adelantar lo que se publica en HU-16.

## Rollback de pantallas a los mockups originales (HU-17 a HU-26, 3 programas completos, 2026-12-09)

Las pantallas de la entrega 1 se habían construido sin abrir los mockups del equipo. Se rehicieron contra `HU17`, `HU17b`, `HU18`, `HU20`, `HU21`, `HU21b`, `HU22`, `HU23`, `HU24` y `HU26`, **conservando la lógica y la API**. La entrega 2 (HU-19, 25, 28 y 35) ya se había hecho con sus mockups y no se tocó. Se prioriza la usabilidad y el diseño aprobado; si la prueba manual de los flujos muestra una desconcordancia con el backend, se hace la migración después de esa prueba. Todo lo siguiente es una **diferencia por confirmar**:

- **Datos que el mockup pide y el backend no guarda** (no se construyeron): HU-20 «Periodo», «Actividades realizadas» y «Superficie atendida» como captura (se muestran el vencimiento y las actividades del contrato, solo lectura; el contenido va en el PDF del informe); HU-22 fila «Descuentos o ajustes»; HU-24 «Comprobante»; HU-18 «Fecha de firma» editable y firmantes (se muestran, solo lectura).
- **HU-21:** las tres comprobaciones del mockup se guardan como texto en las observaciones; Cumple/No cumple lo determina el porcentaje de cumplimiento contra el mínimo del programa (el mockup tiene un selector).
- **HU-17:** se conserva el campo «Actividades del convenio» y «Guardar» (el backend las exige); «Generar convenio» guarda y envía a revisión jurídica.
- **HU-18:** se conserva «Rechazar firma» (lo piden los criterios de la historia).
- **HU-23/24:** el mockup es una pantalla por folio; se crearon `/pagos/solicitar/[id]` y `/pagos/registrar/[id]` y `/pagos` quedó como bandeja. La condición «Datos bancarios registrados» se muestra como «se exigen solo para pago por depósito», porque con cheque no hacen falta. Se agregó el medio de pago (cheque o depósito) que el mockup no trae.
- **HU-26:** el mockup cierra un expediente; el sistema cierra la **convocatoria** completa. Se usaron los rótulos del mockup («Condiciones de cierre», «Historial del trámite») sobre el cierre por convocatoria.
- **Bandejas** (`/contratos`, `/apoyos`, `/verificaciones`, `/pagos`, `/cierre`): los mockups no las traen y se conservan para llegar a cada folio.
- **Roles:** los mockups asignan roles distintos a los del sistema (HU-17 «Jurídico», HU-22 a 26 «Administración»); ver `docs/3-programas-completos/discrepancias-diagramas-usuarios.md`.

- **HU-01 a HU-10 no se compararon contra los mockups** en este rollback: son de los sprints 1 a 3 y ya estaban probadas. Lo único pendiente es la prueba manual del flujo completo de los 3 programas y las correcciones del profesor.
## Roles del ciclo de vida corregidos contra el backlog v5 (2026-12-09)

**Regla:** cuando el diagrama, el sistema o los mockups difieren del backlog, **manda `Backlog_PROBOSQUE_v5.xlsx`** (la versión de Google Drive, modificada el 2026-12-07; es más reciente que las copias locales). La única diferencia de contenido con la copia local está en HU-09: el rol dice «Delegación Regional Forestal (R06) y Coordinador de técnicos (nuevo RX)».

**Corregido:**
- **HU-17 (elaborar contrato), HU-23 (solicitud de pago) y HU-26 (cierre):** el backlog los asigna a la Dirección de Restauración y Fomento Forestal (R07). En los tres diagramas `*_conUsuarios.html` decían `direccion.general`; ahora dicen `direccion.restauracion`. En la tabla de trazabilidad, HU-13, 14 y 16 dicen «Dir. Restauración» en vez de «Dirección».
- **HU-26, permiso:** `cierre.ejecutar` solo lo tenía `direccion_general`; se agregó a `direccion_restauracion` (`backend/app/semillas/roles.py`). La Dirección General lo conserva, igual que en HU-17 y HU-23. La prueba `test_ciclo_de_vida.py` ahora cierra con `direccion.restauracion`.

**Diferencias por confirmar (el sistema no sigue al backlog; no se cambiaron porque las pantallas ya se hicieron así):**
- **HU-10 (polígono):** el backlog dice Delegación (R06); lo captura `tecnico.campo`.
- **HU-11 (dictamen técnico):** el backlog dice Dir. Restauración (R07); lo emite `tecnico.dictaminador`.
- **HU-15 y HU-35:** el backlog dice Comité (R10); los registra `direccion.general` como Secretaría Técnica.
- **HU-18:** el backlog no menciona que la Delegación valide la firma; el sistema la valida con `delegacion.toluca`.
- **HU-21, mínimo de CC:** el backlog da el 70 % como ejemplo de RHF y no fija un mínimo para CC; el sistema y el diagrama usan 70 % para CC.
- **Marcas de programa:** el backlog no marca para CC las historias HU-03, 13, 14, 24, 28 y 35, aunque el ciclo las usa (ya anotado en `estado-del-repo.md`).

## Correcciones del equipo a HU-04 y HU-05 durante la prueba manual (2026-12-09)

Pedidas por el equipo al revisar el paso 2 de la prueba manual de CC. **Se apartan de los mockups HU04b/HU04e** (ahí los campos son de texto libre); el equipo las aprueba en lugar de un mockup nuevo.

- **Catálogo de códigos postales (SEPOMEX):** tabla `codigos_postales` (migración `0012`), cargada desde `backend/app/servicios/catalogo/datos/codigos_postales.tsv.gz` (156,809 asentamientos, 32 entidades). Se extrajo de las tablas `cat_estados`, `cat_municipios` y `cat_colonias` de un volcado que pasó el equipo; **solo se tomaron esas tres tablas**, el resto del volcado no se copió. Los nombres de entidad se ajustaron a los del sistema («México» → «Estado de México», «Coahuila de Zaragoza» → «Coahuila», etc.). Tres municipios se nombran distinto que en nuestro catálogo y se resuelven con alias: Acambay de Ruíz Castañeda, Naucalpan de Juárez y Soyaniquilpan de Juárez. El catálogo no trae el tipo de asentamiento ni la «localidad» como ciudad.
- **Ruta nueva:** `GET /api/solicitudes/catalogos/codigos-postales/{cp}` → entidad, municipio y asentamientos.
- **Paso 1, datos del predio:** campo nuevo **«Código postal del predio»** (`datos_501.predio_codigo_postal`, opcional). Con él, «Población o localidad» se elige de una lista; si no aparece, «Otra (escribirla)». Si se captura, el CP debe existir y ser del municipio de la solicitud.
- **Paso 2, domicilio:** el **código postal va primero**: llena solos la entidad y el municipio (solo lectura) y la colonia y la localidad se eligen de la lista (o «Otra»). El backend rechaza un CP que no esté en el catálogo y acepta como municipio del Estado de México los de SEPOMEX además de los 79 del catálogo de regiones.
- **Paso 2, datos de la persona:**
  - **Tipo de identificación** es una lista: INE (credencial para votar) o CURP. Con INE se pide la **clave de elector** (18 caracteres, se valida el formato); con CURP el folio es la misma CURP.
  - **Fecha de nacimiento, sexo y entidad de nacimiento se deducen** de la CURP (o de la clave de elector si se eligió INE), solo por el formato de la clave, sin consultar ningún padrón. El campo **Sexo se quitó de la pantalla** (el mockup tampoco lo trae); el backend lo sigue guardando, tomado de la clave. Lógica en `backend/app/servicios/solicitudes/identidad.py` y `frontend/src/compartido/catalogos.ts` (deben cambiarse juntas). La clave de elector no trae el siglo: un año de dos dígitos que aún no llega se toma como 2000.
  - **Listas:** estado civil, grado de estudios, nacionalidad (países, México por defecto) y entidad de nacimiento (32 entidades + «Nacido(a) en el extranjero»). Valores por confirmar con PROBOSQUE.
  - **Texto de ejemplo** gris en nombres, apellidos y teléfonos (también los nombres del paso 1).
- **Autollenado:** usa un CP real del municipio de la solicitud, una clave de elector de ejemplo y los valores nuevos de las listas.
- **Solicitudes ya guardadas** con valores anteriores («Casado», «Mexicana») muestran la lista vacía y hay que elegir de nuevo; no se migraron los datos.

## Correcciones del equipo a los documentos de la solicitud, HU-05 y HU-06 (2026-12-09)

Las pidió el equipo después de revisar las correcciones anteriores en la prueba manual de CC. **Se apartan de los mockups HU05 y HU06**, que muestran todos los documentos con la etiqueta «Según tipo de persona»; el equipo las aprueba en lugar de un mockup nuevo.

- **Solo se muestran los documentos que aplican.** En los pasos 3 y 4 ya no aparecen atenuados los que no corresponden al tipo de persona ni al programa (por ejemplo, los de ejidos y comunidades o los de personas jurídicas colectivas para una persona propietaria). La recepción (HU-07) no cambia.
- **Representante legal (documento 8).** En el paso 3 se pregunta «¿Alguien hace este trámite en tu nombre como representante legal?» (`datos_501.representante_legal`: `si` o `no`). La respuesta se guarda al elegirla y es obligatoria para pasar el paso 3. Con «Sí» aparece el documento 8 y **es obligatorio**; con «No», no se muestra ni se pide. Antes se mostraba a todas las personas como opcional. Una solicitud enviada antes de este cambio no tiene la respuesta, así que el documento 8 ya no se le aplica.
- **El paso 3 ya no exige el FO-PB-502 (documento 3).** Ese documento se marca como entregado al validar el paso 2. El paso 3 lo pedía aunque no lo muestra, así que el error no se veía junto a ningún documento y el paso no avanzaba si el paso 2 no se había guardado. El envío sigue exigiéndolo.
- **Textos de ayuda más claros** en el documento 8 (poder notarial u otro documento que acredite a la persona representante) y en el 10, «Registro de plantación o constancia de trámite»: constancia de inscripción de la plantación en el Registro Forestal Nacional o, si aún no la tienen, el acuse de que el trámite está en proceso. **Por confirmar con PROBOSQUE** que ese es el registro que se pide.

## Cuautitlán en la Región I Toluca, solo para la prueba manual (2026-12-09)

El catálogo de municipios de la solicitud (`backend/app/semillas/catalogos.py`) solo trae los 79 que pasó el equipo; el Estado de México tiene 125. Para una prueba puntual se agregó **Cuautitlán** a la **Región I Toluca** (la misma Delegación que Almoloya de Juárez). **No es su Delegación real:** falta que PROBOSQUE confirme qué Delegación atiende cada uno de los 125 municipios y, con esa lista, corregir el catálogo.

## La persona solicitante descarga su solicitud llena en los formatos oficiales (2026-12-09)

Corrección del profesor: además del acuse, la persona debe poder ver «la solicitud» llena con el mismo formato oficial. El equipo eligió entregar el **Word oficial lleno**, en lugar de un PDF parecido o de convertirlo a PDF con LibreOffice.

- **Formatos:** las mismas plantillas que se descargan en blanco en HU-02 (`docs/formatos/`): **FO-PB-501-A Solicitud Única** y **FO-PB-502 Registro de Información**. Se llenan con los datos del asistente (pasos 1 y 2), el folio y la fecha de recepción si ya existen, y una X en los documentos entregados (hoja 2 del 501-A). Lo que corresponde a PROBOSQUE (firmas, sellos, observaciones, «Fecha del alta en el Programa») queda en blanco.
- **Ruta:** `GET /api/solicitudes/{id}/formatos/{fo-pb-501a|fo-pb-502}`, solo para la dueña de la solicitud. Lógica en `backend/app/servicios/solicitudes/formatos_llenos.py`: ubica las celdas por su posición en las tablas de la plantilla, así que **si el área cambia el formato hay que revisar ese archivo**.
- **Dependencia nueva:** `python-docx` en `backend/requirements.txt` (requiere `docker compose up --build`).
- **Pantallas (corrección del profesor; manda sobre el mockup):** en «Mis solicitudes» se agregan los enlaces «Solicitud Única (Word)» y «Registro de Información (Word)» a toda solicitud ya enviada. En la página de la solicitud (`/solicitudes/{id}/confirmacion`) se agrega la sección «Mi solicitud llena» con los dos botones de descarga.
- En Capturando Carbono y en Restauración Hidrológico-Forestal, el formato no tiene dónde anotar «beneficiado por otro programa»: ese dato solo aparece en el renglón de Plantaciones Sustentables.

## Correcciones del profesor a la recepción, HU-07 (2026-12-09)

Indicaciones del profesor durante la prueba manual de Capturando Carbono. Por la jerarquía (profesor, luego mockups del equipo, luego nosotros) son **decisiones tomadas**, aunque se aparten de los mockups HU07 y HU07b.

- **Acuse de recepción desactivado.** Se apaga con el interruptor `ACUSE_RECEPCION_ACTIVO` (`docker-compose.yml`, por omisión `false`) en lugar de borrarlo, por si hay que revertirlo: con `true` vuelve todo como estaba. Desactivado: al recibir la solicitud se asignan el folio y el expediente, pero no se genera el acuse; no se muestra a la persona solicitante («Mis solicitudes» y la página de la solicitud) ni a la Delegación (`/recepcion/{id}`), y las rutas del acuse de recepción responden 404. El acuse de envío (prefolio) sigue igual. Las pruebas automáticas activan el interruptor (`backend/pruebas/conftest.py`).
- **Cambia respecto al mockup:** HU07 mostraba «Acuse de recepción» y «Descargar acuse (PDF)» a la persona, y HU07b el botón «Generar folio y acuse» y la «Vista del acuse (PDF)». Ahora el botón dice «Generar folio», el título de la página de la persona dice «Solicitud recibida» y no aparecen las vistas del acuse.
- **Formatos llenos para la Delegación:** en la revisión de la solicitud (`/recepcion/{id}`), al final de la columna izquierda, debajo del FO-PB-502, la sección «Solicitud llena» descarga los mismos FO-PB-501-A y FO-PB-502 en Word que la persona solicitante. Ruta: `GET /api/recepcion/solicitudes/{id}/formatos/{fo-pb-501a|fo-pb-502}`, solo para la Delegación de la región.
- **Botones ✓/✗:** al pulsar «✗ No cumple» en un documento que estaba en ✓, el botón «✓ Cumple» deja de verse marcado mientras se captura la observación.
- **Visor con flechas:** en el «Visor del documento» de `/recepcion/{id}`, arriba a la derecha, unas flechas ← → recorren los documentos que subió la persona (en el orden del FO-PB-501-A) y muestran el nombre del requisito («3. Identificación oficial…»), no el del archivo. El nombre tiene su propio espacio, así que las flechas no se desplazan con nombres largos. El enlace «Ver en el visor» de cada documento sigue funcionando.
- **Aviso y regreso tras recibir:** en la sección «Recepción» de `/recepcion/{id}`, al generar el folio (o registrar faltantes) el aviso aparece ahí abajo, junto al botón: «Recepción registrada: folio generado. Folio CC2026-01.». Una vez recibida, la sección sigue visible con el folio y el botón «Regresar a solicitudes», que lleva a la bandeja de la Delegación (`/recepcion`).
- **Filtro por estado:** se pidió filtrar por recibida, aceptada o rechazada; la bandeja `/recepcion` ya filtra por estado (enviada, con faltantes, recibida, desechada), así que no se cambió.

## Corrección del profesor a las visitas técnicas, HU-09: cola FIFO con técnico automático (2026-12-09)

El profesor indicó durante la prueba manual: «para la parte de técnicos se puede hacer de manera automatizada; borrar la programación, dejarlo con cola». Por la jerarquía (profesor, luego mockups del equipo, luego nosotros) es una **decisión tomada**, aunque se aparte del mockup HU09.

- **Sin programación manual.** Se quitó «Programar visita» (folio, fecha, técnico y «Programar y notificar»). La API ya no tiene `POST /api/visitas` ni `GET /api/visitas/programables`.
- **Entrada a la cola:** cuando la Delegación genera el folio (HU-07), la solicitud entra sola a la cola de visitas. El expediente pasa a `en_visita` y la persona solicitante recibe un aviso de que su solicitud está en la cola, con el nombre del técnico que la atenderá. El aviso no lleva fecha.
- **Orden FIFO:** la cola sigue el orden del folio, que es el de recepción. La columna «Lugar» numera solo las visitas pendientes.
- **Técnico asignado:** se supone que los técnicos de campo no tienen región, porque todos trabajan para PROBOSQUE. Cualquiera atiende cualquier predio. Se asigna al que tiene menos visitas pendientes y, si empatan, al que lleva menos en total, así que se turnan.
  - Se agregó un segundo técnico de prueba, `tecnico.campo2` (Teresa Técnica Campo).
  - Si no hay técnicos activos, la solicitud se asigna la próxima vez que alguien consulte la cola. Así también entraron las solicitudes recibidas antes de este cambio.
- **Fecha:** ya no se captura. Se guarda la fecha de ingreso a la cola en `visitas.fecha_programada`, así que no hizo falta migración.
- **Visita no realizada:** se registra la causa y la solicitud regresa sola a la cola, en su lugar por folio, con una nueva asignación. Ya no espera a que el coordinador la reprograme.
- **Pantalla `/visitas`:** «Cola de visitas de campo».
  - Tiene dos filtros: estado (en cola, realizada, no realizada) y técnico asignado.
  - Columnas: lugar, folio / predio, ingreso a la cola, técnico asignado, estado y «Abrir».
  - El coordinador técnico ve todas las solicitudes con folio. Cada técnico ve solo las suyas. La Delegación ve las de su región.
- **Cambia respecto al mockup:** HU09 tenía el formulario «Programar visita» y la columna «Fecha». El diagnóstico (HU09b) no cambia.
- **Permisos:** el permiso `visitas.programar` del coordinador se conserva y ahora se describe como supervisión de la cola. La matriz de roles se regenera con `scripts/generar_matriz_roles.py`.

### Supuesto del equipo: reasignar una visita cuando falta el técnico (2026-12-09)

No lo pidieron el profesor ni el mockup: es un **supuesto nuestro, por confirmar**, para destrabar la cola cuando un técnico falta (enfermedad, permiso). No se lleva calendario de disponibilidad, porque las faltas son pocas.

- En `/visitas`, cada fila «En cola» tiene el botón **Reasignar**, que solo ve el coordinador técnico (`visitas.programar`). Con un clic, la visita pasa al otro técnico activo menos cargado, sin perder su lugar en la cola.
- Si no hay otro técnico disponible, no pasa nada: la visita sigue en cola con el mismo técnico y la pantalla lo avisa.
- Queda en la bitácora (`visita_reasignada`) y la persona solicitante recibe un aviso con el nombre del nuevo técnico.
- Ruta: `POST /api/visitas/{id}/reasignar`.

### Pantalla del diagnóstico ordenada según el mockup HU09b (2026-12-09)

El equipo pidió ordenar `/visitas/{id}` con el mockup aprobado HU09b (MK-09-2): título «Diagnóstico del predio», tarjeta «Formulario técnico» a la izquierda y tarjeta «Cierre de visita» a la derecha (evidencia fotográfica, «Guardar borrador» y «Cerrar visita»). Lo que se aparta del mockup lo pidió el equipo, así que es **decisión tomada**:

- **Catálogos:** «Accesibilidad al predio» sigue como lista de opciones del catálogo, no como texto libre como en el mockup. «Condición de la cobertura forestal» también sigue como lista.
- **Sin fecha:** no se captura «Fecha y hora de cierre» del mockup ni se muestra fecha de visita, por la cola FIFO. El sistema guarda solo la hora del cierre y la muestra al cerrar.
- **«No se realizó la visita por»:** no está en el mockup. Como en el camino normal la visita sí se hace, abajo de las dos tarjetas solo aparece el botón «No se realizó la visita». Al pulsarlo se despliega la causa («No se realizó la visita por») con «Cancelar» y «Registrar no realizada», que se activa al escribir la causa.
- El rótulo del rol dice «Técnico de campo» (el mockup decía Delegación Regional Forestal; los roles de técnicos se separaron antes, ver arriba).
- **Evidencias** (pedido del equipo): a lo más **3 por visita** (`MAX_EVIDENCIAS`; el backend rechaza la cuarta). Cada evidencia tiene **Borrar** mientras la visita está abierta (`DELETE /api/visitas/{id}/evidencias/{archivo}`, con confirmación y registro en la bitácora; el archivo se conserva en el almacenamiento). Al llegar a 3 se oculta «Adjuntar» y se muestra el aviso. Adjuntar o borrar no toca lo capturado en el formulario, y «Cerrar visita» guarda el diagnóstico antes de cerrar.
- **«Levantar el polígono»:** al cerrar la visita, la tarjeta «Cierre de visita» muestra este botón, que lleva a `/poligonos/{solicitud}` de esa misma solicitud (HU-10). Lo pidió el equipo para que el técnico no se quede sin saber qué sigue; no está en el mockup.

### Pantalla del polígono ordenada según el mockup HU10 (2026-12-09)

El equipo pidió que `/poligonos/{solicitud}` siga el mockup aprobado HU10: título «Captura del polígono del predio», tarjeta «Mapa del predio» a la izquierda con el polígono dibujado y los botones «Agregar vértice», «Deshacer» y «Cargar archivo de coordenadas», y tarjeta «Vértices» a la derecha con la tabla (#, latitud, longitud), «Superficie calculada», «Superficie declarada» y «Guardar polígono».

- **Mapa sin servicios externos:** el mockup dice «Sin conexión con sistemas externos: captura manual de coordenadas», así que no se usa un mapa en línea. El polígono se dibuja en la pantalla con los vértices capturados (sobre el fondo rayado del mockup) y se actualiza al escribir.
- **Superficie calculada al momento:** se calcula al capturar, con la misma fórmula del backend. Al guardar, el backend la vuelve a calcular y muestra si es elegible y si coincide con la declarada.
- Las latitudes y longitudes se escriben en la tabla de vértices. Se quitó el botón «Quitar» por fila, que no está en el mockup; «Deshacer» quita el último vértice.

### Cola de visitas: «Realizada · falta polígono» (2026-12-09)

Pedido del equipo: en `/visitas`, una visita realizada cuya solicitud todavía no tiene polígono (HU-10) se muestra como **«Realizada · falta polígono»** (etiqueta ámbar). El filtro de estado tiene esa opción aparte; «Realizada» queda para las que ya tienen polígono. Quien puede capturar polígonos ve en esa fila el enlace **«Levantar polígono»**. No es un estado nuevo en la base: se calcula con la visita (`realizada`) y si existe el polígono (`poligono_registrado` en la API de visitas).

### Corrección del profesor al polígono, HU-10: vértices marcados en un mapa (2026-12-09)

El profesor indicó que capturar latitudes y longitudes a mano es tedioso para el técnico: **los vértices se marcan en el mapa**. Es **decisión tomada** y reemplaza la nota «Sin conexión con sistemas externos: captura manual de coordenadas» del mockup HU10. El acomodo del mockup se conserva.

- **Mapa:** Leaflet (biblioteca libre, `leaflet` en `frontend/package.json`) con dos capas: imagen satelital de Esri (por omisión, para ver la cobertura del predio) y calles de OpenStreetMap. No requieren llave.
- **Centrado:** si ya hay polígono, el mapa se encuadra en él. Si no, busca la localidad y el municipio que declaró la solicitud (`poblacion_localidad` y municipio) con Nominatim de OpenStreetMap. Solo se envían esos nombres, sin datos personales. Si no hay resultado o conexión, se queda en el centro del Estado de México. La API `GET /api/poligonos/solicitudes/{id}` ahora devuelve `municipio`, `localidad` y `predio`.
- **Captura:** cada clic en el mapa marca el siguiente vértice (llena la primera fila vacía de la tabla o agrega uno). Los vértices se pueden arrastrar para ajustarlos. La tabla de la derecha se llena sola y se puede seguir escribiendo en ella o cargar un archivo CSV/TXT. «Deshacer» quita el último vértice.
- La superficie calculada se actualiza con cada vértice. Las validaciones del backend (mínimo 3 vértices, dentro de México, sin cruces, coincidencia con la declarada) no cambian.
- **Zonas de la solicitud** (pedido del equipo): el mapa muestra dos zonas, cada una con su casilla para mostrarla u ocultarla. No capturan clics, así que se marcan vértices encima.
  - **Municipio** (azul, borde punteado): el límite del municipio de la solicitud. Es una ayuda extra, porque los municipios son muy grandes.
  - **Zona cercana** (naranja): un área más chica donde empezar a buscar el predio, con los datos de la solicitud. En orden: la localidad declarada (`poblacion_localidad`), con su límite si OpenStreetMap lo tiene o, si solo tiene su punto, un radio según el tipo de lugar (de 0.4 km para una ranchería a 4 km para una ciudad); si no, el área aproximada del código postal del predio (`predio_codigo_postal`). Solo se aceptan asentamientos (no oficinas o clínicas con el mismo nombre) y que caigan dentro del municipio. Si no se encuentra, la pantalla lo dice y el mapa abre en el municipio.
  - El mapa abre encuadrado en la zona cercana; sin ella, en el municipio. Si ya hay polígono, en el polígono.
  - Las busca el backend (`GET /api/poligonos/solicitudes/{id}/zona`, que devuelve `municipio` y `cercana`; servicio `servicios/seguimiento/zona.py`) y guarda en memoria las respuestas. Solo se envían nombres de lugar y el código postal del predio.
  - Con los datos de prueba: `CC2026-01` («San Miguel de Prueba», sin código postal del predio) y `CC2026-02` («Cuautitlán Centro», el código postal 54800 cae en Cuautitlán Izcalli) solo tienen el municipio; `CC2026-03` tiene la zona del código postal 50900.
- **Validación de la zona apagada** (pedido del equipo, como el acuse de recepción): el interruptor `VALIDAR_ZONA_PREDIO` (`docker-compose.yml`, por omisión `false`) decide si el polígono debe quedar dentro del municipio. Apagado, no se revisa. Con `true`, cada vértice fuera del municipio se rechaza al guardar y la pantalla lo avisa. Si el municipio no se pudo consultar, no se bloquea la captura.
- **Borrar vértices** (pedido del equipo): «✕» en cada fila de la tabla, clic derecho sobre el vértice en el mapa y el botón «Borrar todos» (pide confirmación). Los demás vértices se renumeran. Esto reemplaza la nota anterior que quitaba el botón «Quitar» por fila.
- **Polígono antes de cerrar la visita** (decisión del equipo, 2026-12-09): el backend deja guardar el polígono aunque la visita siga en cola. Se deja así mientras no se pida lo contrario. Si después se cierra la visita, el expediente se queda en `poligono_registrado` y no regresa a `diagnosticado`. El dictamen técnico (HU-11) sí exige la visita cerrada, así que no se puede avanzar sin ella.
- **Fin del trabajo del técnico de campo** (pedido del equipo): al guardar un polígono elegible, la pantalla cambia a una confirmación «Polígono levantado · En espera del dictamen técnico». Dice que la parte del técnico de campo en esa solicitud terminó y que sigue el dictamen técnico (HU-11) del técnico dictaminador. Muestra folio, predio, superficies y estado del expediente, con «Regresar al inicio» (`/inicio`), «Ver mi cola de visitas» y «Corregir el polígono», que vuelve a la captura mientras no haya dictamen. Si el polígono sale no elegible, se queda en la captura con el motivo.
- **Requiere internet** en el navegador para ver el mapa. Sin conexión, la captura escrita o por archivo sigue funcionando.
- Después de bajar este cambio, el contenedor del frontend necesita reinstalar dependencias: `docker compose up --build -d -V` (o `docker compose exec frontend npm install`).

### HU-10.5: la Delegación valida el polígono antes del dictamen técnico (corrección del profesor, 2026-12-09)

El profesor indicó que, después de que el técnico de campo levanta el polígono, la Delegación Regional Forestal (en la prueba, `delegacion.toluca`) lo revisa y lo **valida**. Solo entonces pasa al técnico dictaminador. Es **decisión tomada**. No hay HU en el backlog ni mockup: se le llama **HU-10.5** (módulo M04 Polígonos).

- **Qué valida la Delegación** (acordado con el equipo; distinto del dictamen técnico, que ya revisa zona elegible, vegetación, otro pago ambiental, viabilidad, superficie y evidencia):
  1. El polígono cae en la región de la delegación y en el municipio declarado.
  2. El trazo corresponde al predio real: no se sale a caminos, zona urbana ni cuerpos de agua.
- **Acciones:** «Validar polígono» exige los dos puntos y deja el expediente en `poligono_validado`. «Devolver al técnico de campo» exige observaciones y deja el expediente en `poligono_devuelto`. El técnico ve las observaciones en `/poligonos/{solicitud}`. Al guardar el polígono corregido vuelve a `poligono_registrado`, pendiente de validar. Corregir un polígono ya validado también lo regresa a pendiente. Con el dictamen técnico emitido ya no se valida.
- **Cola de visitas:** si la Delegación devuelve el polígono, en `/visitas` esa visita sale como **«Polígono devuelto»** (etiqueta roja; opción aparte en el filtro), con el enlace «Corregir polígono» para quien captura polígonos. Al guardar la corrección vuelve a «Realizada». Lo pidió el equipo. No se agregó constancia en PDF ni la validación en el dictamen técnico: no se pidieron.
- **Efecto en el dictamen (HU-11):** mientras no esté validado, el expediente sale «Incompleto» en `/dictamenes`, con el pendiente «Falta que la Delegación valide el polígono» (o «…devolvió el polígono…»), y no se puede emitir.
- **Interruptor** `VALIDACION_POLIGONO_ACTIVA` (`docker-compose.yml` y `.env.ejemplo`; patrón del acuse de recepción). Por omisión `true`. Con `false` el polígono pasa directo al dictamen como antes, y la pantalla de la Delegación solo muestra el polígono.
- **Datos:** migración `0014`, con columnas nuevas en `poligonos`: `validacion` (pendiente, validado o devuelto), `zona_correcta`, `trazo_correcto`, `observaciones_validacion`, `validado_por_id` y `validado_en`. Los polígonos con dictamen técnico ya emitido se marcaron `validado`, con la nota «Dictaminado antes de la validación de la Delegación (HU-10.5)», para no mover las solicitudes que ya van en la priorización. Permiso nuevo `poligonos.validar`, solo para la Delegación Regional. API: `POST /api/poligonos/solicitudes/{id}/validacion`.
- **Pantalla (diferencia por confirmar con el equipo, no hay mockup):** la Delegación entra por «Polígonos» (`/poligonos`), con la columna «Validación de la Delegación» y el enlace «Validar». La pantalla de validación reutiliza el acomodo del mockup HU10: a la izquierda el mapa del predio en solo lectura, con municipio y zona cercana; a la derecha la tarjeta «Validación de la Delegación», con quién lo levantó, superficies, los 2 puntos como casillas, observaciones y los dos botones. Si el equipo hace el mockup, se ajusta.
- **Pruebas:** `HU-10.5-CA-1` (valida y pasa al dictamen), `HU-10.5-CA-2` (devuelve y el técnico corrige) y `HU-10.5-CA-3` (desactivada) en `pruebas/test_hu08_a_hu11.py`. Las ayudas de las pruebas y el escenario de demostración (`flujo_demo.py`) ahora validan el polígono antes del dictamen.

### HU-10.5: datos, documentos y expediente al validar el polígono (corrección del profesor, 2026-12-14)

El profesor indicó que quien valida el polígono debe tener acceso a los documentos pertinentes de la solicitud. Es **decisión tomada**; no hay mockup y se reutiliza el acomodo de los documentos del dictamen jurídico (HU12).

- En `/poligonos/{solicitud}`, la Delegación ve los datos registrados (solicitante, CURP, identificación, teléfono, correo, domicilio, predio y su ubicación), un visor con la identificación y los documentos del predio (propiedad o posesión, acta de incorporación, registro de plantación, proyecto técnico y certificado de manejo, los que apliquen) y el botón «Ver expediente».
- Los datos personales y los archivos solo se entregan con el permiso `poligonos.validar`, y solo de la propia región.
- Prueba: `HU-10.5-CA-4` en `pruebas/test_hu08_a_hu11.py`.

### Archivos JPG sin validación de firma (2026-12-09)

En la prueba manual, la evidencia fotográfica de la visita (HU-09) rechazaba archivos `.jpg` con «El archivo no tiene una firma JPG válida»: eran imágenes con extensión `.jpg` cuyo contenido interno no empieza con la firma JPEG (fotos de celular o descargadas, que suelen venir en otro formato). El equipo pidió **quitar esa validación** (decisión tomada).

- Aplica a todo archivo `.jpg` o `.jpeg` que se sube al sistema: evidencias, documentos de la solicitud y archivos de convocatoria (`servicios/archivos/almacenamiento.py`).
- Se siguen validando la extensión, el tamaño y la firma de PDF, PNG, DOCX y XLSX.

## Pantalla del dictamen técnico ordenada como el mockup HU11 (2026-12-09)

El equipo pidió **conservar todos los campos** de `/dictamenes/[id]` y ordenarlos como el mockup HU11 (decisión tomada):

- Encabezado «HU-11 · Rol: Técnico dictaminador · Folio …» y título «Dictamen técnico».
- Dos columnas. A la izquierda, «Criterios técnicos (por confirmar con el programa)» con las 4 casillas del mockup; a pedido del equipo, las dos automáticas (superficie y evidencia fotográfica) van arriba y después zona elegible y vegetación. A la derecha, «Resultado» con Dictamen (lista Procede / No procede), Observaciones y los botones «Guardar borrador» y «Emitir dictamen».
- «Superficie coincide» y «Evidencia fotográfica» se calculan del polígono y de la visita: **no son casillas** (pedido del equipo), se muestran como renglones con Sí/No.
- Campos que no trae el mockup y se conservan: «El predio ya recibe otro pago por servicios ambientales» (en los criterios técnicos), la sección «Viabilidad (se usa en el puntaje)» debajo de los criterios (D10) y «Fundamento» en «Resultado», porque es obligatorio para emitir.

Después, el equipo pidió que el dictaminador **compare ahí mismo** lo declarado con lo levantado, sin amontonarlo (decisión tomada). Antes de los criterios hay tres secciones separadas:

- **Comparación: solicitud contra polígono levantado.** Mapa satelital de solo lectura con el polígono capturado, el municipio y la zona cercana, y una tabla «En la solicitud» contra «Levantado en campo»: superficie (con diferencia y Sí/No), municipio (polígono elegible), localidad, código postal y predio.
- **Visita técnica:** técnico, fecha de cierre, cobertura, accesibilidad y las fotos de evidencia en miniatura (se abren en otra pestaña).
- **Comentarios de las revisiones:** la observación de la recepción (Delegación, HU-07) y las observaciones del diagnóstico de la visita (HU-09).

El backend agrega esos datos a `GET /api/dictamenes/solicitudes/{id}` (`contexto.declarado`, `contexto.recepcion` y la visita con técnico, cierre y evidencias). El mapa reutiliza el de HU-10 en modo solo lectura.

Junto al campo Dictamen se muestra la regla del otro pago ambiental (pedido del equipo): «si el predio ya recibe otro pago por servicios ambientales, el dictamen no puede proceder: se emite como "No procede"». Si la casilla está marcada, el aviso se resalta en rojo y el resultado queda fijo en «No procede» (ya lo hacía el backend, HU-11-CA-2).

Después el equipo pidió juntar esas tres secciones en **un solo panel, «Revisión del expediente»**: los comentarios de las revisiones a la izquierda, y la comparación (mapa y tabla) y la visita técnica a la derecha. Debajo siguen los criterios y el resultado del dictamen.

Para que la tabla de comparación se lea con holgura, la pantalla del dictamen usa hasta 1600 px de ancho (el resto del portal sigue en 1100 px) y la tabla ocupa un poco más que el mapa.

## Pantalla del dictamen jurídico ordenada como el mockup HU12 (2026-12-09)

El equipo pidió acomodar `/juridico/[id]` como el mockup HU12 (decisión tomada). No cambia el backend ni las reglas de D7.

- Encabezado «HU-12 · Rol: Jurídico · Folio …» y título «Dictamen jurídico».
- Dos tarjetas lado a lado, con las mismas proporciones del mockup. A la izquierda, «Revisión de acreditación legal (por confirmar)» con las casillas y, al final, «Dictamen técnico previo: Procede». A la derecha, «Resultado» con Dictamen (lista Procede / No procede), «Fundamento y observaciones» y los botones «Guardar borrador» y «Emitir dictamen».
- Como en el mockup, hay **un solo campo «Fundamento y observaciones»**, que se guarda como el motivo (sigue siendo obligatorio). El campo de observaciones solo aparece cuando se quita una marca que el sistema precargó del catálogo de incumplidos, porque el backend exige explicar esa corrección.
- **Diferencias que se conservan:** las casillas son impedimentos y no acreditaciones en positivo (D7, por confirmar con el área), y la casilla de sanción PROFEPA va en la tarjeta de la izquierda aunque el mockup no la trae, porque HU-13 la usa en el puntaje. El aviso de coincidencias en el catálogo de incumplidos se muestra arriba de las tarjetas solo cuando hay alguna.

### Acreditaciones legales y documentos del expediente en el dictamen jurídico (2026-12-09)

Después de verla, el equipo pidió (decisión tomada):

- **Las 4 acreditaciones del mockup se agregan** a los impedimentos, que se quedan porque son los que impiden: «Acreditación de propiedad o posesión vigente», «Identidad del solicitante coincide con la documentación», «Representación legal acreditada (persona moral, ejido o comunidad)» y «Sin controversia registrada sobre el predio». Se guardan en `dictamenes_juridicos` (migración `0013`) y salen en el PDF.
- **Regla:** para emitir «Procede» deben estar marcadas todas las acreditaciones que aplican y ningún impedimento; si falta alguna, el backend responde 422 (`campo: acreditaciones`). La representación legal solo aplica si la solicitud tiene alguno de sus documentos (6, 7 u 8); si no, se muestra «No aplica».
- **Documentos legales a la vista**, como en el dictamen técnico: arriba de las tarjetas, la lista agrupada por acreditación (identidad: 1 y 2; propiedad: 4 y 5; representación: 6, 7 y 8) con un visor y flechas. Ruta nueva `GET /api/juridico/solicitudes/{id}/documentos/{clave}/archivo` (permiso `juridico.ver`).
- Después: el visor quedó a la mitad de alto (35 % de la pantalla) y todo el renglón de cada documento es clickeable para abrirlo en el visor.
- **Dictámenes emitidos:** `/juridico` muestra, debajo de la bandeja, la tabla «Dictámenes emitidos» (folio, programa, municipio, resultado, sanción PROFEPA y fecha), con «Ver» para abrirlos en solo lectura con su PDF. Ruta nueva `GET /api/juridico/emitidos` (`juridico.ver`). La bandeja `/pendientes` no cambia (HU-12-CA-3). No hay mockup de la bandeja: lo pidió el equipo.
- «Sin controversia registrada sobre el predio» y el impedimento «El predio tiene litigio o conflicto» se parecen; se dejan los dos mientras el área no diga otra cosa.

## Pantallas de priorización, comité y resultados acomodadas como los mockups HU13 a HU16b (2026-12-09)

Antes de los pasos 7 a 9 de la prueba manual de CC se compararon las pantallas con sus mockups. En el Sprint 4 solo se habían ajustado rótulos y columnas, no el acomodo. Se rehicieron **sin cambiar la lógica ni la API**:

- **HU-13 (`/priorizacion`, mockup HU13):** la bandeja de convocatorias se cambió por los selectores **Programa** y **Convocatoria**; «Calcular prioridad» arriba a la derecha; tabla con Orden, Folio / solicitante, **un criterio por columna** (con su máximo; el dato y su origen en el texto emergente), Puntaje total y Estado. `?convocatoria=<id>` la deja elegida.
- **HU-14 (`/priorizacion/{id}`, mockup HU14):** pantalla aparte con dos tarjetas: «Solicitudes ordenadas por puntaje» (Orden, Folio, Puntaje, Resultado y la nota de desempate) y «Presupuesto» (presupuesto disponible, monto acumulado, solicitudes dentro del corte y «Enviar a aprobación»). Monto, presupuesto restante y motivo de cada una quedan en un desplegable.
- **HU-15 (`/comite/{id}`, mockup HU15):** tabla Folio / solicitante, Técnico, Jurídico, Puntaje y Decisión con botones **Aprobar / Rechazar** y un solo cuadro de **Motivo** (el del renglón elegido). Con el jurídico pendiente dice «Disponible al emitirse ambos dictámenes».
- **HU-15 (`/comite/{id}/acuerdos`, mockup HU15b):** pantalla nueva con las tres tarjetas (Aprobados, En lista de espera, No procedentes) con su conteo y «Autorizar publicación de listados», que **emite el acta** (pide confirmación). Ya emitida, muestra el acta.
- **HU-16 (`/resultados/{id}`, mockup HU16):** la vista previa se carga al abrir la pantalla, en **una sola tabla** Folio / Beneficiario / Resultado.
- **HU-16 (`/resultados`, mockup HU16b):** selector **Programa** y una sola tabla pública; la descarga del PDF va debajo. Ya publicada, `/resultados/{id}` se ve igual. Se quitó la columna «Fecha de solicitud».

**Lo que el mockup no trae y se conserva** (en un lugar secundario):
- Botón «Lista de espera» junto a Aprobar / Rechazar (D9: lo usan la sustitución y HU-35).
- Fecha de la sesión, asistencia y votos, en un desplegable «Sesión del comité» (D8: el acta exige quórum). «Guardar» guarda decisiones, sesión y votos juntos.
- «Generar / Regenerar propuesta» en HU-14 (sin propuesta no hay corte).
- Casillas para elegir qué listados se publican en HU-16 (D9).
- Enlace «Por publicar» en `/resultados` para la Dirección.

**Resuelta (corrección recibida por el equipo, 2026-12-14):** como en el mockup HU14, el presupuesto disponible se **captura** en la propuesta. Botón «Recalcular corte»; «Enviar a aprobación» se apaga si hay un monto escrito sin recalcular. Se guarda como el monto autorizado para el corte (lo recibe el comité, HU-15) y queda en la bitácora; el presupuesto publicado de la convocatoria no cambia. Regenerar la propuesta regresa al presupuesto publicado. Interruptor `MONTO_CORTE_EDITABLE=true`: con `false` vuelve a ser de solo lectura en HU-14 (el campo del comité no depende de él).

## Pendiente para el profesor: ajuste manual de la propuesta de priorización, HU-14 (2026-12-10)

**Decisión pendiente, no implementada.** Al probar el paso 7 de CC, el equipo propuso que la Dirección pueda mover a mano las solicitudes de la propuesta, porque HU-14 pide «ordenar las factibles por puntaje, asignar apoyos hasta agotar el presupuesto y mantener la lista de espera y la de insuficiencia presupuestal». Hoy el corte es automático: orden por puntaje, desempate por fecha de registro y folio, y lo que no cabe por cupo o por presupuesto pasa a lista de espera. Lo único que hay es «Regenerar propuesta».

Lo que se propone:
1. **Reordenar a mano** (arrastrar o subir y bajar): por ejemplo, subir `CC2026-06` (40 puntos, $24,000) arriba de `CC2026-01` (60 puntos, $40,000). El corte se recalcula con el orden nuevo y la que baja pasa a lista de espera. No choca con ninguna regla.
2. **Meter una solicitud fuera de cupo** si sobra presupuesto: choca con **HU-15-CA-4**, porque el comité no emite el acta si las aprobadas superan los cupos de la convocatoria.
3. **Mostrar aparte** la lista de espera por cupo y la de insuficiencia presupuestal. Hoy se distinguen solo por el motivo en el desplegable.

Preguntas para el profesor: ¿se permite alterar el orden que da el puntaje?, ¿se exige un motivo por escrito?, ¿se pueden rebasar los cupos? Y, si es así, ¿se relaja HU-15-CA-4?

La propuesta de CC ya se envió al comité sin ajustes (paso 7), así que lo que se decida aplica a las siguientes convocatorias o a una nueva vuelta de la prueba.

## Correcciones del equipo a HU-18, HU-20 y HU-21 (fase de cumplimiento de CC, 2026-12-10)

Al recorrer a mano la fase de cumplimiento del diagrama de CC, el equipo pidió:
- **HU-18 (`/contratos/{id}`, registro del convenio firmado):** se quitó el recuadro «Fecha de firma». Era de solo lectura y salía vacío mientras la firma no se validaba.
- **HU-20 (informe de actividades):** ya no está dentro de «Mi contrato» (`/solicitudes/{id}/contrato`). Ahora aparece al final de «Mi resultado» (`/mi-resultado`) como «Subir informe de actividades», con los mismos campos del mockup HU20. Solo aparece en CC, con el contrato firmado. El mockup no dice dónde va la pantalla, así que esto no lo contradice.
- **HU-21 (`/verificaciones/{id}`):** se agregó la tarjeta «Informe del beneficiario» del mockup HU21, que faltaba. Trae el periodo, la fecha de entrega, el número de evidencias, el visor del PDF del informe y las evidencias (miniaturas si son imágenes). Para eso hay dos rutas nuevas, protegidas con `cumplimiento.verificar` y la región: `GET /api/cumplimiento/solicitudes/{id}/informe` y `GET /api/cumplimiento/solicitudes/{id}/informe/archivos/{archivo_id}`. Esta última solo sirve el PDF del informe y sus evidencias.

## Corrección del equipo a HU-20: de 1 a 3 fotos y visor del informe en «Mi resultado» (paso 13 de CC, 2026-12-10)

En la prueba manual del paso 13, el equipo encontró que solo se podía cargar una imagen y que el informe no tenía visor. **Decisión tomada:**
- **Evidencia fotográfica de 1 a 3 fotos**, como las ranuras «Foto 1», «Foto 2» y «Foto 3» del mockup HU20, con su botón «+ Agregar». Cada foto se ve en miniatura y se puede quitar (×). «+ Agregar» acumula fotos (antes, elegir otra reemplazaba la anterior) y se desactiva al llegar a 3. El backend también lo exige: más de 3 fotos o un archivo que no sea JPG o PNG se rechazan con 422 (`MAX_EVIDENCIAS_INFORME` en `app/servicios/cumplimiento/servicio.py`).
- **Visor del informe.** Antes de enviar, muestra la vista previa del PDF que se eligió, sin subirlo. Ya entregado, muestra el PDF con «Ver en otra pestaña» y «Descargar», y arriba van las miniaturas de las fotos. Para eso hay una ruta nueva para la persona beneficiaria, `GET /api/solicitudes/{id}/informe-final/archivos/{archivo_id}`, que exige ser la dueña de la solicitud y sirve solo el PDF del informe o sus fotos. `GET /api/solicitudes/{id}/informe-final` trae ahora también `archivo_id` y `fotos`.
- **Dos columnas en `/mi-resultado`** cuando aplica el informe (CC con contrato firmado): a la izquierda la consulta y el resultado, y a la derecha «Subir informe de actividades» con el visor debajo, para ver los dos paneles en la misma pantalla. La página se ensancha a 1400 px, igual que «Mi contrato». Si no aplica, la página sigue centrada como el mockup HU28.
- Prueba nueva (sin correr): `test_hu20_ca1_maximo_tres_fotos_y_visor_propio`.
- **Las mismas ranuras en la visita técnica (HU-09, pedido del equipo).** Al equipo le gustó la carga de fotos de HU-20 y pidió usarla donde ya se subían imágenes. Quedó como componente compartido, `compartido/RanurasFotos.tsx`. En `/visitas/{id}` reemplaza la lista «Evidencia 1… · Borrar» y el selector «Adjuntar»: las fotos van en miniatura, en 3 ranuras con «+ Agregar». En la visita cada foto se sube en cuanto se agrega, como antes; la × la borra (pide confirmación) y la miniatura abre la foto. El máximo de 3 ya existía. La pantalla ahora solo deja elegir JPG o PNG, aunque el backend de la visita sigue aceptando PDF. Si una evidencia anterior es PDF, la ranura muestra su nombre. El mockup HU09b solo trae un campo de archivo.
- **Las mismas ranuras en los incumplimientos (HU-25, pedido del equipo, 2026-12-10).** En `/incumplimientos/{id}`, la evidencia obligatoria va en 3 ranuras «Evidencia 1-3» con «+ Agregar» y ×. Sigue aceptando **fotos o PDF**: el PDF se muestra en la ranura con su nombre (el componente recibe `aceptar` y `rotulo`). Antes no había máximo; ahora el backend rechaza más de 3 archivos con 422 (`MAX_EVIDENCIAS` en `app/servicios/incidencias/servicio.py`). Prueba nueva (sin correr): `test_hu25_ca2_evidencia_de_uno_a_tres_archivos`. El mockup HU25 no trae el campo de evidencia; lo pide HU-25-CA-2.
- Para la prueba manual no hay un FO-PB-509-A oficial: no está en el Drive, las Reglas de CC 2026 solo lo nombran y no se encontró en la web. Se usa una muestra con los datos de CC2026-01 (carpeta local `Pruebas Probosque/InformeFinal`).

## Corrección del equipo a HU-15: el comité consulta la solicitud y el expediente (2026-12-10)

En la prueba manual del paso 8 de CC, el equipo pidió que el comité revise cada solicitud antes de aprobarla, como la Delegación en HU-07, y no solo vea la lista. **Decisión tomada:**
- En `/comite/{id}` (mockup HU15), la tabla tiene una columna **«Consultar»** a la derecha con dos botones por renglón: **«Ver solicitud»** y **«Ver expediente»**. El mockup no trae esta columna; la pidió el equipo.
- **«Ver solicitud»** abre la pantalla de HU-07 (`/recepcion/{id}?lectura=1&volver=/comite/{id}`) en **solo lectura**. Muestra los datos de la persona, el FO-PB-501 y el FO-PB-502, la descarga de los formatos llenos en Word, los documentos con su ✓/✗ de la recepción y el visor. No muestra los botones ✓/✗ ni la sección «Recepción». La flecha regresa a la aprobación.
- **«Ver expediente»** abre `/expedientes/{id}?volver=/comite/{id}`. Ahí están los documentos presentados y generados (diagnóstico, dictámenes, acuses), en solo lectura.
- **Backend:** las consultas de la recepción (`GET /api/recepcion/solicitudes/{id}`, el archivo de cada documento, los formatos llenos y el acuse de envío) aceptan `solicitudes.recibir` **o** `comite.aprobar`, con la nueva dependencia `requiere_alguno`. Las acciones de la recepción (✓/✗, recibir, acuse) siguen exigiendo `solicitudes.recibir`. El detalle del comité trae `expediente_id` en cada acuerdo. El expediente ya lo veía `direccion.general` con `expedientes.ver_todos`.
- La pantalla `/comite/{id}` se ensanchó a 1600 px, igual que el dictamen técnico, porque con la columna «Consultar» los botones se amontonaban.

## Corrección del equipo al PDF del acta del comité (HU-15, 2026-12-10)

El acta salía como texto plano. El equipo pidió que siga el formato de los listados oficiales de PROBOSQUE y dio de referencia «Solicitudes aprobadas Procarbono 2017» (`01_listaSolicitudesFactiblesProcarbono2017.pdf`). **Decisión tomada:**
- Nuevo generador `app/servicios/archivos/pdf_documento.py` (`DocumentoPdf`, sin dependencias). Hoja carta horizontal, títulos centrados en negritas y tablas con todas las celdas enmarcadas en negro. Encabezados y datos van en mayúsculas. En el renglón de total solo se enmarcan las sumas, el número de página va abajo a la derecha y hay varias páginas con la cabecera repetida. Sirve también para los listados de HU-16.
- El acta lleva:
  - la tabla de la sesión (acuerdo, convocatoria, fechas y Secretaría Técnica);
  - la tabla de asistencia y votación, con el quórum y los conteos;
  - «Solicitudes aprobadas <programa> <año>», con las columnas del listado oficial que tiene el sistema: No., Región, Folio, Régimen, Nombre del predio, Municipio, Nombre del propietario o representante y Superficie (ha). Se agregan Puntaje y Monto, y al final el total de superficie y de monto;
  - la lista de espera, con las mismas columnas y el lugar;
  - «Solicitudes no aprobadas y no procedentes», con su motivo;
  - el resumen del presupuesto y las líneas de firma.
- La referencia trae «Folio 2016» porque ese programa tenía refrendos. El sistema maneja un solo folio, así que esa columna no se incluye.
- El acta de CC (`ACUERDO-CC-2026-001`) ya estaba emitida con el formato anterior. Su PDF se regeneró con los mismos datos en la base de desarrollo (archivo id 88, con su tamaño y su `sha256` actualizados).

## Corrección del equipo al PDF de los listados de resultados (HU-16, 2026-12-10)

El PDF de los resultados publicados salía como texto plano. El equipo pidió que siga el listado oficial «Solicitudes aprobadas Procarbono 2017», igual que el acta de HU-15, pero **solo con las solicitudes**: sin la sesión, la asistencia, los votos ni el presupuesto. **Decisión tomada:**
- Se genera con `DocumentoPdf`, en hoja carta horizontal. Lleva una tabla por cada listado elegido: «Solicitudes aprobadas», «Lista de espera» y «Solicitudes no aprobadas y no procedentes», con el programa y el año.
- Columnas del listado oficial: No. (Lugar en la lista de espera), Región, Folio, Régimen, Nombre del predio, Municipio, Nombre del propietario o representante y Superficie aprobada (ha). Las aprobadas llevan al final el total de superficie. No lleva montos, puntajes ni motivos. La columna «Folio 2016» de la referencia no aplica: el sistema maneja un solo folio.
- **Nombre completo, como el oficial** (pedido del equipo), con el interruptor `RESULTADOS_NOMBRE_COMPLETO` (`docker-compose.yml` y `.env.ejemplo`, patrón del acuse de recepción). Por omisión es `true`. Con `false`, el PDF lleva el nombre censurado de la tabla pública. La tabla de la pantalla y las respuestas JSON públicas siguen con el nombre censurado (HU-16-CA-4). Con el interruptor encendido, el PDF público se aparta de ese criterio en el nombre, el predio, el municipio y la superficie.
- **Vista previa del PDF antes de publicar** (pedido del equipo): en `/resultados/{id}`, debajo de la tabla de la vista previa, va el PDF ya armado con los listados elegidos. Se muestra en el visor (`VisorPdf`) y se puede abrir en otra pestaña o descargar. Nuevo endpoint `GET /api/resultados/convocatorias/{id}/vista-previa/pdf?listados=…` (permiso `resultados.publicar`), que no guarda nada. El mockup HU16 no trae este visor.
- **Consulta de resultados con el PDF** (pedido del equipo, 2026-12-10). Al público no le interesa una tabla del sistema: quiere el PDF para buscarse.
  - En `/resultados`, sin sesión, se muestra el **PDF publicado en el visor**, con «Ver en otra pestaña» y «Descargar». La tabla Folio / Beneficiario / Resultado queda **oculta** tras el botón «Ver tabla de resultados». Esto se aparta del mockup HU16b, que solo trae la tabla.
  - La Dirección (`resultados.publicar`) ve la tabla abierta **y** el visor, en `/resultados` y en `/resultados/{id}` ya publicada.
  - Para que el solicitante se entere de que ya hay resultados, la tarjeta del programa en el portal (`/`) y la página de la convocatoria (`/programas/{clave}`) muestran el botón **«Ver resultados publicados»** si su convocatoria ya tiene resultados. El botón lleva a `/resultados?convocatoria={id}`, con esa convocatoria ya elegida.

## Pantalla de HU-28 acomodada como el mockup HU28 (pedido del equipo, 2026-12-10)

El equipo pidió compararla con el mockup HU28 porque se veía desordenada. **Decisión tomada:**
- Va en una columna centrada de 620 px, como el mockup.
  - Primera tarjeta: «Folio», con el campo y «Consultar» en la misma línea.
  - Segunda tarjeta: **«Resultado»**, en renglones etiqueta / valor con línea divisoria: Folio, Estado (etiqueta de color) y Siguiente paso.
  - Si el folio no existe, el error se ve en rojo dentro de la tarjeta «Resultado», como el «Estado de error» del mockup.
- Lo que ya se había agregado al mockup (`docs/decisiones.md`, «HU-19, HU-25, HU-28 y HU-35») se queda, pero en los mismos renglones: programa, resultado de la convocatoria con su motivo, puntaje desplegable, contrato con sus enlaces, CLABE, cierre y avance con ✔/○. Los pagos siguen en tabla. El informe de actividades (HU-20) va debajo, en una tarjeta del mismo ancho.
- Antes de publicar los resultados, la etiqueta del estado se ve en gris, para no adelantar lo del comité. Después: verde si está aprobada o más adelante, amarillo si está en lista de espera y gris en lo demás.
- **Interruptor del detalle (corrección del profesor, 2026-12-10).** El solicitante no debe ver todo el proceso. Con `MI_RESULTADO_DETALLE_VISIBLE=false` (en `docker-compose.yml` y `.env.ejemplo`; **por omisión `true`, encendido**, a pedido del equipo), la API de HU-28 deja vacíos el siguiente paso, el resultado de la convocatoria, el puntaje y el avance, y la pantalla no muestra esos renglones: quedan folio, programa y estado. Con `true` todo vuelve como estaba. En las pruebas se activa (`conftest.py`), como el acuse de recepción.
- **Portal y resultados (equipo, 2026-12-10).** El botón «Ver resultados publicados» va en azul (`--s2-azul: #1F4E79`, del mismo tono profundo que el verde institucional) para distinguirlo de «Ver convocatoria». «Ver tabla de resultados» va en la misma fila que los botones del visor, alineado a la derecha, para que no se amontone debajo.

## Contrato de Adhesión con el texto de las Reglas de Operación (HU-17, pedido del equipo, 2026-12-10)

El contrato salía como una hoja de texto plano con siete renglones. El equipo pidió buscar un contrato de ejemplo de PROBOSQUE y partir de él. En el repositorio y en el Drive del equipo no hay un modelo de contrato. Lo más cercano son las **Reglas de Operación de Capturando Carbono 2026** (Gaceta del Gobierno, 27 de enero de 2026), que llaman al documento **«Contrato de Adhesión»** y fijan su contenido. **Decisión tomada:**
- El PDF se genera con `DocumentoPdf` en **hoja carta vertical**. Al generador se le agregaron la opción `vertical`, el margen y los rótulos (`encabezado`); los listados siguen en horizontal. Lleva:
  - Título «Contrato de Adhesión al Programa {programa} {año}» y el folio.
  - Proemio entre PROBOSQUE (Dirección de Restauración y Fomento Forestal) y la persona beneficiaria.
  - **Declaraciones**: PROBOSQUE, el acuerdo del comité con su número, la fecha y el monto, y la persona beneficiaria con su régimen, predio, localidad y municipio.
  - Tabla **«Datos del apoyo»**: folio, programa, Delegación, predio, localidad y municipio, régimen, superficie, monto, forma de pago y vigencia.
  - **Diez cláusulas**: objeto, monto y forma de pago, actividades comprometidas (lo que captura la Dirección), obligaciones, informe y verificación, vigencia, incumplimiento y sanciones, plazo para firmar, datos personales e interpretación.
  - Lugar y fecha en blanco para la firma, y las firmas de PROBOSQUE, la persona beneficiaria y un testigo de la Delegación.
- De dónde sale el texto de las Reglas de CC:
  - Obligaciones: numeral 8.1.7, fracciones II, V, VI, VIII a XI, XIII, XIV, XVII a XIX.
  - Incumplimiento y sanciones: 8.1.8 y 8.1.9, con el reintegro si se hace menos del 70 % de la superficie.
  - Pago: numeral 7.2, 100 % o 70/30. El plazo de 10 días hábiles para firmar: 8.1.9 b IV. Los formatos FO-PB-520-B y FO-PB-509-A, y el tratamiento de los datos personales, también salen de las Reglas.
  - La forma de pago se arma con el calendario de `servicios/apoyos/ministraciones.py`, para que el contrato diga lo mismo que HU-22.
- **PS y RHF** usan por ahora las obligaciones comunes. Sus Reglas no se revisaron para esto; su clausulado propio queda pendiente.
- **Vista previa del borrador** (mockup HU17): el PDF se arma desde que se elabora el contrato y se vuelve a armar al guardar las actividades. Así se ve en «Vista previa del documento» y funciona «Descargar borrador» antes de pulsar «Generar convenio». Antes solo se armaba al enviarlo a Jurídica.
- El pie de cada hoja dice «Texto base de las Reglas de Operación, por validar con la Unidad Jurídica».
- **Diferencia por confirmar:** las Reglas de CC dicen que, con 5 ha o menos, el pago único del 100 % se entrega **después de la firma del contrato**. El sistema lo programa **tras la verificación en campo** (constante de `ministraciones.py`, «por confirmar con el área»), y el contrato dice lo que hace el sistema. No se cambió.
- **Las actividades no se veían en el convenio (equipo, 2026-12-10).** Sí se guardaban y sí entraban al PDF (la cláusula TERCERA de los tres contratos de CC las trae). Fallaba la pantalla, por dos motivos:
  - El visor pedía siempre la misma ruta (`/api/contratos/{id}/archivo`) y, al guardar, seguía mostrando el PDF anterior, por ejemplo un borrador elaborado desde la bandeja sin actividades. Ahora la API devuelve `archivo_id` y la pantalla lo pone en la ruta (`?v=`). Con cada PDF nuevo el visor y «Descargar borrador» se recargan; también en «Mi contrato» del solicitante.
  - «Generar convenio» solo enviaba a Jurídica lo último guardado, y se perdía lo escrito sin «Guardar». Ahora guarda las actividades del cuadro y después envía, como decía la decisión de HU-17 del rollback de pantallas.

## Corrección del equipo: «Mi contrato» en las acciones de «Mis solicitudes» (HU-18, 2026-12-10)

En la prueba manual del paso 11 de CC, el equipo notó que la persona beneficiaria no veía en «Mis solicitudes» que ya le habían liberado el contrato: solo aparecían las acciones de antes (Ver, Mi resultado, acuses y formatos). **Decisión tomada:**
- En la columna «Acciones» de `/solicitudes` aparece **«Mi contrato»**, que lleva a `/solicitudes/{id}/contrato`, desde que el contrato se libera para firma (`liberado`, `firma_cargada`, `firmado` o `vencido`). Mientras está `liberado` dice **«Mi contrato (firmar)»** en negritas.
- El listado de solicitudes (`GET /api/solicitudes`) trae el campo nuevo `estado_contrato`, que vale `null` mientras el contrato está en borrador, en revisión u observado, igual que la ruta `/api/contratos/mio/{id}`.
- El enlace «Ver mi contrato» de `/mi-resultado` se queda.
- **«Mi contrato» (`/solicitudes/{id}/contrato`):** antes la persona solo veía el visor del PDF, y la instrucción de firma quedaba abajo. Con el contrato `liberado`, ahora arriba del visor sale la tarjeta **«Acción pendiente: firmar tu contrato»**, con la fecha límite y los días hábiles, el aviso de baja y tres pasos: 1) «Descargar contrato» (botón), 2) imprimirlo y firmarlo, 3) escanear ese mismo contrato firmado y subirlo en PDF («Enviar contrato firmado»). El mockup HU18 es la pantalla del área y no trae la de la persona beneficiaria; esto lo pidió el equipo.
- **«Mi contrato» en dos columnas** (después, a pedido del equipo): el visor quedaba muy abajo. Ahora a la **izquierda** va la acción pendiente (o el estado: firma enviada, firmado y validado con el enlace a la CLABE, o vencido) con las actividades del contrato, y a la **derecha** el visor. En cuanto la persona sube su contrato firmado, **el visor muestra ese PDF** («Mi contrato firmado») y a la izquierda queda el enlace para descargar el original sin firma. Ruta nueva: `GET /api/contratos/mio/{solicitud_id}/archivo-firmado` (solo la dueña). El contrato trae `archivo_firmado_id`, que va en la ruta de los visores para que se recarguen si la Delegación rechaza la firma y se sube otro PDF.
- **Datos bancarios (HU-19), ejemplos en los campos** (pedido del equipo, como los de la solicitud): «Ej. Juan Pérez García» en Titular, «Ej. BBVA México» en Banco y «Ej. 0121800012345678XX» en la CLABE. La CLABE de ejemplo termina en «XX» para que no pase por una real.
- **Firma rechazada a la vista** (pedido del equipo): cuando la Delegación rechaza el contrato firmado, el contrato regresa a `liberado` con `motivo_rechazo_firma`, y la bandeja `/contratos` lo mostraba como «Liberado para firma», igual que uno que nadie ha tocado. No cambia el estado en la base; cambian los rótulos cuando el contrato está `liberado` y tiene motivo de rechazo:
  - En `/contratos` dice **«Firma rechazada · la persona beneficiaria debe corregirla»**, con la etiqueta en rojo y el motivo al pasar el cursor.
  - En `/contratos/{id}`, el estado dice «Firma rechazada, la persona beneficiaria debe corregirla y subirla de nuevo».
  - En «Mi contrato», el estado dice «firma rechazada: corrígela y súbela de nuevo». La tarjeta de la izquierda se llama «Acción pendiente: corregir tu contrato firmado» y lleva el motivo.
  - En «Mis solicitudes», el enlace dice **«Mi contrato (corregir firma)»**. El listado trae el campo nuevo `firma_rechazada`.
- **Datos bancarios (HU-19), catálogo de bancos** (pedido del equipo): «Banco» ya no es texto libre. Es una lista desplegable con los bancos de uso común en México, por la clave de 3 dígitos del catálogo SPEI de Banxico y la ABM (Afirme, Autofin, Banamex, BanBajío, Banco Azteca, Banco del Bienestar, BanCoppel, Bancrea, Banjército, Banorte, Banregio, Bansí, BBVA México, Compartamos, Consubanco, HSBC, Inbursa, Intercam Banco, Invex, Mifel, Multiva, Santander y Scotiabank). El catálogo está en `app/servicios/contratos/clabe.py` (`BANCOS`) y viaja en `GET /api/contratos/mio/{id}/datos-bancarios` (`bancos`). El backend rechaza un banco fuera del catálogo y una CLABE cuyos 3 primeros dígitos no sean del banco elegido. **Por confirmar con PROBOSQUE:** qué bancos acepta para el depósito; no lo publica, así que se usaron los de uso común.
- **Validación de la CLABE apagada** (pedido del equipo, porque impedía probar con CLABE de ejemplo): el interruptor `VALIDAR_CLABE`, apagado por omisión, desactiva la revisión del dígito verificador y la de que los 3 primeros dígitos sean del banco elegido. Siempre se exigen los 18 dígitos (HU-19-CA-2), y el banco tiene que ser del catálogo. Con `VALIDAR_CLABE=true` vuelven las dos revisiones.

## Pantalla de HU-22 corregida contra el mockup HU22 (2026-12-10, paso 12 de CC)

A pedido del equipo, `/apoyos/{id}` se acomodó como el mockup HU22:
- El **«Monto total a pagar»** va como última fila de la tabla del desglose, en negritas.
- **Fila «Descuentos o ajustes» quitada (equipo, decisión tomada):** se puso con -$0.00, pero el sistema no registra descuentos y el equipo la vio de más. Se vuelve a poner si el área define descuentos y de dónde salen.
- La nota de las tarifas va en el recuadro verde claro y el botón se llama siempre **«Confirmar cálculo»**, alineado a la derecha (antes decía «Recalcular y confirmar» la segunda vez; recalcular sigue permitido hasta la primera solicitud de pago).
- **Diferencia por confirmar:** la tabla **«Ministraciones»** (número, %, monto, condición y estado) no está en el mockup. Se dejó en una tarjeta aparte, debajo del desglose, porque es donde se ve el calendario de pagos de HU-22-CA-2 (con 5 ha o menos en CC, un pago del 100 %).
- `/apoyos` (listado) no tiene mockup y no se cambió: solo muestra las solicitudes sin cálculo.
- **Vista previa (equipo):** antes salía «Todavía no se calcula el apoyo de esta solicitud» hasta pulsar el botón. Ahora, si la solicitud no tiene cálculo, la pantalla trae el desglose y las ministraciones ya calculados (`GET /api/apoyos/solicitudes/{id}/vista-previa`, permiso `apoyos.calcular`, no guarda nada), con el aviso «Vista previa» y las ministraciones «sin confirmar». «Confirmar cálculo» los guarda como antes.

### Pago único de CC tras la verificación (equipo, 2026-12-10, decisión tomada)

La diferencia por confirmar del paso 10 se cierra: en CC con 5 ha o menos, la ministración única del 100 % **se queda tras la verificación en campo**, como la programa `servicios/apoyos/ministraciones.py` (`CALENDARIO_UNICO`) y como lo dice el contrato. Las Reglas de Operación de CC dicen «después de la firma»; el equipo decidió dejar el sistema como está.


## Cambios del 2026-12-13 (rama `cambios-2026-12-13`): corte por presupuesto, cierre y privacidad

Decisiones del equipo tomadas a partir de `docs/diagramas/checkpoints-pruebas.md`:
- **Sin máximo de cupos.** El corte se define solo por presupuesto. Se quitó `cupos_maximos` de la convocatoria y de la priorización (migración `0015`; los motivos `cupo_agotado` pasan a `presupuesto_insuficiente`). La asignación sigue el orden de puntaje, fecha de registro y folio: la que no cabe pasa a lista de espera y se sigue con la siguiente.
- **«Monto autorizado para el corte».** En `/comite/{id}` el campo arranca igual al presupuesto publicado. Al cambiarlo (`PUT /api/comite/convocatorias/{id}/corte`) se recalcula quién cabe respetando puntaje y prelación. Puede superar el presupuesto original (indicación del profesor). El presupuesto publicado no se sobrescribe y se muestra aparte; el acta valida contra el monto autorizado y el PDF registra los dos. Los cambios manuales del comité sobre la propuesta se respetan al recalcular. Con el acta emitida el monto ya no se cambia (409).
- **Convocatoria cerrada.** Nadie crea ni envía solicitudes (409 con aviso); lo ya enviado, con su número de refrendo, se sigue consultando.
- **Privacidad.** `RESULTADOS_NOMBRE_COMPLETO` queda en `false` por omisión: los PDF y listados de resultados llevan el nombre censurado.
- **Etiquetas de pago.** «A espera de revisión» y «Validación» no aparecen en las pantallas de pago de esta versión; los estados internos y el seguimiento del pago no cambian.
- **Refrendo.** Cada folio de refrendo se busca en los registros previos (`registros_refrendo`, datos ficticios, migración `0016`). Si no existe, o con la CURP ya capturada es de otra persona o entidad, sale «no existe en los registros previos» y no se puede continuar. El botón «Buscar» de la fila de refrendo muestra los datos encontrados para revisarlos (`POST /api/solicitudes/{id}/refrendo/buscar`).
- **Firma del contrato.** Botón «Firmar» (`POST /api/contratos/{id}/firmar`, migración `0017`): el sistema pone el nombre completo de la cuenta y la fecha y hora en el PDF, sin descargar ni volver a subir nada. La subida del PDF firmado sigue disponible por compatibilidad. La Delegación valida igual que antes.
- **Nómina de pagos.** Finanzas ve el lote (`GET /api/pagos/nomina`) de los pagos completos y elegibles, del más antiguo al más reciente (FIFO), y lo procesa (`POST /api/pagos/nomina/procesar`): transferencia a la CLABE registrada, fecha del sistema. Quedan fuera, con su motivo, los detenidos, sin CLABE o sin soporte. La persona beneficiaria confirma en el portal que recibió el dinero y obtiene su acuse (`POST /api/pagos/solicitudes/{id}/confirmar-recepcion`, migración `0018`). Sin pagos en efectivo o cheque dentro de este flujo.
- **HU-21 en dos etapas** (migración `0019`). 1) El técnico de campo registra la visita, el reporte y la evidencia (`POST /api/cumplimiento/solicitudes/{id}/visita`, permiso `cumplimiento.visitar`, acuse de visita al expediente). 2) La Delegación consulta esa visita y emite su resolución (`/verificacion`); sin visita responde 409 y no se duplica el reporte. La resolución fija el estado final y la minuta lleva ambos textos.
- **HU-25/35.** Jurídica filtra por programa (`GET /api/incidencias?programa=`). Al sustituir, el sistema ya no escoge a la persona: Dirección General indica a la candidata que decidió el Comité y escribe su acuerdo (obligatorios).
- **Identificación.** Se acepta INE o pasaporte (una letra y 8 dígitos); la CURP no cuenta como identificación.
- **Expediente.** Al aprobar el comité, cada aprobada recibe en su expediente la **constancia de aprobación en el programa** (PDF) y cada paso deja su **minuta**: visita técnica, dictamen técnico, dictamen jurídico, resolución del comité y validación del contrato firmado (`seguimiento/expediente.py`, `minuta_de_paso`). Se suman al acuse de visita y a la minuta de verificación que ya existían.
- **Condiciones de cierre (HU-26).** No se cierra la convocatoria con solicitudes sin concluir (`aprobada`, `contratada`, `verificada`), además de casos `posible_incumplimiento`/`suspendida` y pagos sin pagar. El mensaje nombra el folio. Antes el sistema dejaba cerrar y las contaba como «sin concluir».
- **Padrón y marca de beneficiaria.** Es beneficiaria quien ya recibió al menos un pago. `GET /api/cierre/convocatorias/{id}/padron` da el padrón en PDF (nombre censurado salvo `RESULTADOS_NOMBRE_COMPLETO`), con visor en `/cierre/{id}`. La consulta del folio (`/mi-resultado`) trae `beneficiaria` y muestra «Persona beneficiaria».
- **Leaflet.** Ya viaja empacado (npm, sin CDN). Lo que dependía de internet eran las imágenes del mapa: si el satélite no carga se pasa a calles y, si tampoco, se avisa y los vértices se siguen marcando. La falla de la demostración era el contenedor con dependencias viejas: usar `docker compose up --build -d -V`.
- **Visor de PDF.** Botón «Recargar visor» que vuelve a montar el PDF incrustado. Es una mitigación de la falla intermitente: no se reprodujo la causa.
- **Masa forestal.** Si MapBiomas no responde y la copia guardada ya venció (3 h), se entrega el último mapa guardado con `stale: true` en vez de error (`masa-forestal/server/land_use_tiles.py`, con prueba).
- **Municipios.** El catálogo tiene los 125 del Estado de México. Los 45 que faltaban se asignaron a la Delegación más cercana, **por confirmar con el equipo** (`semillas/catalogos.py`).
- **Matriz de roles** regenerada con `scripts/generar_matriz_roles.py`.
- **Datos de prueba.** `docs/lista-de-pruebas.md`: CURP con dígito verificador, pasaporte, refrendos, recorrido de PS y RHF y el escenario del corte que gasta todo el presupuesto. No se agregaron registros nuevos a la semilla.

## Diagramas de ciclo de vida alineados al backlog v5 (2026-12-13)

Pedido por el equipo. Se editaron los 6 `docs/diagramas/ciclo-de-vida-*.html` contra `Backlog_PROBOSQUE_v5.xlsx` (Drive, modificado el 2026-12-10):

- El rol de cada caja y la columna «Rol» salen de «Como (rol)». Donde hoy lo hace otra cuenta (HU-10, 11, 15, 24 y 35) se indica; no se cambiaron permisos.
- Se agregó la franja 7 con las historias marcadas para el programa que no están en el recorrido (casi todas sin construir).
- Las historias del recorrido que el backlog no marca para el programa llevan ✱. No se quitaron porque el flujo quedaría cortado.
- Se borró `scripts/diagramas/` (el generador no incluía estos cambios ni la HU-10.5 y habría sobrescrito los HTML). Los diagramas se editan a mano.

## Tope de superficie de Plantaciones Sustentables: de 50 a 150 ha (2026-12-13)

Pedido por el equipo. Las Reglas de Operación de PS 2026 y la Convocatoria (Gaceta del 27-01-2026) fijan **máximo 150 ha**; el sistema tenía 50 ha, marcado como ficticio.

- **Cambiado:** `TOPES_HA` en `backend/app/servicios/apoyos/calculo.py`, la prueba de HU-22, `flujo_demo.py` (limita su caso de PS a 50 ha para que quepa en el presupuesto de la demostración), los 2 diagramas de PS y `pruebas-manuales.md`.
- **No cambiado:** RHF sigue en 50 ha (por confirmar). Tampoco se agregó el mínimo de superficie de PS.
- **Dato de las mismas Reglas:** PS paga $10,000 por hectárea en establecimiento. La tarifa se captura en cada convocatoria.

## Archivos de la convocatoria y visor de PDF (HU-03, 2026-12-13)

Pedido por el equipo al probar la publicación de PS. **El mockup HU03b no trae visor**; se agrega por esta petición.

- Los archivos elegidos se suman a la lista (antes cada selección reemplazaba a la anterior) y se pueden quitar antes de guardar.
- «Guardar borrador» deja en la misma pantalla. Cambiar o quitar un archivo ya guardado no recarga la página.
- Vista previa del PDF a la derecha, con el visor que ya usan las demás pantallas, también antes de guardar.

## «Mi inicio» por secciones con botones desplegables (2026-12-13)

Corrección del profesor: el inicio era funcional pero solo texto. Forma elegida por el equipo, para todos los roles. **No hay mockup de esta pantalla.**

- Los botones de cada rol se agrupan en secciones en el orden del proceso, con un icono propio cada uno.
- Cada botón se despliega en la misma página y muestra sus acciones, filtradas por permiso. No hay pantallas intermedias de botones.
- Varias acciones de un mismo botón abren la misma pantalla (la bandeja donde se elige el caso).
- El técnico de campo gana en «Visitas técnicas» el acceso a las visitas de verificación, que antes solo estaba en el menú.
- No cambia la API: los botones y permisos siguen saliendo del backend.

## Notificaciones en la interfaz (2026-12-13)

Pedido por el equipo: que cada persona sepa lo que le toca sin revisar su correo ni preguntar a la coordinación. **No hay mockup**; la forma es propuesta del desarrollo.

- **Flag:** `NOTIFICACIONES_ACTIVAS` (encendida). Con `false` la API no calcula nada y la pantalla no muestra ni panel ni contadores. Se aplica con `docker compose up -d backend`.
- **Forma del panel (pedido del equipo, 2026-12-14):** no es tabla ni lista corrida. Solo se ve la primera tarea; las siguientes quedan juntas en un desplegable («Ver las siguientes»), numeradas en el orden del proceso, para atenderlas una por una.
- **Qué se ve:** panel «Te toca» en «Mi inicio», contadores en sus botones, en el menú y en «Mi inicio» del encabezado. «Nuevo» = no abierto todavía desde el panel (se guarda en el navegador, no en la base).
- **Cómo se calculan:** del estado actual de cada trámite (`servicios/notificaciones/servicio.py`), sin tablas ni migración. Desaparecen solos al atenderlos. Los correos existentes no cambian.
- **Actualización:** al cambiar de pantalla, al volver a la pestaña y cada minuto. Esa consulta no renueva la sesión, para no anular el cierre por inactividad.
- **Solo acciones:** consultar (expedientes, bandejas de solo lectura) no genera avisos.

| Rol | Le avisa de |
|---|---|
| Persona solicitante | Borrador sin enviar, documentos faltantes, contrato por firmar, CLABE por registrar, informe de actividades (CC) |
| Delegación Regional | Solicitudes por recibir, polígonos por validar, contratos firmados por validar, resoluciones de verificación |
| Técnico de campo | Sus visitas asignadas, polígonos por levantar o corregir, visitas de verificación |
| Coordinador técnico | Visitas sin técnico asignado |
| Técnico dictaminador | Dictámenes técnicos con expediente completo |
| Unidad Jurídica | Dictámenes jurídicos, contratos por revisar, posibles incumplimientos |
| Direcciones (según permiso) | Priorización, sesión de comité, resultados, contratos por elaborar o corregir, pagos por solicitar, sustituciones, cierre |
| Dirección General | Además, publicaciones en borrador |
| Finanzas | Apoyos por calcular, pagos por registrar |

Las visitas de verificación las ven todos los técnicos de campo, porque no se asignan a una persona.

## Registro de solicitantes: pendiente (2026-12-13)

**Falta decidir.** El sistema no permite registrar solicitantes; solo existen las cuentas de prueba de `semillas/roles.py`. Preguntas abiertas para el equipo y el profesor:

1. ¿Cada persona solicitante creará su propia cuenta (nombre, CURP, identificación)? No hay HU desarrollada ni, por ahora, pantalla para ello; requiere mockup aprobado.
2. ¿Una cuenta solicitante puede registrar a otras personas en su solicitud, o presentar solicitudes a nombre de otra? Hoy el formato 501 permite capturar secretaría, tesorería, segunda persona beneficiaria y representante legal como texto, sin cuenta propia, y la persona solicitante del 502 no se compara con el nombre de la cuenta.

**Mientras tanto** (solo pruebas): se ajustan los datos de entrada para que coincidan. El autollenado toma nombre y correo de la cuenta, y para `solicitante@probosque.test` usa la identidad de `ine-prueba.pdf` (Sofia Solicitante Prueba, 14/02/1985, CURP ficticia `SOPS850214MMCLRF03`, clave de elector `SLPRSF85021415M100`). Las demás personas y denominaciones son las de las actas de prueba.

Pedido por el equipo: **INE es el tipo de identificación por defecto** en el formato 502 y, en desarrollo, al elegirlo se llena la clave de elector de prueba.

## Acuse en dos columnas y formatos llenos en PDF (HU-06/HU-07, pedido del equipo, 2026-12-14)

- **Difiere del mockup HU07:** datos y descargas a la izquierda, visores de acuse a la derecha, para que «Mi solicitud llena» se vea sin bajar. En pantallas angostas vuelve a una columna.
- Los formatos FO-PB-501-A y FO-PB-502 llenos se descargan en **PDF** (y siguen disponibles en Word). La conversión usa LibreOffice dentro de la imagen del backend, por lo que la primera reconstrucción tarda más.

## Firmas de muestra en los documentos generados (pedido del profesor, 2026-12-14)

- Cada documento lleva la firma de quien interviene en ese paso, **solo cuando ya intervino** (por ejemplo, la Delegación firma al recibir; la Unidad Jurídica, al liberar el contrato). Se dibuja el nombre con letra manuscrita y se rotula «Firma de muestra»: **no es una firma electrónica** ni tiene validez. Para producción falta definir la firma real.
- Alcance: FO-PB-501-A y 502 llenos, acuses, dictámenes, diagnóstico, minutas, constancias, acta del comité, listados, contrato, oficio de pago, padrón, cierre y los documentos del autollenado.
- Acta del comité: el catálogo de prueba no marca quién preside; firma como presidencia la primera persona integrante activa. **Por confirmar.**
- En el 501-A y el 502 se escribe «No aplica» o «N/A» en lo que no corresponde, y se ajustan las hojas para que el PDF tenga las dos del formato.

## «Mis pagos» e «Informe final» en pantallas propias (pedido del equipo, 2026-12-14)

- El equipo no encontraba estos flujos en la demo porque iban dentro de «Mi resultado». Ahora están en `/mis-pagos` e `/informe-final`, con acceso desde el menú, «Mi inicio» y «Mis solicitudes».
- «Mis pagos» no tiene mockup propio: muestra la misma CLABE y tabla que antes estaban en «Mi resultado». **Por confirmar.**
- Las acciones de «Mis solicitudes» son botones con icono y las descargas van en un desplegable «Documentos», como en «Mi inicio» (difiere del mockup).

## Datos bancarios sin validación (HU-19, pedido del equipo, 2026-12-14)

- Con `VALIDAR_CLABE=false` no se revisa titular, banco ni CLABE (deja sin efecto HU-19-CA-2 y CA-4 mientras esté apagado). Se quitó la nota del mockup sobre el titular del convenio.

## La Delegación y el expediente también entregan los formatos llenos en PDF (pedido del equipo, 2026-12-14)

- **Recepción (`/recepcion/{id}`, también en la consulta del comité):** en «Solicitud llena», el FO-PB-501-A y el FO-PB-502 se descargan en **PDF**, con «en Word» al lado, igual que en la pantalla de la persona solicitante. Difiere del mockup HU07b, que no tiene esa sección.
- **Expediente (`/expedientes/{id}`):** en «Documentos generados» aparecen la Solicitud Única y el Registro de Información llenos, en PDF, con visor y «Descargar». Se arman al consultarlos (no se guardan como filas del expediente), así que reflejan los datos y firmas actuales. Ruta: `GET /api/expedientes/{id}/formatos/{fo-pb-501a|fo-pb-502}`, con los mismos permisos que el expediente.

## Formatos solo en PDF y versiones firmadas en el expediente (pedido del equipo, 2026-12-14)

- **Word apagado** con `DESCARGA_WORD_ACTIVA=false`: quien usa el sistema no debe poder modificar lo que este genera. No se ofrece el `.docx` de los formatos llenos (persona solicitante y Delegación) y los formatos en blanco del portal (HU-02) se descargan en PDF. Con `true` vuelve el Word. Reemplaza la decisión del 2026-12-09 de entregar el Word oficial lleno.
- Los archivos DOCX/XLSX que la administración adjunta a una convocatoria (HU-02/HU-03) no cambian: no los genera el sistema.
- **Expediente:** «Documentos generados» muestra la Solicitud Única como la envió la persona (sin folio ni firma de la Delegación), el Registro de Información firmado por la persona y la Solicitud Única firmada por la recepción. El FO-PB-502 no tiene espacio de firma para la Delegación.

## Expedientes: quién los ve, y datos demo apagados (pedido del equipo, 2026-12-14)

- **Coordinador técnico y técnico de campo ya no ven expedientes** (se quitó `expedientes.ver_todos`): su trabajo son las visitas y los polígonos. Los ven la Delegación (su región), las dos Direcciones y el técnico dictaminador, que coteja lo reportado por el técnico, la Delegación y la persona solicitante. Deja atrás la matriz anterior.
- **`CARGAR_DATOS_DEMO` queda en `false` por omisión**, para que en la demostración no reaparezcan convocatorias ni expedientes ficticios.

## Expediente por pasos y estado actual del trámite (pedido del equipo, 2026-12-14)

- En `/expedientes/{id}` los documentos se ven **por pasos** (por omisión) o como **lista de archivos**, con un interruptor. Los pasos van en orden ascendente: solicitud enviada, recepción y folio, visita técnica, polígono, dictamen técnico, dictamen jurídico, comité y resultados, contrato, pagos y verificación, y cierre.
- Arriba se muestra el estado actual: en qué paso va el trámite y qué está pendiente. Sale del estado de la solicitud y del expediente (`servicios/expedientes/etapas.py`).
- **No hay mockup** de esta vista; se armó por pedido del equipo con los estilos existentes. **Por confirmar** los nombres y el agrupamiento de los pasos.

## Minutas de registro en el expediente (autorizadas por el equipo, 2026-12-14)

- Cada minuta es un PDF del sistema, con responsable y los documentos del paso: documentos faltantes y su entrega, visita técnica (ampliada), polígono del predio, dictámenes técnico y jurídico, resolución del comité (también lista de espera y no aprobadas), contrato (aceptación, rechazo de firma y baja por no firmar), verificación en campo, incidencias, levantamientos, sustituciones y cierre.
- **Cambio de cuenta bancaria (pedido del equipo, 2026-12-14):** si la persona beneficiaria cambia titular, banco o CLABE ya registrados (HU-19), se genera la minuta «Cambio de cuenta bancaria» con la cuenta anterior y la nueva, quién la cambió y cuándo. La CLABE va enmascarada (HU-19-CA-3) y la minuta no lleva firma. El primer registro, guardar los mismos datos o cambiar solo la carátula no la generan. Va en el paso «Contrato» del expediente.
- **Sin minuta:** envío de la solicitud (bastan sus PDF), recepción y folio (el acuse de recepción está desactivado; **por confirmar** si tampoco se quiere minuta) y cada pago.
- Se generan desde este cambio; los pasos ya completados no se rellenan.
- En el expediente, minutas y anexos van plegados («Minutas y anexos») y «Ver expediente completo» los abre todos. El polígono se captura como vértices, sin archivo: queda dentro de su minuta.

## Nombres completos en el PDF de resultados (pedido del equipo, 2026-12-14)

- `RESULTADOS_NOMBRE_COMPLETO` vuelve a `true` por omisión; reemplaza el punto «Privacidad» del 2026-12-13. Aplica al PDF de resultados y al padrón. La tabla y el JSON públicos siguen censurados (HU-16-CA-4); el PDF público se aparta de ese criterio.

## HU-21 partida en HU-21 y HU-21.5 en los diagramas (pedido del equipo, 2026-12-14)

- En los 6 `ciclo-de-vida-*.html`: HU-21 es la visita y el reporte del técnico de campo; HU-21.5 es la resolución de la Delegación, con minuta y solicitud de pago. Solo cambian los diagramas y su tabla: el código y las pruebas siguen bajo HU-21.

## Menú de consola para las solicitudes acompañantes (pedido del equipo, 2026-12-14)

En la demostración, las otras solicitudes tienen que avanzar a la vista y cuando el equipo lo decida. Es **decisión tomada**: un menú de consola (`python -m app.semillas.acompanantes`) con el «siguiente paso» de cada una de las tres, incluidos los pasos del personal. No avanza nada solo, no es un servicio de Docker y no agrega nada al sistema ni cambia reglas. Las trabas que se ponen en las pantallas se respetan.

## Fundamento legal en los dictámenes (HU-11 y HU-12, corrección del profesor, 2026-12-14)

El profesor pidió que el dictamen lleve su fundamento («con fundamento en…», las leyes). Es **decisión tomada**. No está en los mockups HU11 ni HU12.

- El sistema arma el texto según el programa: artículos 3.13, 3.17, 3.18, 3.70 y 3.93 del Código para la Biodiversidad del Estado de México; artículos 1, 3, 4, 6 y 10 (fracciones II y XVI) del Reglamento Interno de PROBOSQUE; y el numeral 8.1.1 de las Reglas de Operación del programa (Gaceta del 27-01-2026). Para programas distintos de CC, PS y RHF no se cita numeral ni fecha, porque no se revisaron sus Reglas.
- Se muestra en `/dictamenes/{id}` y `/juridico/{id}`, sin edición, arriba del campo de fundamento, y sale en el PDF como «Fundamento legal». El campo que se escribía a mano quedó apagado (ver abajo).
- Los artículos son los que citan las propias Reglas de Operación en su preámbulo. **Por validar con la Unidad Jurídica.**
- Los dictámenes emitidos antes de este cambio no se regeneran.
- **Sin fundamento escrito a mano (pedido del equipo, 2026-12-14):** interruptor `FUNDAMENTO_MANUAL_ACTIVO`, apagado por omisión. En el técnico se quita el cuadro «Fundamento» y quedan «Observaciones», opcionales. En el jurídico el cuadro «Fundamento y observaciones» pasa a «Observaciones», obligatorio solo para un «No procede» sin impedimentos marcados. Con `true` vuelve todo como antes; las pruebas lo encienden. Se aparta de HU-11 y HU-12 en que el fundamento ya no lo redacta quien dictamina.

## Filtros en la lista de expedientes (pedido del equipo, 2026-12-14)

`/expedientes` se puede filtrar por programa y por estado, para todos los roles que ven la lista. **No hay mockup:** se usan las mismas listas desplegables de la cola de visitas. Las opciones son los programas y estados de los expedientes que ya se ven; no cambia qué expedientes ve cada rol.

**Estado oculto (pedido del equipo, 2026-12-14):** el filtro y la columna «Estado» de la lista se quitaron de la pantalla y quedaron tras el interruptor `ESTADOS_EXPEDIENTES_VISIBLES`, apagado por omisión. Con `true` vuelven como antes. La API y el detalle del expediente no cambian.

## HU-17: actividades del contrato por casillas (2026-12-14)

- Las actividades se marcan de una lista; ya no se escriben. El mockup HU17 no trae el campo.
- **De las Reglas de Operación 2026:** Plantaciones Sustentables (mantenimiento, protección), Restauración Hidrológico-Forestal (cada modalidad y concepto, con su número mínimo de actividades alternas) y las dos obligatorias de Capturando Carbono (vigilancia y monitoreo, 8.1.7).
- **Propuesta del equipo, por confirmar con PROBOSQUE:** las actividades opcionales de Capturando Carbono (las reglas remiten al formato FO-PB-520-B, que no tenemos), las de «Cuidado de la plantación» en PS y el mínimo de una en CC y en la modalidad uno de RHF.
- En la bandeja, «Elaborar contrato» ya no pide texto; las casillas están dentro del contrato. Los contratos anteriores conservan su texto hasta que se vuelvan a guardar.
- **Pedido del equipo (2026-12-14, paso 12 de PS):** las casillas van compactas y en columnas, un recuadro por grupo, y debajo el cuadro **«Otras actividades»** (opcional, una por renglón) para lo que la Dirección quiera agregar. Entran al contrato después de las marcadas y no cuentan para el mínimo de las reglas. El mockup HU17 no trae ninguno de los dos.
- El equipo pidió quitar de la pantalla la nota «propuesta del equipo, por confirmar» de los títulos de grupo; las actividades propuestas siguen pendientes de confirmar.
- **Fecha del contrato** (equipo, mismo paso): el PDF la lleva junto al folio y en la frase de cierre (antes quedaba en blanco hasta firmar). Es la del día en que se arma el PDF; firmado en el portal, la de la firma.
- **«Regenerar borrador»** (equipo): el botón que se llamaba «Guardar» guarda lo marcado y rehace el PDF antes de «Generar convenio». Va debajo del visor, en el lugar de «Recargar visor», y se quitó «Descargar borrador» (está en el mockup HU17; el visor ya trae «Descargar (PDF)»).

## SAH y MFS: flujo genérico (entregable opcional, 2026-12-14)

Ver `docs/sah-mfs/README.md`. Apagado por omisión (`PROGRAMAS_SAH_MFS_ACTIVOS`). Va en la misma rama que el sistema principal, desactivado (**decisión del equipo**). Recorrido por la API el 2026-12-14; pantallas sin revisar.

**Diferencias por confirmar:**
- SAH: el técnico elige la cuenca (alta o media/baja) y captura los criterios de puntaje en el dictamen técnico; no están en el mockup HU11.
- SAH: mínimo de cumplimiento de 70 % (provisional) y actividades opcionales del contrato propuestas por el equipo.
- MFS: la modalidad 5 y 6 parte de más de 7 ha; hay que confirmar si son 7 o 10 ha.
- MFS: se conservan la visita y el polígono (HU-09 y HU-10); la Delegación Regional acepta el entregable en la pantalla de verificación, en lugar de la visita.
- MFS: el polígono del estudio se adjunta en PDF (las reglas piden shapefile); el puntaje es el actual y el 501-B sale sin los datos del prestador de servicios.
- HU-58: «Adjuntar» admite un solo PDF (la bitácora o el resolutivo).

## Correcciones recibidas a HU-15: fecha de la sesión e integrantes del comité (2026-12-14)

- **Fecha de la sesión:** hoy o una fecha futura; nunca una pasada (antes se rechazaban las futuras). Se revisa al guardar y al emitir el acta (una fecha guardada otro día ya no sirve). Las actas ya emitidas no cambian.
- **Integrantes:** dejan de llamarse «Integrante de prueba N (ficticio)». Cinco vocales con nombre asignado por el equipo (inventados: sustituirlos por los del comité real cuando PROBOSQUE los dé) y **Gabriela** como «Dirección General». Con 6 integrantes el **quórum pasa de 3 a 4**. La Presidencia la sigue firmando la primera vocalía: **por confirmar** quién preside.

## Diagramas de SAH y MFS, y retiro de los diagramas sin usuarios (pedido del equipo, 2026-12-14)

- Nuevos: `docs/diagramas/ciclo-de-vida-sah_conUsuarios.html` y `ciclo-de-vida-mfs_conUsuarios.html`. Títulos y roles del backlog v5 de Drive, usuarios de `semillas/roles.py`, con pasos numerados y una guía de prueba.
- Se borraron `ciclo-de-vida-cc.html`, `-ps.html` y `-rhf.html`; quedan sus versiones `_conUsuarios`.
- Las historias que el backlog no marca para el programa llevan ✱ (en MFS, entre otras, HU-09 y HU-10). SAH no dibuja la HU-19: se paga con cheque y el backlog no la marca, aunque el portal sí ofrece registrar la CLABE.
- HU-10.5, HU-21.5 y la revisión del entregable de HU-58 no están en el backlog; se indica en cada diagrama.
- **Motivos:** el mockup HU15 trae un solo cuadro (el del renglón elegido) y con dos rechazos no se veía dónde iba cada uno. Ahora hay **un cuadro por cada solicitud** rechazada o cambiada frente a la propuesta, con su folio, más el del renglón elegido (opcional).
- **Las aprobadas no llevan motivo** (equipo): ni se pide ni se guarda, aunque la propuesta las tuviera en lista de espera. Se aparta de HU-15-CA-3 («todo cambio frente a la propuesta exige motivo») solo en ese caso; rechazar o pasar a espera lo sigue exigiendo, y el tope de presupuesto no cambia.
- **Contexto de presupuesto en `/comite/{id}`** (equipo; el mockup HU15 no lo trae): arriba de la tabla se ve lo que asigna la propuesta, lo que suman las marcadas como aprobadas y el restante o excedente, con aviso al pasarse; cada renglón muestra su monto. Es solo informativo: quien lo impide sigue siendo la emisión del acta (HU-15-CA-4).

## Menú principal con iconos (pedido del equipo, 2026-12-14)

- El encabezado queda en dos franjas: marca y sesión arriba; abajo el menú del rol como píldoras con icono y texto, con la pantalla actual resaltada. Aplica a todos los roles.
- Los iconos son los mismos de «Mi inicio» y la paleta no cambia. Los rótulos se conservan; «Mi inicio» pasa del final al principio del menú.
- Los mockups no traen este encabezado: es diseño pedido por el equipo (`compartido/Encabezado.tsx`).

## Fecha en la firma de Jurídico del contrato (corrección del profesor, 2026-12-14)

En el PDF del contrato, la firma «Revisión · Unidad Jurídica» lleva la fecha en que se liberó para firma (`liberado_en`). La persona beneficiaria ya queda con fecha y hora al pulsar «Firmar». Los PDF ya generados toman la fecha al regenerarse (al firmar o al validar la firma).

## Advertencia al firmar el contrato (pedido del equipo, HU-18, 2026-12-14)

- En «Mi contrato», al pulsar «Firmar» sale una confirmación: al firmar se aceptan los términos y condiciones del contrato y la persona se asegura de haberlos leído. Si cancela, no se firma. El mockup HU18 no la trae.
- La Delegación no lleva confirmación al registrar la firma: valida muchos contratos y solo estorbaría.

## Botón «Confirmar que recibí el pago» y acuse en PDF (pedido del equipo, HU-24, 2026-12-14)

- En `/mis-pagos`, cada pago registrado y sin confirmar lleva el botón «Confirmar que recibí el pago» (antes solo existía en la API). Al confirmar aparece debajo el visor con el acuse en PDF (`GET /api/pagos/solicitudes/{id}/acuse-recepcion`), con la firma de muestra de la persona beneficiaria, y el acuse queda en el expediente (tipo `acuse_pago`, etapa «Pagos y verificación»).
- **Diferencia por confirmar:** el mockup HU24 no trae esta acción de la persona beneficiaria; la ubicación en «Mis pagos» y el contenido del acuse son propuesta nuestra.
- **Aviso en las notificaciones (pedido del equipo, 2026-12-14):** mientras la persona tenga un pago registrado sin confirmar, sus pendientes de «Mi inicio» y la campana muestran «Confirma que recibiste tu pago» y llevan a `/mis-pagos?solicitud={id}`. Desaparece solo al confirmar (`servicios/notificaciones/servicio.py`, `_mis_solicitudes`).

## Visita del técnico de campo con actividades y fotos (HU-21, 2026-12-14)

Pedido del equipo en la prueba de PS: la visita de verificación no debe ser solo un porcentaje y un texto; el técnico hace en campo lo que en CC hace el informe final.

- En `/verificaciones/{id}` la tarjeta «Registrar visita» muestra las **actividades comprometidas en el contrato** (solo lectura) y pide **de 1 a 3 fotos** JPG o PNG con las ranuras de `compartido/RanurasFotos.tsx` (las del mockup HU20). La Delegación ve esas fotos en «Visita del técnico de campo».
- Backend: `POST /api/cumplimiento/solicitudes/{id}/visita` ahora es multipart (`porcentaje_cumplimiento`, `observaciones`, `evidencias`); máximo 3 fotos, solo JPG o PNG. Las fotos van al expediente («Evidencia de la visita de verificación»). Nueva ruta `GET .../visita/archivos/{archivo_id}`.
- **Diferencia por confirmar:** el mockup HU21 no trae la visita del técnico ni las fotos; esto se agregó por pedido del equipo, reutilizando componentes existentes. El backend no exige foto (la pantalla sí).

## Estudio técnico RHF (borrador sin mockup) — 2026-12-14
Por petición del equipo se agregó `/estudio-tecnico-rhf` (`frontend/src/app/estudio-tecnico-rhf/page.tsx`): solo front, datos ficticios, sin backend, para subir y ver el PDF del estudio técnico por tercero de RHF. **No hay mockup aprobado** (diferencia por confirmar): campos, rótulos y ubicación son provisionales y deben rehacerse contra el mockup cuando exista.

## Aviso de reintegro en 10 días al dar de baja (pedido del equipo, HU-25/HU-34, 2026-12-14)
- Cuando Jurídico registra una **baja** y la persona ya recibió pagos (p. ej. RHF con cumplimiento ~50 %, abajo del mínimo), se le avisa que debe **reintegrar lo recibido en 10 días naturales** desde la baja (`DIAS_REINTEGRO` en `servicios/incidencias/servicio.py`).
- El aviso sale en el correo de la baja, en «Mis solicitudes» (aviso arriba de la tabla y «Devolución del apoyo pendiente» bajo el estado), «Mis pagos» y «Mi resultado» de la persona beneficiaria, y en el registro de incumplimiento de Jurídico (monto y fecha límite; marca «plazo vencido» si pasó).
- Se calcula al vuelo (pagos hechos + fecha de la baja); no hay migración. La gestión del reintegro (registrar el pago recibido, mockup HU-34) sigue pendiente.
- **Diferencia por confirmar:** el plazo de 10 días lo dio el equipo; el mockup HU-34 dice «plazos y forma de reintegro por confirmar con jurídico». El aviso es texto dentro de pantallas existentes, sin diseño nuevo.
