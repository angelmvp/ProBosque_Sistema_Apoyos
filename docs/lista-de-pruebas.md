# Lista de pruebas para la revisión de PS y RHF

Datos ficticios, listos para copiar. Contraseña de todos los usuarios de prueba: `admin123` (usuarios en el `README.md`).
Programas a recorrer: **Plantaciones Sustentables (PS)** y **Restauración Hidrológico-Forestal (RHF, «Reforestación»)**.

## CURP ficticias con dígito verificador correcto

La aplicación valida el patrón, la fecha y la entidad. Estas se generaron con el dígito verificador oficial; no
pertenecen a personas reales. Las dos últimas son para probar rechazos.

| CURP | Nace | Uso sugerido |
|------|------|--------------|
| `GOMA850214HMCRRL03` | 1985-02-14, H | Solicitante nuevo, PS |
| `LOPE900630MMCPRL02` | 1990-06-30, M | Solicitante nuevo, RHF |
| `RAGJ780911HMCMRS04` | 1978-09-11, H | Segunda solicitante en PS |
| `HEMC010305MMCRRLA6` | 2001-03-05, M | Persona nacida en 2000 o después (homoclave con letra) |
| `TOCR951120HMCRRB02` | 1995-11-20, H | Solicitante nuevo, RHF |
| `SAAL880427MMCNRR07` | 1988-04-27, M | Solicitante nuevo, PS |
| `VIJO820719HMCLMS01` | 1982-07-19, H | Representante legal |
| `CUMP930102MMCRRT07` | 1993-01-02, M | Persona jurídica / persona moral |
| `ROSD870816HMCDNN09` | 1987-08-16, H | Segunda solicitante en RHF |
| `FLEM990525MMCLSR09` | 1999-05-25, M | Solicitante nuevo, PS |
| `DEMO000202MMCADE02` | — | **Persona incumplida** (adeudo vigente): debe bloquear la solicitud |
| `ABCD000000XXXXXXXX` | — | Rechazo por formato |

## Identificación oficial

- Clave de elector: la que ya usa la pantalla del paso.
- **Pasaporte**: una letra y 8 dígitos, por ejemplo `G12345678`.
- La CURP **no** cuenta como identificación oficial: se rechaza.

## Refrendo (botón «Buscar» del paso de refrendo)

| Año | Folio | CURP | Programa |
|-----|-------|------|----------|
| 2023, 2024, 2025 | `REF-2023-0001`, `REF-2024-0001`, `REF-2025-0001` | `AAAA000000HDFBBB01` (Sofía) | Capturando Carbono |
| 2024, 2025 | `REF-2024-0002`, `REF-2025-0002` | `BBBB000000HDFCCC02` (Saúl) | Plantaciones Sustentables |

Un folio que no está en la lista responde «no existe» en vez de dejar la pantalla vacía.

## Recorrido de PS y RHF

1. `solicitante` envía la solicitud (paso 1 a 5) y consulta «Mis solicitudes».
2. `delegacion.toluca` recibe y revisa; `coordinador.tecnico` y `tecnico.campo` programan y cierran la visita (se genera la minuta de la visita).
3. `tecnico.dictaminador` emite el dictamen técnico y `unidad.juridica` el jurídico (cada uno deja su minuta).
4. `direccion.general` y `direccion.restauracion` priorizan, el comité vota y se emite el acta. Cada aprobada recibe su **constancia de aprobación** en el expediente.
5. Contrato: elaborar, liberar, **firmar** con el botón, validar. Luego CLABE, apoyo y pagos.
6. `finanzas` procesa la **nómina** por lote y la persona confirma la recepción.
7. Verificación en dos etapas: visita del técnico de campo y verificación de la Delegación.
8. Cierre: no se cierra con solicitudes sin concluir. Al cerrar se puede abrir el **padrón en PDF** de quienes recibieron el apoyo.

## Convocatoria donde se lleva todo el dinero (corte del comité)

En `/comite/{convocatoria}`, con las solicitudes de la convocatoria de Capturando Carbono de la demostración (presupuesto
publicado de 100 000):

1. Entra como `direccion.general`. Con el monto autorizado igual al presupuesto, tres solicitudes caben y la cuarta queda en lista de espera.
2. Cambia «Monto autorizado para el corte» a **200 000**: las cuatro quedan aprobadas por **176 000**; el presupuesto publicado no cambia.
3. Cambia a **50 000**: solo la de mayor puntaje cabe (40 000); las demás pasan a lista de espera en orden de puntaje.
4. Para que el corte **gaste exactamente todo**, pon como monto autorizado la suma de las solicitudes que quieras aprobar (por ejemplo **176 000** para las cuatro) y emite el acta.

PS y RHF tienen tope de hectáreas, por eso la lista de espera por presupuesto se muestra con Capturando Carbono.

## Excepciones para mostrar

- Convocatoria cerrada: no se crean ni se envían solicitudes nuevas; las ya enviadas se siguen consultando.
- Cierre bloqueado por una solicitud `verificada` sin pagar: el mensaje la nombra.
- Baja con evidencia (HU-25) y sustitución con candidata de la lista de espera (HU-35); el Comité debe dar motivo.
- Resultados publicados con el nombre censurado (`S***a P***a`).
