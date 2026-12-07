# Notas del profesor para el siguiente sprint

> **Solo registro. No se implementa en este sprint.** Surgen de la revisión del 26/11/2026 (audio y fotos de WhatsApp). Los cambios de cobertura, tabulares y gráficas pertenecen al módulo `masa-forestal` y no se tratan aquí.

## Ya cubiertas en el Sprint 2 (rama `cambios-2026-11-30`)

- **Acuse de enviado:** se genera al enviar la solicitud, con el prefolio.
- **Datos del solicitante a la par de la revisión:** la pantalla de recepción tiene dos columnas (datos | documentos con visor).
- **Guardar el estado de la convocatoria por expediente:** el expediente guarda la convocatoria (`publicacion_id`) y su estado se calcula al consultar. Falta decidir si se debe fijar una foto del estado al momento de recibir.

## Para el siguiente sprint

1. **Dictámenes en el expediente:** guardar los dictámenes, tanto documentos legales como generados por el sistema (`expediente_documentos` ya distingue `origen`).
2. **Guardar los generados en los expedientes:** acuses ya se guardan; faltan dictámenes y oficios.
3. **La parte de técnicos puede automatizarse.**
4. **Programación de visitas:** «borrar la programación, dejarlo con cola» (por confirmar el sentido).
5. **Verificación del polígono y captura del técnico:** deben ser iguales.
6. **Margen de error en la captura del polígono:** definir y resolver.
7. **Mostrar toda la información necesaria para la validación.**
8. **Faltan fotos para la validación técnica.**
9. **Dictamen «procede»:** no se activan las observaciones; revisar.
10. **Oficio de dictamen:** debe quedar como archivo del expediente.
11. **Shapefile:** no se pide en este sprint (algunas sociedades lo solicitan); corresponde a HU-10 / HU-46.
