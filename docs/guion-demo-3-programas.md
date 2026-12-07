# Guion de demostración · ciclo de vida completo de CC, PS y RHF

Duración: 8 a 10 minutos. Contraseña de todos los usuarios: `Probosque2026!`. Todo es ficticio.

## Preparación
1. `docker compose up --build -d` y, con la base **sin solicitudes**, `docker compose exec backend python -m app.semillas.flujo_demo`.
2. Portal en <http://localhost:3000>. Masa forestal aparte: `masa-forestal/.venv/Scripts/python.exe masa-forestal/server/http_server.py` → <http://127.0.0.1:4173/>.

## Recorrido (una solicitud por programa)

**1. Capturando Carbono (convocatoria abierta, solicitudes en varias etapas)**
- `direccion.general` → `/comite`: el acta con votos (HU-15) → `/resultados` público (HU-16).
- `direccion.restauracion` → `/contratos`: aprobadas ya contratadas; abre una y muestra el PDF.
- `finanzas` → `/apoyos`: monto y calendario (5 ha: una ministración del 100 % tras la verificación).
- `delegacion.toluca` → `/verificaciones`: la solicitud `verificada`; registra una verificación en 69 % para mostrar el mínimo (usa una solicitud contratada) y luego 100 %.
- `direccion.restauracion` → `/pagos`: solicita la ministración; `finanzas` registra el cheque.

**2. Plantaciones Sustentables (acta emitida, sin publicar)**
- `solicitante` → una solicitud aprobada con contrato liberado: `/solicitudes/{id}/contrato`, descarga y sube el firmado.
- `delegacion.toluca` → `/contratos/{id}`: acepta la firma (la solicitud pasa a `contratada`).
- `unidad.juridica` → `/contratos`: un contrato en revisión; obsérvalo y muestra que regresa a ajuste.

**3. Restauración Hidrológico-Forestal (convocatoria cerrada)**
- `direccion.general` → `/cierre`: la convocatoria ya está cerrada; muestra el resumen (beneficiarias, monto pagado) y el PDF.
- Las tres aprobadas aparecen `concluida` en `solicitante` → mis solicitudes.
- Intenta operar sobre ellas (por ejemplo recalcular en `/apoyos`): responde 409 porque la convocatoria está cerrada.

## Para cerrar
- Muestra el menú distinto por rol (cada quien ve solo lo suyo) y un acceso denegado (`/pagos` con `solicitante`).

## Caminos alternos (entrega 2)
- **CLABE y depósito:** `solicitante` (la de Capturando Carbono contratada) → `/solicitudes/{id}/datos-bancarios`: la CLABE sale enmascarada; prueba una de 17 dígitos. `finanzas` → `/pagos`: el pago por depósito muestra la CLABE enmascarada y sin CLABE se rechaza.
- **Baja y sustitución:** `unidad.juridica` → `/incumplimientos`: registra una **baja con evidencia** a la solicitud contratada de Capturando Carbono (sin evidencia se rechaza). `direccion.general` → `/sustituciones`: la baja libera el recurso; elige a la persona en lista de espera y «Reasignar recurso al candidato». Pasa a `aprobada` y `direccion.restauracion` le elabora el contrato en `/contratos`.
- **Consulta:** `solicitante` → `/mi-resultado`: con su folio ve estado, avance y siguiente paso; con un folio ajeno responde igual que con uno inexistente.
- Estas acciones consumen los datos de la demostración: hazlas al final del recorrido o con una base limpia.
