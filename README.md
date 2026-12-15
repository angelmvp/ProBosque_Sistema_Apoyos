# PROBOSQUE · Sistema de apoyos forestales

Sistema web para gestionar los programas de apoyo forestal de PROBOSQUE (Estado de México): consulta de convocatorias, publicación de reglas y acceso por rol. **Proyecto universitario. Sprint en curso: Sprint 3.** El historial de sprints, las historias de usuario por sprint y los pendientes están en [docs/estado-del-repo.md](docs/estado-del-repo.md).

**Tecnologías:** FastAPI (Python) · Next.js + React (TypeScript) · PostgreSQL 16 · pgAdmin · Docker. Módulo independiente de masa forestal: Python + SQLite (lo arranca el mismo Docker Compose).

## Lo más reciente (Sprint 3)

| Historia | Qué hace | Documento |
|---|---|---|
| HU-08 | Aviso de documentos faltantes por correo, plazo en días hábiles y vencimiento | [docs/sprint-3/hu-08.md](docs/sprint-3/hu-08.md) |
| HU-09 | Agendar visita técnica y registrar el diagnóstico del predio | [docs/sprint-3/hu-09.md](docs/sprint-3/hu-09.md) |
| HU-10 | Polígono georreferenciado y validación de superficie | [docs/sprint-3/hu-10.md](docs/sprint-3/hu-10.md) |
| HU-11 | Dictamen técnico de elegibilidad | [docs/sprint-3/hu-11.md](docs/sprint-3/hu-11.md) |
| HU-12 | Dictamen jurídico con impedimentos y catálogo de incumplidos | [docs/sprint-4/hu-12.md](docs/sprint-4/hu-12.md) |
| HU-13 | Puntaje de priorización (valores de referencia) | [docs/sprint-4/hu-13.md](docs/sprint-4/hu-13.md) |
| HU-14 | Priorización por presupuesto y cupos, con lista de espera | [docs/sprint-4/hu-14.md](docs/sprint-4/hu-14.md) |
| HU-15 | Comité con votos y acta inmutable | [docs/sprint-4/hu-15.md](docs/sprint-4/hu-15.md) |
| HU-16 | Publicación pública de resultados con nombre censurado | [docs/sprint-4/hu-16.md](docs/sprint-4/hu-16.md) |
| HU-MAF-01 a 05 | Masa forestal: historial, comparación, origen de cambios, especies y análisis (módulo independiente en `masa-forestal/`) | [masa-forestal/README.md](masa-forestal/README.md) |

Los correos se guardan siempre en la bandeja de salida; solo se envían si configuras `SMTP_SERVIDOR`. Con `HABILITAR_AUTOLLENADO=true` (solo desarrollo) hay un botón de autollenado en la solicitud para pruebas.

Masa forestal arranca con `docker compose up` en http://127.0.0.1:4173/ y también puede correr sin Docker; ver su README. Las historias anteriores (HU-01 a HU-07) están documentadas en `docs/sprint-1/` y `docs/sprint-2/` y listadas en el estado del repositorio.

## Cómo correrlo en tu computadora (Windows o Mac)

### 1. Instalar (una sola vez)
- **Docker Desktop** (Windows y Mac): <https://www.docker.com/products/docker-desktop/>
  - En Windows, Docker Desktop pide **WSL 2**; el instalador lo activa. Reinicia si te lo pide.
- **Git**.

No necesitas instalar Python, Node ni PostgreSQL: todo corre en contenedores.

### 2. Clonar y levantar
```bash
git clone <URL-de-tu-repositorio> probosque-sistema-apoyos
cd probosque-sistema-apoyos
docker compose up --build
```
La primera vez tarda unos minutos. Funciona **sin crear ningún `.env`**. Cuando veas `Application startup complete` en el backend, abre:

| Qué | Dirección |
|---|---|
| Sistema (portal) | <http://localhost:3000> |
| API y documentación interactiva | <http://localhost:8000/docs> |
| pgAdmin | <http://localhost:5050> (usuario `admin@probosque.com`, contraseña `admin`) |
| PostgreSQL | `localhost:5432` · usuario/contraseña/base: `probosque` |

En pgAdmin el servidor "PROBOSQUE (local)" ya aparece; pide la contraseña `probosque`.

Para apagar: `Ctrl+C` y luego `docker compose down`. Para **borrar también los datos**: `docker compose down -v`.

### 3. Usuarios de prueba
Contraseña de todos (solo desarrollo): `admin123`

| Rol | Correo | Qué puede hacer |
|---|---|---|
| Persona solicitante | `solicitante@probosque.test` | Sofía Solicitante Prueba; consultar convocatorias |
| Personas solicitantes de demostración | `solicitante2@` a `solicitante6@probosque.test` | Sara, Sergio, Silvia, Saúl y Sonia; varias solicitudes por convocatoria (lista de espera, priorización) |
| Delegación Regional Forestal (Toluca) | `delegacion.toluca@probosque.test` | Daniel Delegación Toluca; expedientes de su región |
| Dirección General de PROBOSQUE | `direccion.general@probosque.test` | Gabriela Dirección General; publicar convocatorias, priorizar, operar el comité y publicar resultados |
| Dirección de Restauración y Fomento Forestal | `direccion.restauracion@probosque.test` | Raúl Restauración Forestal; dictámenes, priorización y publicar resultados |
| Coordinador técnico | `coordinador.tecnico@probosque.test` | Carmen Coordinación Técnica; supervisa la cola de visitas de campo, que se asignan solas (HU-09) |
| Técnico de campo | `tecnico.campo@probosque.test` | Tomás Técnico Campo; diagnóstico de visitas y polígonos (HU-09, HU-10) |
| Técnico de campo (2) | `tecnico.campo2@probosque.test` | Teresa Técnica Campo; igual que el anterior: las visitas se reparten entre los dos |
| Técnico dictaminador | `tecnico.dictaminador@probosque.test` | Diana Técnica Dictaminadora; dictamen técnico (HU-11) |
| Unidad Jurídica | `unidad.juridica@probosque.test` | Julia Unidad Jurídica; dictamen jurídico (HU-12) y revisión de contratos (HU-17) |
| Finanzas | `finanzas@probosque.test` | Fernando Finanzas Administración; cálculo de apoyos (HU-22) y registro de pagos (HU-24) |

Para ver y probar cada pantalla paso a paso (usuario, datos de prueba y qué debe verse por sprint e historia) usa la guía **[docs/pruebas-manuales.md](docs/pruebas-manuales.md)**. Para cargar solicitudes ya armadas en cada etapa: `docker compose exec backend python -m app.semillas.flujo_demo` (atajo para demos).

#### Demostración en vivo con otras tres solicitudes (CC, PS y RHF)

Herramienta de consola para la demostración (no es parte del sistema). Se abre en PowerShell mientras llevas la solicitud de `solicitante` en el navegador:

```bash
docker compose exec backend python -m app.semillas.acompanantes ps   # o cc, rhf
```

Muestra las solicitudes de `solicitante2` a `4` y el siguiente paso de cada una. Nada avanza solo: `1`, `2` o `3` hacen el paso de esa acompañante, `t` el de las tres, `p` cambia de programa y `q` sale. La propuesta de priorización, el acta del comité, los resultados, la nómina y el cierre se hacen en las pantallas. Lo que se rechaza en las pantallas (documento «no cumple», polígono devuelto, «no procede», contrato observado, fuera en el comité) detiene a esa acompañante.

Las 3 solicitudes son de 5 ha; si el presupuesto no alcanza para las 4, habrá lista de espera (en PS, con $160,000 y $10,000 por hectárea, queda una).

Prueba de acceso denegado (HU-01): entra como solicitante y abre <http://localhost:3000/dictamenes>.

Los datos de demostración (convocatorias y 3 expedientes ficticios) no se cargan por omisión. Para cargarlos: copia `.env.ejemplo` a `.env` y pon `CARGAR_DATOS_DEMO=true`.

### Scripts del proyecto

Todo se corre con Docker, sin instalar Python. «Solo» = no hay que hacer nada; «A mano» = se lanza cuando se necesita.

| Script | Para qué | Cómo se corre | ¿Solo o a mano? |
|---|---|---|---|
| `entrada.sh` | Arranque del backend: espera la base, migra, carga semillas y levanta la API | `docker compose up` | Solo |
| `semillas` | Catálogos, roles, usuarios de prueba y comité | `docker compose up` | Solo, en cada arranque |
| `server/http_server.py` | Servidor de masa forestal (servicio `masa-forestal`) | `docker compose up` | Solo |
| `acompanantes` | Menú de demostración: siguiente paso de `solicitante2` a `4` | `docker compose exec backend python -m app.semillas.acompanantes ps` (o `cc`, `rhf`) | A mano |
| `flujo_demo` | Deja solicitudes ya armadas en cada etapa. Pide datos demo y una base sin solicitudes | `docker compose exec backend python -m app.semillas.flujo_demo` | A mano |
| `generar_matriz_roles.py` | Regenera `docs/matriz-de-roles.xlsx` (PowerShell, desde la raíz) | `docker compose run --rm --no-deps -v "${PWD}:/repo" backend sh -c "pip install -q openpyxl && python /repo/scripts/generar_matriz_roles.py"` | A mano, al cambiar roles |
| `preparar_especies.py` | Masa forestal: regenera la composición forestal por municipio | `docker compose exec masa-forestal python scripts/preparar_especies.py` | A mano; el servidor usa el resultado ya generado |
| `importar_incendios_conafor.py` | Masa forestal: regenera los incendios de CONAFOR (requiere internet) | `docker compose exec masa-forestal python scripts/importar_incendios_conafor.py` | A mano; el servidor también reutiliza su código |
| `cdse_piloto.py` | Masa forestal: cliente de Copernicus (CDSE) y pruebas de conexión | `docker compose exec masa-forestal python scripts/cdse_piloto.py inventario-publico` (o `comprobar-acceso`, `comprobar-calidad`, con credenciales) | El servidor usa su código; los comandos, a mano |
| `calidad_temporal.py` | Masa forestal: auditoría temporal de calidad de imagen (requiere credenciales CDSE) | `docker compose exec masa-forestal python scripts/calidad_temporal.py` | El servidor usa su código; la auditoría, a mano |

`masa-forestal/iniciar-web.ps1` solo sirve para correr masa forestal **sin** Docker; con Docker no se usa (mismo puerto).

### 4. Interruptores (funciones apagadas o encendidas)

Se cambian en `.env` (copia de `.env.ejemplo`) o en `docker-compose.yml`. Después reconstruye con `docker compose up --build -d`.

| Interruptor | Valor actual | Qué hace | Por qué |
|---|---|---|---|
| `ACUSE_RECEPCION_ACTIVO` | **`false` (apagado)** | HU-07: no se genera ni se muestra el acuse de recepción. Con `true` vuelve | Lo pidió el profesor (2026-12-09) |
| `VALIDAR_ZONA_PREDIO` | **`false` (apagado)** | HU-10: no revisa que los vértices del polígono queden dentro del municipio de la solicitud. Con `true` se rechazan los que quedan fuera | Lo pidió el equipo (2026-12-09) |
| `VALIDAR_CLABE` | **`false` (apagado)** | HU-19: no revisa nada de los datos bancarios (titular, banco ni CLABE); se guarda lo capturado. Con `true` se exigen titular, banco del catálogo y CLABE de 18 dígitos con verificador y banco correctos | Lo pidió el equipo para poder probar con CLABE de ejemplo (2026-12-10) |
| `MI_RESULTADO_DETALLE_VISIBLE` | `true` (encendido) | HU-28: en «Mi resultado» el solicitante ve siguiente paso, resultado de la convocatoria, puntaje y avance. Con `false` solo ve folio, programa y estado | El profesor pidió poder ocultarlo; el equipo lo deja encendido (2026-12-10) |
| `RESULTADOS_NOMBRE_COMPLETO` | `true` (encendido) | HU-16: el PDF de resultados y el padrón llevan el nombre completo, como el listado oficial. Con `false` lo llevan censurado; la tabla pública siempre va censurada (HU-16-CA-4) |
| `MONTO_CORTE_EDITABLE` | `true` (encendido) | HU-14: en la propuesta de priorización (`/priorizacion/{id}`) se puede cambiar «Presupuesto disponible» y recalcular el corte mientras no se envíe al comité. El presupuesto publicado de la convocatoria no cambia. Con `false` el campo es de solo lectura (no afecta al monto autorizado del comité, HU-15) | Corrección recibida por el equipo (2026-12-14); si indican que los montos presupuestales no se cambian, se apaga |
| `FUNDAMENTO_MANUAL_ACTIVO` | **`false` (apagado)** | HU-11 y HU-12: el dictamen lleva solo el fundamento legal automático y observaciones. Con `true` vuelve el campo «Fundamento» escrito a mano y es obligatorio | Lo pidió el equipo (2026-12-14) |
| `VALIDACION_POLIGONO_ACTIVA` | `true` (encendido) | HU-10.5: la Delegación valida el polígono antes del dictamen técnico. Con `false` el polígono pasa directo al dictaminador | Lo pidió el profesor (2026-12-09) |
| `NOTIFICACIONES_ACTIVAS` | `true` (encendido) | Cada persona ve lo que le toca hacer: panel «Te toca» en «Mi inicio» y contadores en los botones y el menú. Con `false` no se calculan ni se muestran | Pedido del equipo (2026-12-13) |
| `ESTADOS_EXPEDIENTES_VISIBLES` | **`false` (apagado)** | Lista de expedientes (`/expedientes`): no se muestran el filtro ni la columna «Estado»; queda el filtro por programa. Con `true` vuelven. Solo cambia la pantalla: la API sigue entregando el estado y el detalle del expediente no cambia | Lo pidió el equipo (2026-12-14) |
| `HABILITAR_AUTOLLENADO` | `true` (encendido, solo desarrollo) | Botón «Llenar con datos de prueba» en la solicitud | Para pruebas |
| `HABILITAR_AUTOCOMPLETAR_INGRESO` | `true` (encendido, solo desarrollo) | En «Ingresar», escribe solo el usuario (p. ej. `solicitante`) y pulsa ↑: completa `@probosque.test` y la contraseña | Para pruebas |
| `PROGRAMAS_SAH_MFS_ACTIVOS` | **`false` (apagado)** | Entregable opcional: solicitud en línea y flujo de SAH y MFS. Apagado, el sistema trabaja solo con CC, PS y RHF. Para verlos sin tocar la demo: `docker compose -f docker-compose.sah-mfs.yml up --build -d` (http://localhost:3001, base propia). Ver `docs/sah-mfs/README.md` | En paralelo al sistema principal; recorrido solo por la API (equipo, 2026-12-14) |
| `CARGAR_DATOS_DEMO` | `false` (apagado) | Carga las convocatorias y los expedientes ficticios | Evitar datos ficticios en la demostración (equipo, 2026-12-14) |

Los detalles de cada uno están en `docs/decisiones.md`.

## Correr las pruebas
Con el sistema levantado:
```bash
docker compose exec backend pytest -q
```
Hay pruebas de aceptación por historia de usuario, pruebas de validaciones y **pruebas de arquitectura** que impiden romper la estructura (por ejemplo, que un módulo importe a otro). Usan una base separada (`probosque_pruebas`), nunca la de desarrollo.

## Estructura del repositorio
```
backend/    API FastAPI (núcleo, servicios compartidos, módulos, semillas, migraciones, pruebas)
frontend/   Next.js (src/app = rutas; src/modulos = por módulo; src/compartido = común)
docs/       Documentación + formatos descargables (docs/formatos/*.docx)
docker/     Configuración de pgAdmin
docker-compose.yml
```

## Documentación
- [Arquitectura y cómo extenderla](docs/arquitectura.md) ← **empieza aquí**
- [Base de datos](docs/base-de-datos.md) · [API](docs/api.md) · [Decisiones y pendientes](docs/decisiones.md) · [Cómo contribuir](docs/contribuir.md)
- [Estado del repositorio y sprints](docs/estado-del-repo.md)
- [Pruebas manuales por sprint e historia](docs/pruebas-manuales.md) (usuarios de prueba, datos y recorridos para demos)
- [Matriz de roles](docs/matriz-de-roles.xlsx)

## Problemas frecuentes
- **El puerto 5432/3000/8000/5050 ya está en uso:** cierra el programa que lo usa o cambia el puerto izquierdo en `docker-compose.yml`.
- **Windows: error `exec ./entrada.sh: no such file`:** el archivo quedó con saltos de línea CRLF. El repo trae `.gitattributes` para evitarlo; si ya clonaste, ejecuta `git rm --cached -r . && git reset --hard`.
- **Cambié algo y no se ve:** backend y frontend recargan solos; si cambiaste dependencias usa `docker compose up --build`.

### Ciclo de vida completo (3 programas completos, entregas 1 y 2)
Contratos (`contratos.*`), apoyos (`apoyos.*`), pagos (`pagos.*`), verificación (`cumplimiento.verificar`) y cierre (`cierre.ejecutar`) se asignan así: Dirección General y Restauración elaboran contratos y solicitan pagos; Jurídica revisa contratos; la Delegación valida la firma y verifica; Finanzas calcula y paga; solo la Dirección General cierra. Detalle en `docs/3-programas-completos/` y en la matriz de roles.
Entrega 2: `incidencias.*` (solo `unidad_juridica` registra suspensiones y bajas con evidencia; la Dirección las consulta), `sustituciones.*` (las dos Direcciones sustituyen una baja con la lista de espera) y, para la persona solicitante, la CLABE (HU-19) y la consulta del resultado por folio en `/mi-resultado` (HU-28).
