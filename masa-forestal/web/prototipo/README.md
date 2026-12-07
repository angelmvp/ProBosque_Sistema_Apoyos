# Interfaz de historial municipal

La interfaz HTML/CSS/JavaScript se encuentra en `dist/` y solo muestra datos reales. Para instalar y ejecutar la aplicación completa con API local, consulta el [README del módulo](../../README.md).

La consulta anual incluye municipio o todo el Estado de México, rango de años, tabla de superficies y cambios, mapa y línea de tiempo. El total estatal exige datos compatibles de los 125 municipios. Las hectáreas proceden de la cartografía pública MapBiomas; los diagnósticos CDSE se mantienen separados de esas superficies.

El mapa alterna entre cambio anual (naranja para disminuciones y azul para aumentos) y proporción forestal municipal (amarillo claro a azul oscuro), con escalas fijas entre años. La API admite la consulta estatal con `municipality=15` y `frequency=anual`; esta opción no inicia trabajos CDSE.

Funciones del Sprint 3: comparación entre fechas con dos mapas, tipos de masa forestal, uso de suelo y especies (con mapa de ubicación de MapBiomas para un municipio o el estado), origen probable de los cambios y análisis en gráficas y texto (`charts.js`). El mapa de ubicación y las transiciones requieren el servidor local con internet.

Las pruebas se ejecutan desde esta carpeta con `node --test tests/*.test.mjs`. El módulo de reglas conserva casos de demostración y bimestres para comprobar comportamientos internos históricos; esas opciones no están disponibles en la interfaz.
