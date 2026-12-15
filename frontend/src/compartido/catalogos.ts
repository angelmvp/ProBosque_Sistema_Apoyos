/** Catálogos del Registro de Información (FO-PB-502) y lectura de CURP / clave de elector.
 *  Correcciones del equipo a HU-04/05 (ver docs/decisiones.md). La misma lógica vive en
 *  backend/app/servicios/solicitudes/identidad.py; si cambias una, cambia la otra. */

export const ESTADOS_CIVILES = ["Soltero(a)", "Casado(a)", "Unión libre", "Divorciado(a)", "Separado(a)", "Viudo(a)"];

export const GRADOS_ESTUDIO = [
  "Sin estudios", "Primaria", "Secundaria", "Bachillerato", "Carrera técnica", "Licenciatura", "Posgrado",
];

export const TIPOS_IDENTIFICACION: [string, string][] = [
  ["INE", "Credencial para votar (INE)"],
  ["Pasaporte", "Pasaporte mexicano"],
];

export const ENTIDADES = [
  "Estado de México", "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Chiapas",
  "Chihuahua", "Ciudad de México", "Coahuila", "Colima", "Durango", "Guanajuato", "Guerrero", "Hidalgo",
  "Jalisco", "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla", "Querétaro",
  "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala",
  "Veracruz", "Yucatán", "Zacatecas",
];

export const EXTRANJERO = "Nacido(a) en el extranjero";

export const PAISES = [
  "México", "Afganistán", "Albania", "Alemania", "Andorra", "Angola", "Antigua y Barbuda", "Arabia Saudita",
  "Argelia", "Argentina", "Armenia", "Australia", "Austria", "Azerbaiyán", "Bahamas", "Bangladés", "Barbados",
  "Baréin", "Bélgica", "Belice", "Benín", "Bielorrusia", "Bolivia", "Bosnia y Herzegovina", "Botsuana",
  "Brasil", "Brunéi", "Bulgaria", "Burkina Faso", "Burundi", "Bután", "Cabo Verde", "Camboya", "Camerún",
  "Canadá", "Catar", "Chad", "Chile", "China", "Chipre", "Colombia", "Comoras", "Corea del Norte",
  "Corea del Sur", "Costa de Marfil", "Costa Rica", "Croacia", "Cuba", "Dinamarca", "Dominica", "Ecuador",
  "Egipto", "El Salvador", "Emiratos Árabes Unidos", "Eritrea", "Eslovaquia", "Eslovenia", "España",
  "Estados Unidos", "Estonia", "Esuatini", "Etiopía", "Filipinas", "Finlandia", "Fiyi", "Francia", "Gabón",
  "Gambia", "Georgia", "Ghana", "Granada", "Grecia", "Guatemala", "Guinea", "Guinea-Bisáu",
  "Guinea Ecuatorial", "Guyana", "Haití", "Honduras", "Hungría", "India", "Indonesia", "Irak", "Irán",
  "Irlanda", "Islandia", "Islas Marshall", "Islas Salomón", "Israel", "Italia", "Jamaica", "Japón",
  "Jordania", "Kazajistán", "Kenia", "Kirguistán", "Kiribati", "Kuwait", "Laos", "Lesoto", "Letonia",
  "Líbano", "Liberia", "Libia", "Liechtenstein", "Lituania", "Luxemburgo", "Macedonia del Norte",
  "Madagascar", "Malasia", "Malaui", "Maldivas", "Malí", "Malta", "Marruecos", "Mauricio", "Mauritania",
  "Micronesia", "Moldavia", "Mónaco", "Mongolia", "Montenegro", "Mozambique", "Myanmar", "Namibia", "Nauru",
  "Nepal", "Nicaragua", "Níger", "Nigeria", "Noruega", "Nueva Zelanda", "Omán", "Países Bajos", "Pakistán",
  "Palaos", "Palestina", "Panamá", "Papúa Nueva Guinea", "Paraguay", "Perú", "Polonia", "Portugal",
  "Reino Unido", "República Centroafricana", "República Checa", "República del Congo",
  "República Democrática del Congo", "República Dominicana", "Ruanda", "Rumania", "Rusia", "Samoa",
  "San Cristóbal y Nieves", "San Marino", "San Vicente y las Granadinas", "Santa Lucía",
  "Santo Tomé y Príncipe", "Senegal", "Serbia", "Seychelles", "Sierra Leona", "Singapur", "Siria", "Somalia",
  "Sri Lanka", "Sudáfrica", "Sudán", "Sudán del Sur", "Suecia", "Suiza", "Surinam", "Tailandia", "Tanzania",
  "Tayikistán", "Timor Oriental", "Togo", "Tonga", "Trinidad y Tobago", "Túnez", "Turkmenistán", "Turquía",
  "Tuvalu", "Ucrania", "Uganda", "Uruguay", "Uzbekistán", "Vanuatu", "Vaticano", "Venezuela", "Vietnam",
  "Yemen", "Yibuti", "Zambia", "Zimbabue",
];

const ENTIDADES_CURP: Record<string, string> = {
  AS: "Aguascalientes", BC: "Baja California", BS: "Baja California Sur", CC: "Campeche", CL: "Coahuila",
  CM: "Colima", CS: "Chiapas", CH: "Chihuahua", DF: "Ciudad de México", DG: "Durango", GT: "Guanajuato",
  GR: "Guerrero", HG: "Hidalgo", JC: "Jalisco", MC: "Estado de México", MN: "Michoacán", MS: "Morelos",
  NT: "Nayarit", NL: "Nuevo León", OC: "Oaxaca", PL: "Puebla", QT: "Querétaro", QR: "Quintana Roo",
  SP: "San Luis Potosí", SL: "Sinaloa", SR: "Sonora", TC: "Tabasco", TS: "Tamaulipas", TL: "Tlaxcala",
  VZ: "Veracruz", YN: "Yucatán", ZS: "Zacatecas", NE: EXTRANJERO,
};

export type DatosDeducidos = { fecha_nacimiento: string; sexo: string; entidad_nacimiento: string };

function fecha(aammdd: string, siglo: number): string | null {
  const anio = siglo + Number(aammdd.slice(0, 2));
  const mes = Number(aammdd.slice(2, 4));
  const dia = Number(aammdd.slice(4, 6));
  const valor = new Date(Date.UTC(anio, mes - 1, dia));
  if (valor.getUTCMonth() !== mes - 1 || valor.getUTCDate() !== dia) return null;
  return valor.toISOString().slice(0, 10);
}

/** CURP: AAAA AAMMDD S EE CCC D V → fecha, sexo y entidad de nacimiento. */
export function desdeCurp(curp: string): DatosDeducidos | null {
  const partes = /^[A-Z]{4}(\d{6})([HM])([A-Z]{2})[A-Z]{3}([A-Z0-9])\d$/.exec(curp.trim().toUpperCase());
  if (!partes) return null;
  const [, aammdd, sexo, entidad, siglo] = partes;
  const nacimiento = fecha(aammdd, /\d/.test(siglo) ? 1900 : 2000);
  const nombre = ENTIDADES_CURP[entidad];
  return nacimiento && nombre ? { fecha_nacimiento: nacimiento, sexo, entidad_nacimiento: nombre } : null;
}

/** Clave de elector (INE): 6 letras, AAMMDD, entidad 01-32 (INEGI), sexo, 3 de homoclave. */
export function desdeClaveElector(clave: string): DatosDeducidos | null {
  const partes = /^[A-Z]{6}(\d{6})(\d{2})([HM])[A-Z0-9]{3}$/.exec(clave.trim().toUpperCase());
  if (!partes) return null;
  const [, aammdd, entidad, sexo] = partes;
  const indice = Number(entidad);
  if (indice < 1 || indice > 32) return null;
  // Orden INEGI (01 Aguascalientes … 15 México … 32 Zacatecas).
  const inegi = [
    "Aguascalientes", "Baja California", "Baja California Sur", "Campeche", "Coahuila", "Colima", "Chiapas",
    "Chihuahua", "Ciudad de México", "Durango", "Guanajuato", "Guerrero", "Hidalgo", "Jalisco",
    "Estado de México", "Michoacán", "Morelos", "Nayarit", "Nuevo León", "Oaxaca", "Puebla", "Querétaro",
    "Quintana Roo", "San Luis Potosí", "Sinaloa", "Sonora", "Tabasco", "Tamaulipas", "Tlaxcala", "Veracruz",
    "Yucatán", "Zacatecas",
  ];
  // La clave no trae el siglo: si el año de dos dígitos aún no llega, es de 2000; si no, de 1900.
  const siglo = Number(aammdd.slice(0, 2)) <= new Date().getFullYear() % 100 ? 2000 : 1900;
  const nacimiento = fecha(aammdd, siglo);
  return nacimiento ? { fecha_nacimiento: nacimiento, sexo, entidad_nacimiento: inegi[indice - 1] } : null;
}

export type CodigoPostal = { codigo_postal: string; estado: string; municipio: string; asentamientos: string[] };
