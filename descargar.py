"""Fase 1 y 2 de la recolección: descarga listados y detalles a una caché local.

Uso:  python descargar.py
Si un archivo ya existe no se vuelve a pedir al servidor (reanudación).
"""
import json
import random
import sys
import time
from urllib.robotparser import RobotFileParser

import requests

import config
from extraer import extraer_listado


def pausar():
    """Espera un tiempo aleatorio para no saturar el servidor."""
    time.sleep(random.uniform(config.PAUSA_MIN, config.PAUSA_MAX))


def cargar_robots(sesion):
    """Lee robots.txt (RFC 9309) y devuelve el analizador de reglas."""
    robots = RobotFileParser()
    respuesta = sesion.get(f"{config.URL_BASE}/robots.txt", timeout=config.TIMEOUT)
    if respuesta.status_code == 200:
        robots.parse(respuesta.text.splitlines())
    elif 400 <= respuesta.status_code < 500 and respuesta.status_code != 403:
        robots.parse([])   # no existe robots.txt: no hay restricciones declaradas
    else:
        sys.exit(f"No se pudo leer robots.txt (HTTP {respuesta.status_code}). "
                 "Se detiene la descarga.")
    return robots


def descargar(sesion, robots, url, destino):
    """Descarga una URL y la guarda en 'destino'. Devuelve True si queda en caché."""
    if destino.exists() and destino.stat().st_size > 0:
        print(f"  [caché] {destino.name}")
        return True
    if not robots.can_fetch(config.USER_AGENT, url):
        print(f"  [robots.txt no permite] {url}")
        return False

    for intento in range(1, config.REINTENTOS + 1):
        try:
            respuesta = sesion.get(url, timeout=config.TIMEOUT)
        except requests.RequestException as error:
            print(f"  [error de red, intento {intento}] {error}")
            time.sleep(5 * intento)
            continue

        codigo = respuesta.status_code
        if codigo == 200:
            # Se escribe en un temporal para no dejar archivos a medias.
            temporal = destino.with_suffix(".tmp")
            temporal.write_bytes(respuesta.content)
            temporal.replace(destino)
            print(f"  [200] {destino.name}")
            pausar()
            return True
        if codigo == 403:
            sys.exit("HTTP 403: el servidor rechaza las peticiones. Se detiene.")
        if codigo == 404:
            print(f"  [404] no existe: {url}")
            pausar()
            return False
        if codigo == 429 or codigo >= 500:
            espera = respuesta.headers.get("Retry-After", "")
            segundos = int(espera) if espera.isdigit() else 15 * intento
            print(f"  [{codigo}] se reintenta en {segundos} s")
            time.sleep(segundos)
            continue

        print(f"  [{codigo}] respuesta no esperada: {url}")
        return False
    return False


def elegir_muestra(urls, limite):
    """Toma URLs repartidas en todo el listado y no solo las primeras."""
    if len(urls) <= limite:
        return urls
    paso = len(urls) / limite
    return [urls[int(i * paso)] for i in range(limite)]


def leer_indice():
    if config.INDICE_DETALLES.exists():
        return json.loads(config.INDICE_DETALLES.read_text(encoding="utf-8"))
    return {}


def guardar_indice(indice):
    config.INDICE_DETALLES.write_text(
        json.dumps(indice, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    sesion = requests.Session()
    sesion.headers.update(config.CABECERAS)
    robots = cargar_robots(sesion)

    print("Fase 1: listados")
    urls_ofertas = []
    for numero, url in enumerate(config.URLS_LISTADOS, start=1):
        archivo = config.DIR_LISTADOS / f"pag_{numero:02d}.html"
        if descargar(sesion, robots, url, archivo):
            ofertas = extraer_listado(archivo.read_bytes())
            print(f"      {len(ofertas)} ofertas detectadas")
            urls_ofertas += [o["url"] for o in ofertas]

    urls_ofertas = list(dict.fromkeys(urls_ofertas))  # sin repetidas, mismo orden
    if not urls_ofertas:
        sys.exit("No se detectaron ofertas. Revise los selectores en extraer.py.")

    print(f"Fase 2: detalles ({len(urls_ofertas)} ofertas únicas)")
    indice = leer_indice()
    for url in elegir_muestra(urls_ofertas, config.LIMITE_DETALLES):
        # Una URL conserva siempre el mismo archivo entre ejecuciones.
        nombre = indice.get(url) or f"oferta_{len(indice) + 1:03d}.html"
        if descargar(sesion, robots, url, config.DIR_DETALLES / nombre):
            indice[url] = nombre
            guardar_indice(indice)

    print(f"Terminado. Detalles en caché: {len(indice)}")


if __name__ == "__main__":
    main()