# Reinicia ProBosque para la demostración: borra TODOS los datos de prueba (convocatorias, solicitudes, expedientes,
# contratos, pagos, resultados, cierres, notificaciones, bitácora, archivos y la bandeja de Mailpit) y deja los catálogos,
# roles, permisos, usuarios de prueba, comité y registros de refrendo. Deja activos los programas SAH y MFS.
#
# Uso (PowerShell, desde la raíz del repositorio, con `docker compose up` ya corriendo):
#     .\scripts\reiniciar-demo.ps1
# Antes de borrar guarda un respaldo en respaldos_bd/ (carpeta fuera de git). No usa `down -v`.
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

# Tablas que se CONSERVAN (catálogos, acceso y comité). Todo lo demás se vacía.
$conservar = @(
    "alembic_version", "programas", "regiones", "municipios", "codigos_postales",
    "requisitos", "conceptos_superficie", "grupos_prioritarios", "dias_inhabiles",
    "roles", "permisos", "roles_permisos", "usuarios", "integrantes_comite", "registros_refrendo"
)
$lista = ($conservar | ForEach-Object { "'$_'" }) -join ","

Write-Host "Esto borra todos los datos de prueba (incluida la DEMO). Se conservan catálogos, usuarios y comité."
if ((Read-Host "Escribe SI para continuar") -ne "SI") { Write-Host "Cancelado."; exit 1 }

# 1) Respaldo
New-Item -ItemType Directory -Force respaldos_bd | Out-Null
$respaldo = "respaldos_bd/antes-del-reinicio-$(Get-Date -Format 'yyyy-MM-dd-HHmm').dump"
docker compose exec -T db sh -c "pg_dump -U probosque -d probosque -Fc -f /tmp/respaldo.dump"
docker compose cp db:/tmp/respaldo.dump $respaldo
Write-Host "Respaldo: $respaldo"

# 2) Vaciar tablas de datos (sin CASCADE: si una tabla conservada dependiera de una vaciada, falla y no borra nada)
$sql = @"
DO `$`$
DECLARE tablas text;
BEGIN
  SELECT string_agg(format('%I', tablename), ', ') INTO tablas
  FROM pg_tables WHERE schemaname = 'public' AND tablename NOT IN ($lista);
  EXECUTE 'TRUNCATE TABLE ' || tablas || ' RESTART IDENTITY';
END `$`$;
UPDATE programas SET solicitud_en_linea = true
 WHERE clave IN ('servicios_ambientales_hidrologicos', 'manejo_forestal_sustentable');
"@
$sql | docker compose exec -T db psql -U probosque -d probosque -v ON_ERROR_STOP=1
if ($LASTEXITCODE -ne 0) { throw "No se pudo vaciar la base; no se borró nada." }

# 3) Archivos subidos (PDF, fotos, contratos) que ya no tienen registro
docker compose exec -T backend sh -c "find /datos/archivos -mindepth 1 -delete"

# 4) Bandeja de Mailpit
Invoke-RestMethod -Method Delete -Uri "http://localhost:8025/api/v1/messages" | Out-Null

# 5) Reaplicar semillas (folios, usuarios, programas) y confirmar
docker compose restart backend | Out-Null
Write-Host "Listo. Portal http://localhost:3000 (usuario: solicitante). Mailpit http://localhost:8025 vacío."
