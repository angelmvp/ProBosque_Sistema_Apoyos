# Cómo contribuir

- Ramas: `main` estable; trabajo en `feature/hu-XX-descripcion`; cambios por pull request revisado por otra persona.
- Todo en español (código, commits, documentación).
- Antes de subir: `docker compose exec backend pytest -q` y, si tocaste el frontend, `docker compose exec frontend npm run tipos`.
- Respeta las capas: un módulo **no** importa a otro (la prueba de arquitectura falla).
- Cambios en la base: migración Alembic, nunca editar tablas a mano.
- Cada criterio de aceptación nuevo (`HU-XX-CA-N`) lleva su prueba con ese nombre en el docstring.
- Regenera la matriz de roles con `python scripts/generar_matriz_roles.py` desde la raíz; requiere `openpyxl` y genera `docs/matriz-de-roles.xlsx`.
- **Pantallas: la referencia son los mockups del equipo** (`mockupsIMG/Mockups_HTML/HUxx*.dc.html`, carpeta versionada en el repositorio). Antes de hacer o cambiar una pantalla, ábrelos y sigue sus campos, rótulos y acciones; no inventes. Si algo no está en el mockup o hay que apartarse de él, anótalo en `docs/decisiones.md` como diferencia por confirmar. `mockupsIMG/Mockups_HTML/desarrollado/` solo muestra lo ya construido, no es referencia.

2
4
2
3
1
1
2
2
2
4
