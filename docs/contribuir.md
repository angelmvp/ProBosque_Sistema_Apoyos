# Cómo contribuir

- Ramas: `main` estable; trabajo en `feature/hu-XX-descripcion`; cambios por pull request revisado por otra persona.
- Todo en español (código, commits, documentación).
- Antes de subir: `docker compose exec backend pytest -q` y, si tocaste el frontend, `docker compose exec frontend npm run tipos`.
- Respeta las capas: un módulo **no** importa a otro (la prueba de arquitectura falla).
- Cambios en la base: migración Alembic, nunca editar tablas a mano.
- Cada criterio de aceptación nuevo (`HU-XX-CA-N`) lleva su prueba con ese nombre en el docstring.
- Regenera la matriz de roles con `python scripts/generar_matriz_roles.py` desde la raíz; requiere `openpyxl` y genera `docs/matriz-de-roles.xlsx`.
- **Pantallas: la referencia son los mockups del equipo** (`mockupsIMG/Mockups_HTML/HUxx*.dc.html`, carpeta versionada en el repositorio). Antes de hacer o cambiar una pantalla, ábrelos y sigue sus campos, rótulos y acciones; no inventes. Si algo no está en el mockup o hay que apartarse de él, anótalo en `docs/decisiones.md` como diferencia por confirmar. `mockupsIMG/Mockups_HTML/desarrollado/` solo muestra lo ya construido, no es referencia.
- **Orden del trabajo de pantallas:** 1) el equipo diseña el mockup, 2) el equipo lo aprueba, 3) solo entonces se desarrolla e integra al proyecto. Claude (y cualquier persona) no diseña una pantalla por su cuenta: no se inventan layout, paleta ni componentes, ni se "completa" una historia sin mockup aprobado. Si una HU no tiene mockup en `mockupsIMG/Mockups_HTML/` (hay `HU01` a `HU45` y variantes `b`, `c`…), se pide al equipo antes de programar.
- **Aviso sobre `desarrollado/`:** esa carpeta y las pantallas del frontend de las HU-17 a HU-26 (salvo HU-19, 25, 28 y 35, que se hicieron con sus mockups) se generaron automáticamente porque una sesión de Claude asumió que debía crear el diseño con la paleta del proyecto. Fue un error de proceso: `desarrollado/` no es referencia ni debe copiarse. **Ya se rehicieron contra los mockups originales** (2026-12-09, ver `docs/decisiones.md`, sección «Rollback de pantallas…»). Lo que sigue pendiente es la prueba manual del flujo completo de los 3 programas y las correcciones del profesor.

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
