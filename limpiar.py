"""Transformación: limpieza, normalización, clasificación y anonimización."""
import re
import unicodedata
from datetime import datetime

DEPARTAMENTOS = [
    "Amazonas", "Áncash", "Apurímac", "Arequipa", "Ayacucho", "Cajamarca",
    "Callao", "Cusco", "Huancavelica", "Huánuco", "Ica", "Junín",
    "La Libertad", "Lambayeque", "Lima", "Loreto", "Madre de Dios",
    "Moquegua", "Pasco", "Piura", "Puno", "San Martín", "Tacna", "Tumbes",
    "Ucayali",
]

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12}

# Palabras clave (sin tildes y en minúsculas) de cada área profesional.
AREAS = {
    "Salud": ["medico", "medicina", "enfermer", "obstetr", "odontolog", "psicolog",
              "nutricion", "farmac", "laboratorio clinico", "tecnolog[oa] medic",
              "biolog", "salud"],
    "Ingeniería y Tecnología": ["ingenier[oa] de sistemas", "ingenieria de sistemas",
              "informatic", "computacion", "software", "base de datos",
              "ingenier[oa] civil", "ingenieria civil", "arquitect", "electronic",
              "telecomunicac", "ingenier[oa] ambiental", "mecanic", "soporte tecnico"],
    "Derecho": ["abogad", "derecho", "legal", "juridic", "judicial"],
    "Educación": ["docente", "profesor", "pedagog", "licenciad[oa] en educacion",
                  "carrera de educacion", "practica universitari"],
    "Administración y Contabilidad": ["administra", "contab", "contador", "econom",
              "tesorer", "presupuesto", "logistic", "abastecimiento",
              "recursos humanos", "secretari", "archiv"],
    "Comercial y Comunicaciones": ["comunicac", "periodis", "marketing", "comercial",
              "ventas", "negocios", "relaciones publicas"],
    "Operaciones y Servicios": ["chofer", "conductor", "limpieza", "vigilan",
              "seguridad", "trabajador de servicio", "operario", "cocin", "piloto"],
}

# Competencias: nombre -> expresión regular (sobre texto sin tildes).
COMPETENCIAS = {
    "Ofimática": r"ofimatica|excel|microsoft office",
    "Inglés": r"ingles",
    "Gestión pública": r"gestion publica",
    "Contrataciones del Estado": r"contrataciones (del estado|publicas)|\bosce\b|\boece\b|seace",
    "SIAF / SIGA": r"\bsiaf\b|\bsiga\b",
    "Bases de datos": r"base(s)? de datos|\bsql\b",
    "Programación": r"programacion (web|de software)|desarrollo de software|\bpython\b|\bjava\b",
    "Atención al usuario": r"atencion al (usuario|cliente|publico)",
    "Trabajo en equipo": r"trabajo en equipo",
    "Comunicación efectiva": r"comunicacion (efectiva|asertiva|oral)",
    "Redacción": r"redaccion",
    "Liderazgo": r"liderazgo",
    "Licencia de conducir": r"licencia de conducir",
    "Colegiatura": r"colegiatura|colegiad[oa]",
}


def normalizar(texto):
    """Quita espacios sobrantes."""
    return re.sub(r"\s+", " ", texto or "").strip()


def sin_tildes(texto):
    descompuesto = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn").lower()


def anonimizar(texto):
    """Elimina correos y teléfonos (Ley N.° 29733)."""
    texto = re.sub(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", "[CORREO]", texto or "")
    texto = re.sub(r"\[email\s*protected\]", "[CORREO]", texto)
    texto = re.sub(r"(?<![\d/-])(\+?51[\s-]?)?9\d{2}[\s-]?\d{3}[\s-]?\d{3}(?!\d)",
                   "[TELÉFONO]", texto)
    texto = re.sub(r"\(0\d{1,2}\)\s*\d{3}[\s-]?\d{3,4}", "[TELÉFONO]", texto)
    return texto


def extraer_salario(texto):
    """De 'S/. 3364' o 'S/ 1,300.00 y S/ 1,400.00' obtiene mínimo y máximo."""
    montos = []
    for cifra in re.findall(r"S/\.?\s*([\d,]+(?:\.\d{1,2})?)", texto or ""):
        valor = float(cifra.replace(",", ""))
        if valor > 0:
            montos.append(valor)
    if not montos:
        return None
    return {"minimo": min(montos), "maximo": max(montos), "moneda": "PEN"}


def normalizar_departamento(ubicacion):
    """'San Isidro, Lima' -> 'Lima'; 'CAJAMARCA' -> 'Cajamarca'."""
    texto = sin_tildes(ubicacion)
    hallados = []
    for nombre in DEPARTAMENTOS:
        coincidencia = re.search(rf"\b{sin_tildes(nombre)}\b", texto)
        if coincidencia:
            hallados.append((coincidencia.start(), nombre))
    return max(hallados)[1] if hallados else "No especificado"


def convertir_fecha(texto):
    """'18 dic 2026' -> datetime(2026, 12, 18)."""
    partes = re.match(r"(\d{1,2})\s+([a-z]{3})[a-z]*\.?\s+(\d{4})", sin_tildes(texto))
    if not partes or partes.group(2) not in MESES:
        return None
    try:
        return datetime(int(partes.group(3)), MESES[partes.group(2)], int(partes.group(1)))
    except ValueError:
        return None


def clasificar_area(titulo, requisitos):
    """Puntúa cada área; una coincidencia en el título vale el triple."""
    titulo, requisitos = sin_tildes(titulo), sin_tildes(requisitos)
    puntajes = {}
    for area, claves in AREAS.items():
        puntajes[area] = sum(
            3 * bool(re.search(rf"\b{c}", titulo)) + bool(re.search(rf"\b{c}", requisitos))
            for c in claves)
    mejor = max(puntajes, key=puntajes.get)
    return mejor if puntajes[mejor] > 0 else "Otros"


def detectar_competencias(texto):
    base = sin_tildes(texto)
    return [nombre for nombre, patron in COMPETENCIAS.items() if re.search(patron, base)]


def normalizar_modalidad(contrato):
    base = sin_tildes(contrato)
    for clave, nombre in (("cas", "CAS"), ("practica", "Prácticas"), ("728", "D.L. 728"),
                          ("276", "D.L. 276"), ("concurso", "Concurso público"),
                          ("servicio", "Servicios"), ("indeterminado", "Plazo indeterminado")):
        if re.search(rf"\b{clave}", base):
            return nombre
    return "No especificada"


def detectar_forma_trabajo(texto):
    base = sin_tildes(texto)
    if re.search(r"\bhibrid|modalidad mixta", base):
        return "Híbrido"
    if re.search(r"trabajo remoto|teletrabajo|modalidad remota", base):
        return "Remoto"
    return "No especificada"


def crear_entidad_id(nombre):
    """'UGEL HUÁNUCO' -> 'ugel-huanuco'."""
    return re.sub(r"[^a-z0-9]+", "-", sin_tildes(nombre)).strip("-")