"""Configuración general del proyecto."""
from pathlib import Path

# ---------- Rutas ----------
BASE = Path(__file__).resolve().parent
DIR_LISTADOS = BASE / "html" / "listados"
DIR_DETALLES = BASE / "html" / "detalles"
DIR_SALIDA = BASE / "salida"
DIR_EXPORTACION = BASE / "exportacion"
INDICE_DETALLES = DIR_DETALLES / "indice.json"   # relaciona URL -> archivo 

# ---------- Fuente ----------
URL_BASE = "https://www.convocatoriasdetrabajo.com"
FUENTE = "convocatoriasdetrabajo.com"

# El primer listado se guarda como pag_01.html, el segundo como pag_02.html, etc.
URLS_LISTADOS = [
    f"{URL_BASE}/vigentes.php",
    f"{URL_BASE}/convocatorias-cas-vigentes.php",
    f"{URL_BASE}/convocatorias-practicas-profesionales-preprofesionales-vigentes.php",
    f"{URL_BASE}/contrataciones-empleo-728-vigentes-estado-peruano.php",
    f"{URL_BASE}/contrataciones-regimen-276-empleos-estado.php",
]

# ---------- Descarga controlada ----------
USER_AGENT = (
    "ProyectoAcademicoUNS/1.0 (curso Base de Datos II; "
    "estudiante de Ingenieria de Sistemas)"
)
CABECERAS = {"User-Agent": USER_AGENT, "Accept-Language": "es-PE,es;q=0.9"}
PAUSA_MIN = 2.0        # segundos
PAUSA_MAX = 4.0
TIMEOUT = 30
REINTENTOS = 3
LIMITE_DETALLES = 200  # máximo de páginas de detalle a descargar

# ---------- MongoDB ----------
MONGO_URI = "mongodb://localhost:27017"
MONGO_BD = "mercado_laboral_pe"

for carpeta in (DIR_LISTADOS, DIR_DETALLES, DIR_SALIDA, DIR_EXPORTACION):
    carpeta.mkdir(parents=True, exist_ok=True)