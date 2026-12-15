"""Roles, permisos y usuarios de prueba (Sprint 1: solo estos 4 roles).

IMPORTANTE: las contraseñas de prueba son SOLO para desarrollo local.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulos import MODULOS
from app.nucleo.seguridad import generar_hash
from app.servicios.autenticacion.modelos import Permiso, Rol, Usuario
from app.servicios.catalogo.modelos import Region

CONTRASENA_PRUEBA = "admin123"

# clave del rol -> (nombre, permisos)
ROLES = {
    "solicitante": ("Persona solicitante", ["convocatorias.consultar", "solicitudes.gestionar_propias"]),
    "delegacion_regional": ("Delegación Regional Forestal",
                            ["expedientes.ver_delegacion", "solicitudes.recibir", "visitas.ver",
                             "visitas.diagnosticar", "poligonos.ver", "poligonos.validar", "contratos.ver", "contratos.validar_firma",
                             "cumplimiento.verificar", "estudios.ver", "estudios.subir"]),
    "direccion_general": ("Dirección General de PROBOSQUE",
                          ["publicaciones.gestionar", "expedientes.ver_todos", "juridico.ver",
                           "priorizacion.gestionar", "priorizacion.ver", "comite.aprobar", "resultados.publicar",
                           "contratos.ver", "contratos.elaborar", "apoyos.ver", "pagos.ver", "pagos.solicitar",
                           "cierre.ejecutar", "incidencias.ver", "sustituciones.ver", "sustituciones.aplicar",
                           "estudios.ver", "estudios.validar"]),
    "direccion_restauracion": ("Dirección de Restauración y Fomento Forestal",
                               ["dictamenes.ver", "expedientes.ver_todos", "juridico.ver",
                                "priorizacion.gestionar", "priorizacion.ver", "resultados.publicar",
                               "contratos.ver", "contratos.elaborar", "apoyos.ver", "pagos.ver",
                               "pagos.solicitar", "cierre.ejecutar", "incidencias.ver", "sustituciones.ver",
                               "sustituciones.aplicar", "estudios.ver", "estudios.validar"]),
    "coordinador_tecnico": ("Coordinador técnico", ["visitas.ver", "visitas.programar"]),
    "tecnico_campo": ("Técnico de campo",
                      ["visitas.ver", "visitas.diagnosticar", "poligonos.capturar", "poligonos.ver",
                       "cumplimiento.visitar", "estudios.ver", "estudios.revisar"]),
    "tecnico_dictaminador": ("Técnico dictaminador",
                             ["dictamenes.ver", "dictamenes.emitir", "poligonos.ver", "visitas.ver",
                              "expedientes.ver_todos", "estudios.ver", "estudios.revisar"]),
    # Sprint 4 y 5. Sus permisos se asignan con cada módulo (juridico.*, priorizacion.*, apoyos.*).
    "unidad_juridica": ("Unidad Jurídica", ["juridico.dictaminar", "juridico.ver", "priorizacion.ver", "contratos.ver",
                         "contratos.revisar", "incidencias.ver", "incidencias.registrar"]),
    "finanzas": ("Dirección de Administración y Finanzas",
                 ["apoyos.calcular", "apoyos.ver", "pagos.ver", "pagos.registrar"]),
}

USUARIOS = [
    ("solicitante@probosque.test", "Sofía", "Solicitante", "Prueba", "solicitante", None),
    ("delegacion.toluca@probosque.test", "Daniel", "Delegación", "Toluca", "delegacion_regional", "I"),
    ("direccion.general@probosque.test", "Gabriela", "Dirección", "General", "direccion_general", None),
    ("direccion.restauracion@probosque.test", "Raúl", "Restauración", "Forestal", "direccion_restauracion", None),
    ("coordinador.tecnico@probosque.test", "Carmen", "Coordinación", "Técnica", "coordinador_tecnico", None),
    ("tecnico.campo@probosque.test", "Tomás", "Técnico", "Campo", "tecnico_campo", None),
    ("tecnico.campo2@probosque.test", "Teresa", "Técnica", "Campo", "tecnico_campo", None),
    ("tecnico.dictaminador@probosque.test", "Diana", "Técnica", "Dictaminadora", "tecnico_dictaminador", None),
    ("unidad.juridica@probosque.test", "Julia", "Unidad", "Jurídica", "unidad_juridica", None),
    ("finanzas@probosque.test", "Fernando", "Finanzas", "Administración", "finanzas", None),
    # Solicitantes de demostración (ficticios): varias solicitudes por convocatoria.
    ("solicitante2@probosque.test", "Sara", "Solicitante", "Dos", "solicitante", None),
    ("solicitante3@probosque.test", "Sergio", "Solicitante", "Tres", "solicitante", None),
    ("solicitante4@probosque.test", "Silvia", "Solicitante", "Cuatro", "solicitante", None),
    ("solicitante5@probosque.test", "Saúl", "Solicitante", "Cinco", "solicitante", None),
    ("solicitante6@probosque.test", "Sonia", "Solicitante", "Seis", "solicitante", None),
]


def cargar(sesion: Session) -> None:
    permisos = {p.clave: p for p in sesion.scalars(select(Permiso))}
    for modulo in MODULOS:
        for definicion in modulo.permisos:
            if definicion.clave not in permisos:
                permisos[definicion.clave] = Permiso(clave=definicion.clave, descripcion=definicion.descripcion)
                sesion.add(permisos[definicion.clave])
    sesion.flush()
    roles = {r.clave: r for r in sesion.scalars(select(Rol))}
    for clave, (nombre, claves_permisos) in ROLES.items():
        rol = roles.get(clave) or Rol(clave=clave, nombre=nombre)
        sesion.add(rol)
        rol.nombre = nombre
        rol.permisos = [permisos[c] for c in claves_permisos]
        roles[clave] = rol
    sesion.flush()
    regiones = {r.clave: r for r in sesion.scalars(select(Region))}
    existentes = {u.correo for u in sesion.scalars(select(Usuario))}
    for correo, nombre, apellido_paterno, apellido_materno, clave_rol, clave_region in USUARIOS:
        if correo not in existentes:
            sesion.add(Usuario(correo=correo, nombre=nombre, hash_contrasena=generar_hash(CONTRASENA_PRUEBA),
                               apellido_paterno=apellido_paterno, apellido_materno=apellido_materno,
                               rol_id=roles[clave_rol].id,
                               region_id=regiones[clave_region].id if clave_region else None))
    sesion.flush()
