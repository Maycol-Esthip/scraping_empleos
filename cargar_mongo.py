"""Carga idempotente de los JSON a MongoDB.

Uso:  python cargar_mongo.py
"""
import json
from datetime import datetime

from pymongo import MongoClient, UpdateOne
from pymongo.errors import BulkWriteError, ServerSelectionTimeoutError

import config


def leer(nombre):
    return json.loads((config.DIR_SALIDA / nombre).read_text(encoding="utf-8"))


def convertir_fechas(documento):
    """Las fechas en texto ISO pasan a datetime para guardarse como Date (BSON)."""
    for campo in ("fecha_publicacion", "fecha_limite", "fecha_extraccion"):
        if documento.get(campo):
            documento[campo] = datetime.fromisoformat(documento[campo])
    return documento


def cargar_entidades(bd, entidades):
    """upsert=True: actualiza la entidad si existe y la crea si no existe."""
    if not entidades:
        return
    operaciones = [
        UpdateOne({"entidad_id": e["entidad_id"]}, {"$set": e}, upsert=True)
        for e in entidades
    ]
    resultado = bd.entidades.bulk_write(operaciones, ordered=False)
    print(f"Entidades nuevas: {resultado.upserted_count} | "
          f"ya existentes: {resultado.matched_count}")


def cargar_convocatorias(bd, convocatorias):
    """ordered=False: un duplicado no detiene la inserción del resto."""
    if not convocatorias:
        return
    try:
        resultado = bd.convocatorias.insert_many(convocatorias, ordered=False)
        print(f"Convocatorias insertadas: {len(resultado.inserted_ids)} | duplicadas: 0")
    except BulkWriteError as error:
        errores = error.details["writeErrors"]
        if any(e["code"] != 11000 for e in errores):
            raise   # un error distinto a clave duplicada sí se debe revisar
        print(f"Convocatorias insertadas: {error.details['nInserted']} | "
              f"duplicadas (código 11000): {len(errores)}")


def main():
    cliente = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=5000)
    try:
        cliente.admin.command("ping")
    except ServerSelectionTimeoutError:
        print("No hay conexión con MongoDB. Verifique el servicio en el puerto 27017.")
        return

    bd = cliente[config.MONGO_BD]
    bd.convocatorias.create_index("url", unique=True, name="ux_url")
    bd.entidades.create_index("entidad_id", unique=True, name="ux_entidad")

    cargar_entidades(bd, leer("entidades.json"))
    cargar_convocatorias(bd, [convertir_fechas(d) for d in leer("convocatorias.json")])

    print(f"Total en la base: {bd.convocatorias.count_documents({})} convocatorias, "
          f"{bd.entidades.count_documents({})} entidades")
    cliente.close()


if __name__ == "__main__":
    main()