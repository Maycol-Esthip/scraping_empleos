"""ETL sin conexión: HTML en caché -> salida/convocatorias.json y entidades.json.

Uso:  python procesar.py
"""
import json
from datetime import datetime

import config
import limpiar
from extraer import extraer_detalle, extraer_listado


def leer_listados():
    """Lee todos los listados y descarta las URL repetidas."""
    ofertas, repetidas = {}, 0
    for archivo in sorted(config.DIR_LISTADOS.glob("pag_*.html")):
        for oferta in extraer_listado(archivo.read_bytes()):
            if oferta["url"] in ofertas:
                repetidas += 1
            else:
                ofertas[oferta["url"]] = oferta
    return list(ofertas.values()), repetidas


def leer_detalle(url, indice):
    nombre = indice.get(url)
    if nombre and (config.DIR_DETALLES / nombre).exists():
        return extraer_detalle((config.DIR_DETALLES / nombre).read_bytes())
    return {}


def construir_documento(oferta, detalle, ahora):
    """Arma el documento final según el diccionario de datos."""
    titulo = limpiar.normalizar(oferta["titulo"])
    requisitos = limpiar.normalizar(oferta["requisitos"])
    descripcion = limpiar.anonimizar(
        limpiar.normalizar(detalle.get("descripcion")) or requisitos)
    texto_completo = f"{titulo} {requisitos} {descripcion}"
    publicada = limpiar.convertir_fecha(detalle.get("publicacion_texto"))
    limite = limpiar.convertir_fecha(oferta.get("fecha_texto"))

    documento = {
        "titulo": titulo,
        "url": oferta["url"],
        "area_profesional": limpiar.clasificar_area(titulo, requisitos),
        "ubicacion": limpiar.normalizar(oferta.get("ubicacion")),
        "departamento": limpiar.normalizar_departamento(oferta.get("ubicacion")),
        "modalidad": limpiar.normalizar_modalidad(oferta.get("contrato")),
        "forma_trabajo": limpiar.detectar_forma_trabajo(texto_completo),
        "vacantes": int(oferta.get("vacantes_texto") or 1),
        "fecha_texto": oferta.get("fecha_texto"),
        "fecha_publicacion": publicada.isoformat() if publicada else None,
        "fecha_limite": limite.isoformat() if limite else None,
        "descripcion": descripcion,
        "competencias": limpiar.detectar_competencias(texto_completo),
        "tiene_detalle": bool(detalle),
        "fecha_extraccion": ahora,
        "fuente": config.FUENTE,
    }

    # Los campos opcionales solo se agregan si existen.
    salario = limpiar.extraer_salario(
        oferta.get("sueldo_texto") or detalle.get("sueldo_texto"))
    if salario:
        documento["salario"] = salario

    nombre = limpiar.normalizar(oferta.get("entidad") or detalle.get("entidad"))
    entidad = None
    if nombre:
        documento["entidad_id"] = limpiar.crear_entidad_id(nombre)
        entidad = {"entidad_id": documento["entidad_id"], "nombre": nombre,
                   "fuente": config.FUENTE}
    return documento, entidad


def guardar(nombre, datos):
    (config.DIR_SALIDA / nombre).write_text(
        json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    ofertas, repetidas = leer_listados()
    if not ofertas:
        print("No hay ofertas. Ejecute primero: python descargar.py")
        return

    indice = {}
    if config.INDICE_DETALLES.exists():
        indice = json.loads(config.INDICE_DETALLES.read_text(encoding="utf-8"))

    ahora = datetime.now().isoformat(timespec="seconds")
    convocatorias, entidades = [], {}
    for oferta in ofertas:
        documento, entidad = construir_documento(
            oferta, leer_detalle(oferta["url"], indice), ahora)
        convocatorias.append(documento)
        if entidad:
            entidades[entidad["entidad_id"]] = entidad

    guardar("convocatorias.json", convocatorias)
    guardar("entidades.json", list(entidades.values()))

    total = len(convocatorias)
    print(f"Ofertas únicas: {total}  |  Repetidas descartadas: {repetidas}")
    print(f"Entidades: {len(entidades)}")
    for campo in ("entidad_id", "salario", "fecha_limite", "competencias", "tiene_detalle"):
        llenos = sum(1 for d in convocatorias if d.get(campo))
        print(f"  {campo:15s} {llenos:6d}  ({100 * llenos / total:.1f} %)")


if __name__ == "__main__":
    main()