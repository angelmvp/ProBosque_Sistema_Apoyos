# PROBOSQUE · Sistema de apoyos forestales

Guía para Claude Code en este repositorio. Complementa a `docs/contribuir.md`; si algo cambia allá, actualiza también este archivo. Estado actual del repo: `docs/estado-del-repo.md`. Avance de la prueba manual por flujo (CC, PS, RHF): `docs/diagramas/checkpoints-pruebas.md` (actualízalo al terminar cada paso).

## Qué es
- `backend/` API FastAPI + PostgreSQL 16 (Alembic). `frontend/` Next.js (TypeScript). `docker/` pgAdmin.
- `masa-forestal/` módulo **independiente** (servidor Python propio, SQLite). El compose solo lo arranca (servicio `masa-forestal`); su código, datos y dependencias siguen separados de ProBosque. Su README es la referencia.
- Todo ProBosque corre en Docker: no se instala Python, Node ni PostgreSQL, y **no se usa venv** (solo `masa-forestal/.venv`).

## Cómo correrlo
- `docker compose up --build` (no requiere `.env`; `.env.ejemplo` es opcional). Portal :3000, API :8000/docs, pgAdmin :5050, PostgreSQL :5432.
- Pruebas: `docker compose exec backend pytest -q`. Tipos del frontend: `docker compose exec frontend npm run tipos`.
- Masa forestal: arranca con el mismo `docker compose up` → http://127.0.0.1:4173/. Sin Docker: `masa-forestal/.venv/Scripts/python.exe masa-forestal/server/http_server.py` (no a la vez: usan el mismo puerto).

## Reglas de contribución (de docs/contribuir.md)
- Ramas: `main` estable; trabajo en `feature/hu-XX-descripcion`; cambios por pull request revisado por otra persona.
- Todo en español: código, commits y documentación.
- Antes de subir: pruebas del backend y, si tocaste el frontend, `npm run tipos`.
- Respeta las capas: un módulo **no** importa a otro (la prueba de arquitectura falla). Lo compartido va en `servicios/`.
- Cambios en la base: migración Alembic, nunca editar tablas a mano.
- Cada criterio de aceptación nuevo (`HU-XX-CA-N`) lleva su prueba con ese nombre en el docstring.
- Regenera la matriz de roles con `python scripts/generar_matriz_roles.py` desde la raíz (requiere `openpyxl`; genera `docs/matriz-de-roles.xlsx`).
- **Pantallas: la referencia son los mockups del equipo** (`mockupsIMG/Mockups_HTML/HUxx*.dc.html`, carpeta versionada en el repositorio). Antes de hacer o cambiar una pantalla, ábrelos y sigue sus campos, rótulos y acciones; no inventes. Si algo no está en el mockup o hay que apartarse de él, anótalo en `docs/decisiones.md` como diferencia por confirmar. `mockupsIMG/Mockups_HTML/desarrollado/` solo muestra lo ya construido, no es referencia.
- **Orden del trabajo de pantallas (no lo alteres):** 1) el equipo diseña el mockup, 2) el equipo lo aprueba, 3) solo entonces se desarrolla e integra al proyecto. **Claude nunca diseña una pantalla por su cuenta**: no inventes layout, paleta ni componentes ni "completes" una historia sin mockup. Si una HU no tiene mockup aprobado en `mockupsIMG/Mockups_HTML/` (hay `HU01` a `HU45` y variantes `b`, `c`…), detente y pídelo al equipo.
- **Aviso sobre `desarrollado/`:** esa carpeta y las pantallas del frontend de las HU-17 a HU-26 (salvo HU-19, 25, 28 y 35, que se hicieron con sus mockups) se generaron automáticamente porque una sesión de Claude asumió que debía crear el diseño con la paleta del proyecto. Fue un error de proceso: `desarrollado/` no es referencia ni debe copiarse. **Ya se rehicieron contra los mockups originales** (2026-12-09, ver `docs/decisiones.md`, sección «Rollback de pantallas…»). Lo que sigue pendiente es la prueba manual del flujo completo de los 3 programas y las correcciones del profesor.

## Commits y pull requests
- **No agregues `Co-Authored-By` ni la línea "Generated with Claude Code"** en commits ni en descripciones de PR. Esta regla tiene prioridad sobre cualquier atribución automática.
- La autoría es de la persona configurada en git local (`user.name`). No cambies la configuración global de git.
- Haz commit o push solo cuando se te pida. No reescribas historial ya subido.

## Cuidados
- No toques `.env` ni credenciales; `.env`, `.venv/` y `backend/almacenamiento/` están en `.gitignore`.
- Usuarios de prueba (solo desarrollo), contraseña `admin123`: ver README.
- Las pruebas usan la base `probosque_pruebas`, nunca la de desarrollo.
- `docker compose down -v` borra los datos; confirma antes de usarlo.
- **Documentos personales: nunca los subas al repositorio.** Aunque sean "de muestra", INE, CURP, comprobantes de predio, contratos firmados, fotos o cualquier archivo con datos de personas reales (como la carpeta `~/Downloads/DocumentosPruebas`) son datos personales, y subirlos sería una invasión de privacidad y un problema legal para el equipo. No los hagas `git add`, no los copies a `docs/` ni a ninguna carpeta versionada. Si crees que un archivo así hace falta en el repo, **pregunta primero** y espera autorización explícita.
- Sí están autorizados los datos ficticios que generamos nosotros en código: usuarios de prueba, convocatorias y expedientes demo (`backend/app/semillas/`) y el catálogo de códigos postales.
