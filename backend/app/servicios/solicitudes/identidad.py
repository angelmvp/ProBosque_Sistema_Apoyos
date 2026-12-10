"""Datos que se deducen del formato de la CURP o de la clave de elector del INE (correcciones HU-04/05).

No se consulta ningún padrón: solo se lee la estructura de la clave.
- CURP (18): posiciones 5-10 fecha AAMMDD, 11 sexo (H/M), 12-13 entidad (clave RENAPO),
  17 diferenciador de siglo (dígito = 1900, letra = 2000).
- Clave de elector (18): 6 letras, 7-12 fecha AAMMDD, 13-14 entidad (01-32, clave INEGI),
  15 sexo (H/M), 16-18 homoclave.
"""
from datetime import date
import re

EXTRANJERO = "Nacido(a) en el extranjero"

# Clave RENAPO de entidad en la CURP.
ENTIDADES_CURP = {
    "AS": "Aguascalientes", "BC": "Baja California", "BS": "Baja California Sur", "CC": "Campeche",
    "CL": "Coahuila", "CM": "Colima", "CS": "Chiapas", "CH": "Chihuahua", "DF": "Ciudad de México",
    "DG": "Durango", "GT": "Guanajuato", "GR": "Guerrero", "HG": "Hidalgo", "JC": "Jalisco",
    "MC": "Estado de México", "MN": "Michoacán", "MS": "Morelos", "NT": "Nayarit", "NL": "Nuevo León",
    "OC": "Oaxaca", "PL": "Puebla", "QT": "Querétaro", "QR": "Quintana Roo", "SP": "San Luis Potosí",
    "SL": "Sinaloa", "SR": "Sonora", "TC": "Tabasco", "TS": "Tamaulipas", "TL": "Tlaxcala",
    "VZ": "Veracruz", "YN": "Yucatán", "ZS": "Zacatecas", "NE": EXTRANJERO,
}

# Clave INEGI de entidad en la clave de elector.
ENTIDADES_INEGI = {
    "01": "Aguascalientes", "02": "Baja California", "03": "Baja California Sur", "04": "Campeche",
    "05": "Coahuila", "06": "Colima", "07": "Chiapas", "08": "Chihuahua", "09": "Ciudad de México",
    "10": "Durango", "11": "Guanajuato", "12": "Guerrero", "13": "Hidalgo", "14": "Jalisco",
    "15": "Estado de México", "16": "Michoacán", "17": "Morelos", "18": "Nayarit", "19": "Nuevo León",
    "20": "Oaxaca", "21": "Puebla", "22": "Querétaro", "23": "Quintana Roo", "24": "San Luis Potosí",
    "25": "Sinaloa", "26": "Sonora", "27": "Tabasco", "28": "Tamaulipas", "29": "Tlaxcala",
    "30": "Veracruz", "31": "Yucatán", "32": "Zacatecas",
}

PATRON_CURP = re.compile(r"[A-Z]{4}(\d{6})([HM])([A-Z]{2})[A-Z]{3}([A-Z0-9])\d")
PATRON_CLAVE_ELECTOR = re.compile(r"[A-Z]{6}(\d{6})(\d{2})([HM])[A-Z0-9]{3}")


def _fecha(aammdd: str, siglo: int) -> str | None:
    try:
        return date(siglo + int(aammdd[:2]), int(aammdd[2:4]), int(aammdd[4:6])).isoformat()
    except ValueError:
        return None


def desde_curp(curp: str) -> dict[str, str] | None:
    coincidencia = PATRON_CURP.fullmatch(curp.strip().upper())
    if not coincidencia:
        return None
    fecha, sexo, entidad, siglo = coincidencia.groups()
    nacimiento = _fecha(fecha, 1900 if siglo.isdigit() else 2000)
    if nacimiento is None or entidad not in ENTIDADES_CURP:
        return None
    return {"fecha_nacimiento": nacimiento, "sexo": sexo, "entidad_nacimiento": ENTIDADES_CURP[entidad]}


def desde_clave_elector(clave: str, hoy: date | None = None) -> dict[str, str] | None:
    coincidencia = PATRON_CLAVE_ELECTOR.fullmatch(clave.strip().upper())
    if not coincidencia:
        return None
    fecha, entidad, sexo = coincidencia.groups()
    hoy = hoy or date.today()
    # La clave no indica el siglo: si el año de dos dígitos aún no llega, es de 2000; si no, de 1900.
    siglo = 2000 if int(fecha[:2]) <= hoy.year % 100 else 1900
    nacimiento = _fecha(fecha, siglo)
    if nacimiento is None or entidad not in ENTIDADES_INEGI:
        return None
    return {"fecha_nacimiento": nacimiento, "sexo": sexo, "entidad_nacimiento": ENTIDADES_INEGI[entidad]}


def deducir(datos: dict) -> dict[str, str] | None:
    """Fecha de nacimiento, sexo y entidad de nacimiento según el tipo de identificación elegido."""
    if datos.get("tipo_identificacion") == "INE":
        return desde_clave_elector(str(datos.get("folio_identificacion", ""))) or desde_curp(
            str(datos.get("curp", "")))
    return desde_curp(str(datos.get("curp", "")))
