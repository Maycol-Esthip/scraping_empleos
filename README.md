# Scraping de convocatorias de empleo (Perú)
 
Proyecto académico (curso Base de Datos II) que recolecta convocatorias de trabajo del Estado peruano desde [convocatoriasdetrabajo.com](https://www.convocatoriasdetrabajo.com), las limpia, las guarda en MongoDB y las muestra en un dashboard.
 
## Flujo
 
```
descargar.py → procesar.py → cargar_mongo.py → mongoexport → dashboard.py
 (HTML en      (JSON limpio)   (MongoDB)          (CSV)        (Streamlit)
  caché)
```
 
| Archivo | Qué hace |
|---|---|
| `config.py` | Rutas, URLs de los listados, pausas, límites y conexión a MongoDB. |
| `descargar.py` | Descarga 5 listados y hasta 200 páginas de detalle a `html/`. Respeta `robots.txt`, espera 2–4 s entre peticiones y no vuelve a pedir lo que ya está en caché. |
| `extraer.py` | Extrae los datos del HTML con BeautifulSoup. |
| `limpiar.py` | Normaliza texto, fechas y salarios; clasifica el área profesional, detecta competencias y modalidad; elimina correos y teléfonos (Ley N.° 29733). |
| `procesar.py` | ETL sin conexión: HTML en caché → `salida/convocatorias.json` y `salida/entidades.json`. |
| `cargar_mongo.py` | Carga idempotente a MongoDB (`url` y `entidad_id` únicos; se puede ejecutar varias veces sin duplicar). |
| `dashboard.py` | Dashboard con Streamlit + Plotly sobre los CSV de `exportacion/`. |
 
## Requisitos
 
- Python 3.13
- MongoDB corriendo en `localhost:27017`
 
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```
 
## Uso
 
```bash
python descargar.py       # 1. descarga a html/ (se puede interrumpir y reanudar)
python procesar.py        # 2. genera salida/*.json
python cargar_mongo.py    # 3. carga a MongoDB (base: mercado_laboral_pe)
streamlit run dashboard.py
```
 
El dashboard lee `exportacion/convocatorias.csv` y `exportacion/competencias.csv`, que se generan desde MongoDB con `mongoexport`. Si cambias los datos, vuelve a exportarlos y pulsa **Recargar datos** en la barra lateral.
 
## Datos actuales
 
- 711 convocatorias únicas y 100 entidades.
- Fuente: 5 listados (vigentes, CAS, prácticas, D.L. 728 y D.L. 276).
 
## Estructura
 
```
html/listados/    HTML de los listados
html/detalles/    HTML de cada oferta + indice.json (URL → archivo)
salida/           JSON limpio listo para MongoDB
exportacion/      CSV y JSON para el dashboard
```