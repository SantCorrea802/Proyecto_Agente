import logging
import csv
import sqlite3
from tempfile import TemporaryDirectory
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
from openpyxl.utils.exceptions import InvalidFileException
from fastapi.middleware.cors import CORSMiddleware
from backend.repositorio_fuentes import RepositorioFuentes
from backend.memoria import MAX_TURNOS
from backend import fuentes_datos as f
from contextlib import contextmanager
from threading import Lock, RLock
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from pydantic import BaseModel, Field
from backend.agente import ejecutar_agente, MAX_LONGITUD_PREGUNTA
from backend.conversaciones import RepositorioConversaciones
from backend.herramientas import ROOT, DB_PATH


logger = logging.getLogger(__name__)

app = FastAPI(title="Asistente inteligente de IA", description="Asistente general con herramientas autónomas de análisis de datos", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
                   allow_credentials=False, allow_methods=["GET", "POST", "PATCH", "DELETE"],
                   allow_headers=["Content-Type"])

repositorio = RepositorioConversaciones()
repositorio_fuentes = RepositorioFuentes(db_path=repositorio.db_path)

repositorio_fuentes.registrar_predeterminada("chinook", "Chinook", DB_PATH)
repositorio_fuentes.registrar_predeterminada("academico", "Academico", ROOT / "data" / "Academico.sqlite")

MAX_FUENTES_IMPORTADAS = 30
_lock_fuentes = RLock()

class SolicitudConversacion(BaseModel):
    fuente: str | None = None

class SolicitudCambioFuente(BaseModel):
    fuente: str | None = Field(...)

class SolicitudChat(BaseModel):
    pregunta: str = Field(min_length=1, max_length=MAX_LONGITUD_PREGUNTA)
    conversacion_id: str | None = None
    fuente: str | None = None

# Bloqueos independientes para evitar solicitudes simultáneas
# sobre el historial de una misma conversación.

_bloqueos = {}
_lock_bloqueos = RLock()

@contextmanager
def bloquear_conversacion(conversacion_id: str):
    with _lock_bloqueos:
        entrada = _bloqueos.get(conversacion_id)
        if entrada is None:
            entrada = {"lock": Lock(), "referencias": 0}
            _bloqueos[conversacion_id] = entrada

        entrada["referencias"] += 1

    try:
        with entrada["lock"]:
            yield
    finally:
        with _lock_bloqueos:
            entrada["referencias"] -= 1

            if entrada["referencias"] == 0:
                _bloqueos.pop(conversacion_id, None)

def resolver_fuente(fuente_id: str | None) -> dict | None:
    if fuente_id is None:
        return None

    fuente = repositorio_fuentes.obtener_fuente(fuente_id)

    if fuente is None:
        raise HTTPException(status_code=404, detail="Fuente de datos no encontrada")
    if not fuente["disponible"]:
        raise HTTPException(status_code=409, detail="El archivo de datos no está disponible")

    return fuente

def serializar_fuente(fuente: dict) -> dict:
    return {clave: valor for clave, valor in fuente.items() if clave != "ruta"}


def crear_conversacion_registrada(fuente_id: str | None) -> str:
    with _lock_fuentes:
        fuente = resolver_fuente(fuente_id)
        ruta = fuente["ruta"] if fuente else None
        nombre = fuente["nombre_original"] if fuente else None

        return repositorio.crear_conversacion(fuente_id, ruta, nombre)

def obtener_conversacion(conversacion_id: str) -> dict:
    try:
        return repositorio.obtener_conversacion(conversacion_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail="Conversación no encontrada") from error

def serializar_conversacion(datos: dict) -> dict:
    fuente_id = datos["fuente_id"]
    fuente = repositorio_fuentes.obtener_fuente(fuente_id) if fuente_id else None

    return {
        "id": datos["id"],
        "titulo": datos["titulo"],
        "creada_en": datos["creada_en"],
        "actualizada_en": datos["actualizada_en"],
        "fuente_id": fuente_id,
        "nombre_fuente": fuente["nombre_original"] if fuente else datos["nombre_fuente"],
        "fuente_disponible": fuente["disponible"] if fuente else (False if fuente_id else None),
        "mensajes": datos.get("mensajes", [])
    }


def construir_metadata(resultado: dict) -> dict:
    campos_accion = (
        "herramienta", "argumentos", "estado", "error", "tiempo_ms"
    )

    acciones = [
        {campo: accion[campo] for campo in campos_accion if campo in accion}
        for accion in resultado.get("acciones", [])
    ]

    return {
        "estado": resultado.get("estado"),
        "fuente": resultado.get("fuente"),
        "acciones": acciones,
        "tablas": resultado.get("tablas", []),
        "graficos": resultado.get("graficos", []),
        "cantidad_acciones": resultado.get("cantidad_acciones", 0),
        "tiempo_ms": resultado.get("tiempo_ms"),
        "modelo": resultado.get("modelo")
    }


@app.get("/api/salud")
def salud():
    return {"estado": "ok"}

@app.get("/api/fuentes")
def listar_fuentes():
    return [serializar_fuente(fuente) for fuente in repositorio_fuentes.listar_fuentes()]

@app.post("/api/conversaciones", status_code=201)
def crear_conversacion(solicitud: SolicitudConversacion):
    identificador = crear_conversacion_registrada(solicitud.fuente)
    return serializar_conversacion(repositorio.obtener_conversacion(identificador))

@app.get("/api/conversaciones")
def listar_conversaciones():
    return repositorio.listar_conversaciones()

@app.get("/api/conversaciones/{conversacion_id}")
def obtener_detalle_conversacion(conversacion_id: str):
    datos = obtener_conversacion(conversacion_id)
    return serializar_conversacion(datos)

@app.patch("/api/conversaciones/{conversacion_id}/fuente")
def actualizar_fuente(conversacion_id: str, solicitud: SolicitudCambioFuente):
    with bloquear_conversacion(conversacion_id):
        obtener_conversacion(conversacion_id)

        with _lock_fuentes:
            fuente = resolver_fuente(solicitud.fuente)
            ruta = fuente["ruta"] if fuente else None
            nombre = fuente["nombre_original"] if fuente else None
            repositorio.cambiar_fuente(conversacion_id, solicitud.fuente, ruta, nombre)

        datos = obtener_conversacion(conversacion_id)

    return serializar_conversacion(datos)

@app.delete("/api/conversaciones/{conversacion_id}")
def eliminar_conversacion(conversacion_id: str):
    with bloquear_conversacion(conversacion_id):
        eliminada = repositorio.eliminar_conversacion(conversacion_id)

    if not eliminada:
        raise HTTPException(status_code=404, detail="Conversación no encontrada")

    return {
        "eliminada": True,
        "conversacion_id": conversacion_id
    }


def historial_fuente(conversacion: dict, fuente: dict | None) -> list[dict]:
    mensajes = conversacion["mensajes"]
    fuente_id = fuente["id"] if fuente else None
    nombre_bd = fuente["ruta"].name if fuente else None
    historial = []

    for i in range(len(mensajes) - 1, 0, -2):
        usuario, asistente = mensajes[i - 1], mensajes[i]

        if usuario["rol"] != "user" or asistente["rol"] != "assistant":
            break

        metadata = asistente["metadata"]

        if "fuente_id" in metadata:
            coincide = metadata["fuente_id"] == fuente_id
        else:
            coincide = "fuente" in metadata and metadata["fuente"] == nombre_bd

        if not coincide:
            break

        historial.append({"usuario": usuario["contenido"], "asistente": asistente["contenido"]})

        if len(historial) == MAX_TURNOS:
            break

    return list(reversed(historial))

@app.post("/api/chat")
def chat(solicitud: SolicitudChat):
    pregunta = solicitud.pregunta.strip()

    if not pregunta:
        raise HTTPException(status_code=422, detail="La pregunta está vacía")

    nueva = solicitud.conversacion_id is None
    conversacion_id = crear_conversacion_registrada(solicitud.fuente) if nueva else solicitud.conversacion_id

    try:
        with bloquear_conversacion(conversacion_id):
            conversacion = obtener_conversacion(conversacion_id)

            with _lock_fuentes:
                fuente_id = conversacion["fuente_id"]

                if solicitud.fuente is not None and solicitud.fuente != fuente_id:
                    fuente = resolver_fuente(solicitud.fuente)
                    repositorio.cambiar_fuente(conversacion_id, fuente["id"], fuente["ruta"], fuente["nombre_original"])
                    conversacion = obtener_conversacion(conversacion_id)
                    fuente_id = conversacion["fuente_id"]

                fuente = repositorio_fuentes.obtener_fuente(fuente_id) if fuente_id else None

                if fuente_id is not None and (fuente is None or not fuente["disponible"]):
                    raise HTTPException(status_code=409, detail="La fuente asociada ya no está disponible")

            db_path = fuente["ruta"] if fuente else None
            historial = historial_fuente(conversacion, fuente)

            resultado = ejecutar_agente(pregunta, db_path=db_path, historial=historial)
            resultado["fuente"] = fuente["nombre_original"] if fuente else None
            persistido = False

            if resultado.get("estado") == "success":
                metadata = construir_metadata(resultado)
                metadata["fuente_id"] = fuente_id
                repositorio.guardar_turno(conversacion_id, pregunta, resultado["respuesta"], metadata)
                persistido = True

        return {"conversacion_id": conversacion_id, "persistido": persistido, **resultado}

    except HTTPException:
        raise
    except Exception as error:
        logger.exception("Error durante la ejecución del agente")

        if nueva:
            repositorio.eliminar_conversacion(conversacion_id)

        raise HTTPException(status_code=500, detail="Error durante la ejecución del agente") from error

@app.post("/api/archivos", status_code=201)
def subir_archivo(archivo: UploadFile = File(...), hoja: str | None = Form(None),
                  separador: str = Form(","), decimal: str = Form(".")):
    nombre = (archivo.filename or "").replace("\\", "/").split("/")[-1].strip()
    extension = Path(nombre).suffix.lower()

    if extension not in f.FORMATOS_PERMITIDOS:
        raise HTTPException(status_code=415, detail="Solo se admiten archivos CSV y XLSX")

    if archivo.size is not None and archivo.size > f.MAX_BYTES:
        raise HTTPException(status_code=413, detail="El archivo supera el tamaño permitido")

    with _lock_fuentes:
        fuentes = repositorio_fuentes.listar_fuentes()

        if sum(s["tipo"] == "importada" for s in fuentes) >= MAX_FUENTES_IMPORTADAS:
            raise HTTPException(status_code=409, detail="Se alcanzó el límite de fuentes importadas")

        with TemporaryDirectory() as directorio:
            temporal = Path(directorio) / f"archivo{extension}"
            cantidad = 0

            with temporal.open("wb") as destino:
                while bloque := archivo.file.read(1024 * 1024):
                    cantidad += len(bloque)

                    if cantidad > f.MAX_BYTES:
                        raise HTTPException(status_code=413, detail="El archivo supera el tamaño permitido")

                    destino.write(bloque)

            try:
                ruta = f.importar_archivo(temporal, hoja=hoja or None, separador=separador, decimal=decimal,
                                         directorio=repositorio_fuentes.directorio_importados)
            except (ValueError, csv.Error, BadZipFile, InvalidFileException, ParseError, KeyError, SyntaxError) as error:
                raise HTTPException(status_code=422, detail="El archivo o sus parámetros de importación no son válidos") from error
            except (OSError, sqlite3.Error) as error:
                logger.exception("Error durante la importación")
                raise HTTPException(status_code=500, detail="No fue posible importar el archivo") from error

            try:
                fuente = repositorio_fuentes.registrar_importada(nombre, ruta)
            except (ValueError, OSError, sqlite3.Error) as error:
                ruta.unlink(missing_ok=True)
                logger.exception("Error registrando la fuente")
                raise HTTPException(status_code=500, detail="No fue posible registrar la fuente") from error

    return serializar_fuente(fuente)

@app.get("/api/archivos/{fuente_id}")
def obtener_archivo(fuente_id: str):
    fuente = repositorio_fuentes.obtener_fuente(fuente_id)

    if fuente is None or fuente["tipo"] != "importada":
        raise HTTPException(status_code=404, detail="Archivo importado no encontrado")

    return serializar_fuente(fuente)

@app.delete("/api/archivos/{fuente_id}")
def eliminar_archivo(fuente_id: str):
    with _lock_fuentes:
        try:
            ruta = repositorio_fuentes.eliminar_importada(fuente_id)
        except KeyError as error:
            raise HTTPException(status_code=404, detail=str(error.args[0])) from error
        except PermissionError as error:
            raise HTTPException(status_code=403, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=409, detail=str(error)) from error

        try:
            ruta.unlink(missing_ok=True)
            archivo_eliminado = True
        except OSError:
            logger.exception("No se pudo eliminar el archivo físico")
            archivo_eliminado = False

    return {"eliminada": True, "archivo_eliminado": archivo_eliminado, "fuente_id": fuente_id}