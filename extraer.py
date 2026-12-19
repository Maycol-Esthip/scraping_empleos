"""Extracción: convierte el HTML guardado en diccionarios de texto sin limpiar."""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup, NavigableString

import config

# El título de cada oferta es un enlace dentro de un encabezado h2 (respaldo: h3).
SELECTOR_TITULO = "h2 a[href*='oportunidad-laboral-']"
SELECTOR_RESPALDO = "h3 a[href*='oportunidad-laboral-']"


def texto_del_bloque(encabezado):
    """Une los textos que van desde un encabezado hasta el siguiente h2."""
    partes = []
    for nodo in encabezado.next_elements:
        if getattr(nodo, "name", None) == "h2":
            break
        if type(nodo) is NavigableString and nodo.strip():
            partes.append(nodo.strip())
    return " ".join(partes)


def buscar(patron, texto):
    """Devuelve el primer grupo de la expresión regular, o None."""
    hallado = re.search(patron, texto, re.IGNORECASE | re.DOTALL)
    return hallado.group(1).strip() if hallado else None


def extraer_listado(html):
    """Devuelve una lista con los datos de cada oferta de un listado."""
    soup = BeautifulSoup(html, "lxml")
    enlaces = soup.select(SELECTOR_TITULO) or soup.select(SELECTOR_RESPALDO)
    ofertas = []

    for enlace in enlaces:
        encabezado = enlace.find_parent(["h2", "h3"])
        titulo = enlace.get_text(" ", strip=True)
        bloque = texto_del_bloque(encabezado)

        # El nombre de la entidad aparece en el h3 anterior al título.
        h3 = enlace.find_previous("h3")
        entidad = h3.get_text(" ", strip=True) if h3 else None

        # Los requisitos están entre el título y "Vigente hasta".
        requisitos = bloque.split("Vigente hasta")[0]
        requisitos = requisitos.replace(titulo, "", 1).strip()

        # Las etiquetas se buscan después de "Vigente hasta" para no confundirlas
        # con palabras que aparezcan dentro de los requisitos.
        datos = bloque[max(bloque.find("Vigente hasta"), 0):]

        ofertas.append({
            "titulo": titulo,
            "url": urljoin(config.URL_BASE, enlace.get("href")),
            "entidad": entidad,
            "requisitos": requisitos,
            "fecha_texto": buscar(r"Vigente hasta\s*:?\s*(\d{1,2}\s+\w+\.?\s+\d{4})", datos),
            "sueldo_texto": buscar(r"Sueldo\s*:?\s*(.*?)\s*(?:Departamento|Vacantes|Contrato)", datos),
            "ubicacion": buscar(r"Departamento\s*:?\s*(.*?)\s*(?:Vacantes|Contrato)", datos),
            "vacantes_texto": buscar(r"Vacantes\s*:?\s*(\d+)", datos),
            "contrato": buscar(r"Contrato\s*:?\s*(.*?)\s*(?:Más información|PUBLICIDAD|Finaliza|$)", datos),
        })
    return ofertas


def extraer_detalle(html):
    """Extrae la descripción y los datos de respaldo de la página de detalle."""
    soup = BeautifulSoup(html, "lxml")
    for etiqueta in soup(["script", "style", "noscript"]):
        etiqueta.decompose()
    texto = soup.get_text("\n", strip=True)

    # Respaldo de la entidad: <title> con la forma "ENTIDAD > Convocatoria ..."
    titulo_pagina = soup.title.get_text(strip=True) if soup.title else ""
    entidad = titulo_pagina.split(">")[0].strip() if ">" in titulo_pagina else None

    descripcion = buscar(r"Requisitos para el puesto\s*(.*?)\s*(?:¿Cómo postular\?|Descarga aquí)", texto)

    return {
        "descripcion": descripcion,
        "entidad": entidad,
        "sueldo_texto": buscar(r"(S/\.?\s*[\d.,]+)\s*\n\s*Remuneración", texto),
        # Solo algunas páginas publican esta fecha.
        "publicacion_texto": buscar(r"Fecha de publicación\s*(\d{1,2}\s+\w+\.?\s+\d{4})", texto),
    }