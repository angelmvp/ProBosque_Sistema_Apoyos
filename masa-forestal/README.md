# Masa forestal · Módulo de análisis

Entrega del Sprint 3: las cinco historias de usuario del módulo (HU-MAF-01 a HU-MAF-05, según `MasaForestal_Modulo_v1.3.xlsx`) por municipio o para todo el Estado de México. La interfaz utiliza únicamente datos reales.

**Cómo consultar:** elige el territorio (un municipio o todo el estado) y después el **tipo de consulta**:

- **Un solo año:** el botón **Consultar historial** muestra la superficie forestal del año y su cambio respecto al anterior.
- **Entre dos fechas:** **Consultar historial** muestra todos los años del periodo, y **Hacer comparación entre fechas** compara directamente los dos años, con los mapas de solo esas dos fechas.

Los dos botones muestran además los tipos de masa forestal, el uso de suelo con su ubicación en el mapa (MapBiomas), las especies del INFyS, el origen probable de los cambios y el análisis en gráficas y texto, con eventos marcados en la línea de tiempo.

| Historia | Dónde aparece |
| --- | --- |
| HU-MAF-01 | Tabla, mapa y línea de tiempo del historial. |
| HU-MAF-02 | Comparación entre fechas y sus dos mapas. |
| HU-MAF-03 | Sección «Origen de los cambios» (con un solo año, respecto al año anterior). |
| HU-MAF-04 | Sección «Tipos de masa forestal y especies» y mapa de uso de suelo. |
| HU-MAF-05 | Panel de análisis en gráficas y texto. |

El cálculo de biomasa y CO2 (MAF-N-02) se pospuso por decisión del equipo. Los orígenes se presentan como probables; no están confirmados en campo.

**Conexión a internet:** el mapa de ubicación de cada uso de suelo y las transiciones del origen de los cambios se consultan a la API pública de MapBiomas México desde el servidor local (no requiere cuenta). Las transiciones consultadas se guardan en `data/servidor/transiciones/` y después funcionan sin conexión. Sin internet, el mapa muestra franjas proporcionales y la consulta de origen informa el error; el resto funciona con los datos incluidos.

**Incendios oficiales de CONAFOR:** `data/origenes/incendios-conafor.csv` contiene, por municipio y año (2017–2024), los incendios en vegetación forestal (bosque, selva o manglar) del «Concentrado Nacional de Polígonos de Incendios Forestales» publicado por CONAFOR en IDEFOR. El origen de los cambios los cruza con las transiciones: un incendio aclara las pérdidas que admiten varias causas, y un incendio sin pérdida de bosque asociada no se considera contradicción (puede ser superficial). Se regenera con `python scripts/importar_incendios_conafor.py` (requiere internet). Las capas 2017–2019 contienen muchos menos incendios que 2020–2024; CONAFOR aún no publica 2025. Detalle en `incendios-conafor-auditoria.json`.

**Registros de incidentes (opcional):** copia `data/origenes/plantilla-registros.csv` como `data/origenes/registros.csv` y agrega filas `municipio_cvegeo,anio,origen,superficie_ha,fuente,observaciones`. Orígenes válidos: `incendio`, `tala`, `plaga`, `cambio_uso_agropecuario`, `urbanizacion`, `infraestructura`, `reforestacion`, `regeneracion_natural`, `fenomeno_natural`, `otro`.

**Especies:** `web/prototipo/dist/data/especies.json` contiene las comunidades vegetales y las especies registradas en sitios del INFyS 2015–2020 (CONAFOR). Se regenera con `scripts/preparar_especies.py --infys RUTA\INFyS_2015_2020_Mexico.xlsx` (libro descargable en https://idefor.cnf.gob.mx/documents/1078).

Selecciona **Consultar → Todo el Estado de México** para sumar el historial de los 125 municipios. Cada cambio compara el total con el año anterior; si falta un municipio o las fuentes no son compatibles, no se publica un total parcial. La serie disponible comprende 2017–2025.

En **Colorear mapa por**, elige **Cambio anual (%)** para distinguir disminuciones en naranja, aumentos en azul y ausencia de cambio en blanco, o **Superficie forestal (%)** para ver la proporción municipal de amarillo claro a azul oscuro. Las escalas son fijas entre años; el gris indica ausencia de datos o de base porcentual. La actualización CDSE se ofrece solo en consultas municipales.

Este módulo es independiente del portal de apoyos. Sirve su propia interfaz HTML/CSS/JavaScript y una API Python en `http://127.0.0.1:4173/`. No necesita instalar PostgreSQL ni compilar el frontend.

## Ejecutar con Docker

Desde la raíz del repositorio, `docker compose up --build -d` arranca el módulo junto con el portal (servicio `masa-forestal`, http://127.0.0.1:4173/); no hace falta Python ni `.venv`. Para levantar solo este módulo: `docker compose up --build -d masa-forestal`. La base SQLite y las cachés quedan en el volumen `datos_masa`, separadas de las de una ejecución sin Docker (`data/servidor/`). El `.env` de CDSE de esta carpeta se lee igual.

No lo ejecutes con Docker y a mano a la vez: ambos usan el puerto 4173.

## Instalar y ejecutar en Windows

Requisitos: Git y Python **3.12** de [python.org](https://www.python.org/downloads/). Internet se necesita para descargar el proyecto, instalar las dependencias y actualizar CDSE.

Clona la rama y entra al módulo:

```powershell
git clone --branch masa-forestal-v6 --single-branch https://github.com/angelmvp/ProBosque_Sistema_Apoyos.git
cd ProBosque_Sistema_Apoyos
cd masa-forestal
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-geospatial.txt
```

Inicia el servidor:

```powershell
.\.venv\Scripts\python.exe server/http_server.py
```

Abre **http://127.0.0.1:4173/**. Mantén la terminal abierta y detén el servidor con **Ctrl+C**. Si el puerto está ocupado, utiliza `server/http_server.py --port 4174` y abre el puerto elegido.

También puedes ejecutar `./iniciar-web.ps1` después de crear el entorno. Si PowerShell bloquea el script, utiliza el comando directo de Python anterior; no necesitas cambiar la política de ejecución.

Si ya tienes una copia, guarda tus cambios locales y ejecuta estos comandos desde la carpeta del repositorio. El primero permite descargar la rama nueva incluso si clonaste únicamente una rama anterior.

```powershell
git remote set-branches --add origin masa-forestal-v6
git fetch origin masa-forestal-v6
git switch masa-forestal-v6
git pull --ff-only origin masa-forestal-v6
cd masa-forestal
```

Después sigue la instalación del entorno si aún no lo tienes.

## Credenciales CDSE (opcional para consultar el historial)

**Consultar historial** lee los datos públicos incluidos y funciona sin credenciales de CDSE. **Actualizar CDSE** consulta el catálogo y la calidad de observaciones Sentinel; requiere un cliente OAuth de servidor de [Copernicus Data Space](https://shapps.dataspace.copernicus.eu/dashboard/).

Para configurar ese cliente, copia la plantilla si todavía no tienes `.env`:

```powershell
Copy-Item .env.example .env
```

Completa en ese archivo `CDSE_CLIENT_ID` y `CDSE_CLIENT_SECRET`. No uses tu contraseña de CDSE. El servidor también admite esas variables de entorno. Las credenciales se leen en el servidor y no se entregan al navegador. `.env` queda excluido de Git; no lo subas ni lo incluyas en capturas.

La primera ejecución crea una base SQLite y cachés locales en `data/servidor/`. Cada computadora guarda sus propios diagnósticos y trabajos; Git no los sincroniza. Las solicitudes a CDSE pueden consumir la cuota de la cuenta configurada.

## macOS y Linux

Con Python 3.12 instalado, desde la carpeta `masa-forestal`:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-geospatial.txt
.venv/bin/python server/http_server.py
```

Para CDSE, crea `.env` a partir de `.env.example` y completa sus valores localmente. La instalación y las pruebas de esta entrega se verifican en Windows con Python 3.12; los comandos de macOS/Linux no implican una comprobación en esos sistemas.

## Datos y alcance

- **Superficie:** hectáreas de las clases bosque templado, tropical seco, tropical húmedo y manglar de MapBiomas México, Colección 1. Se excluyen cultivos y plantaciones. La serie visible comprende 2017–2025 e incluye internamente 2016 como referencia para el primer cambio.
- **Cambios:** diferencias entre superficies cartografiadas de años consecutivos. No equivalen por sí solas a una medición validada de deforestación o recuperación.
- **Mapa:** límites municipales INEGI de diciembre de 2025, simplificados para visualización. El color muestra el cambio anual o la proporción forestal de cada municipio, no píxeles clasificados de bosque. El límite territorial de MapBiomas puede diferir del límite INEGI.
- **Sentinel:** revisión de catálogo y calidad SCL mediante CDSE para los 125 municipios, en años completos desde 2017. No produce las hectáreas mostradas. El clasificador forestal propio permanece sin validación suficiente; las cifras conservan su atribución MapBiomas.
- **Uso de suelo, ubicación y transiciones:** clases de cobertura y uso de suelo de MapBiomas (17 clases) para el territorio, mapa anual de ubicación recortado al límite INEGI y transiciones entre clases para el origen probable de los cambios.
- **Especies:** sitios de muestreo del INFyS 2015–2019; indican presencia registrada, no superficie. Los registros solo a nivel de género se señalan y los no identificados se excluyen.
- **Integridad:** se verifican origen, unidades, clases, sumas, municipios y huellas SHA-256. Esta comprobación técnica no certifica exactitud forestal local. No edites ni reformatees los archivos de datos incluidos; sus bytes se conservan mediante `.gitattributes`.

Fuentes: [Proyecto MapBiomas México](https://mexico.mapbiomas.org/) (Colección 1, CC-BY), [Marco Geoestadístico de INEGI](https://www.inegi.org.mx/temas/mg/) y [Sentinel-2 L2A de CDSE](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Data/S2L2A.html). Se conservan procedencia, fechas de consulta y manifiestos junto a los datos. Los resultados del piloto incluidos son diagnósticos históricos, no una clasificación forestal validada.

## Comprobaciones

Desde `masa-forestal`, con el entorno instalado:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -q
```

Las pruebas del servidor, cartografía y operación usan bases temporales y proveedores de prueba; no requieren credenciales ni consumen la API CDSE. Para las pruebas JavaScript, instala Node.js y ejecuta:

```powershell
node --test web/prototipo/tests/*.test.mjs
```

Node.js solo se necesita para esas pruebas. El funcionamiento de la página usa JavaScript del navegador.

## Archivos del módulo

- `web/prototipo/dist/`: interfaz y copia pública de datos.
- `server/`: API local, cartografía, trabajos, caché, control de solicitudes, mapa de uso de suelo (`land_use_tiles.py`) y transiciones e incidentes (`change_origins.py`).
- `scripts/`: cliente CDSE, cálculo de calidad temporal y preparación de especies (`preparar_especies.py`).
- `config/`: metodología y límites operativos.
- `data/`: fuentes públicas y diagnósticos históricos necesarios para el arranque y las comprobaciones.
- `tests/`: pruebas de la aplicación incluida.

Este paquete no incluye modelos ni todos los experimentos de investigación del proyecto original. El dictamen histórico guardado en `data/piloto/validacion/` conserva referencias a evidencias de investigación que no forman parte de esta entrega; el servidor solo utiliza de él la huella de la metodología para reconocer los diagnósticos importados.

El servidor escucha únicamente en la computadora local. Subir esta rama a GitHub distribuye el código y los datos; no publica automáticamente un servicio web en Internet.
