# SAH y MFS (entregable opcional)

Flujo genérico de Servicios Ambientales Hidrológicos y Manejo Forestal Sustentable, sobre el mismo código que CC, PS y RHF.
La especificación está en `docs/OpcionalesEntregables/sah-mfs-sistema-aparte.md`.

**Estado (2026-12-14): recorrido completo por la API** (tablas en `docs/diagramas/checkpoints-pruebas.md`). Sin prueba manual de
pantallas, sin pruebas de `pytest` y sin `npm run tipos`.

**Para probar paso a paso:** abre `docs/diagramas/ciclo-de-vida-sah_conUsuarios.html` o `docs/diagramas/ciclo-de-vida-mfs_conUsuarios.html`.

## Cómo prender y apagar
- Segundo entorno: `docker compose -f docker-compose.sah-mfs.yml up --build -d` → http://localhost:3001 (API :8001, base :5433).
  Usa **siempre** `-f`: sin él actúas sobre la demo.
- Interruptor `PROGRAMAS_SAH_MFS_ACTIVOS`: apagado por omisión. Con él apagado, el entorno normal no ofrece SAH ni MFS.
- Apagarlo: `docker compose -f docker-compose.sah-mfs.yml down` (conserva los datos).
- Sin datos de ejemplo: la administración publica las convocatorias de SAH y MFS. Basta el presupuesto; no llevan tarifa.

## Qué cambia en cada programa
| Paso | SAH | MFS |
|---|---|---|
| Solicitud | mínimo 20 ha | modalidad 1 a 10, con su rango de superficie; formato 501-B |
| Requisitos | certificado FSC opcional | los comunes más el polígono del estudio |
| Dictamen técnico | cuenca y criterios de puntaje | sin cambios |
| Monto | tarifa por cuenca y FSC, con tope de ha | fijo por modalidad |
| Pagos | 70 % y 30 %, con cheque | 70 % y 30 % |
| Cierre | informe final y verificación en campo (mínimo 70 %) | bitácora o resolutivo (HU-58); la Delegación lo acepta o devuelve |

## Provisional o pendiente
- El mínimo de cumplimiento de 70 % en SAH (las reglas no fijan porcentaje).
- Las actividades opcionales del contrato de SAH (no tenemos el formato FO-PB-520-A).
- MFS se prioriza con el puntaje actual; faltan sus 17 criterios.
- En el 501-B no se llenan los datos del prestador de servicios forestales (no se capturan).
- El polígono de MFS se pide en PDF; las reglas piden shapefile.
- Fuera de alcance: PEG, MFS-FSC (modalidades 11 a 15), fiduciaria, comité FIPASAHEM, fondos concurrentes, FO-PB-520-A, mapa de
  cuencas y HU-44 a 51, 53, 57 y 59 a 61.
- Los criterios HU-58-CA-1 y CA-2 todavía no tienen prueba.
