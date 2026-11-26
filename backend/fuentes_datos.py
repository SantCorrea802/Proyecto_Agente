from zipfile import ZipFile
import csv
import sqlite3
import pandas as pd
from pathlib import Path
from uuid import uuid4
from contextlib import closing

ROOT = Path(__file__).resolve().parent.parent
DIR_IMPORTADOS = ROOT / "data" / "importados"
MAX_BYTES = 10 * 1024 * 1024
MAX_FILAS = 10_000
MAX_COLUMNAS = 100
FORMATOS_PERMITIDOS = {".csv", ".xlsx"}
MAX_BYTES_DESCOMPRIMIDOS = 100 * 1024 * 1024
MAX_ELEMENTOS_EXCEL = 1000

def validar_archivo(ruta: Path) -> Path:
    ruta = Path(ruta).resolve()
    if not ruta.is_file():
        raise FileNotFoundError("No se encontro el archivo")
    if ruta.suffix.lower() not in FORMATOS_PERMITIDOS:
        raise ValueError("Formato de archivo no soportado")
    if ruta.stat().st_size == 0:
        raise ValueError("El archivo esta vacio")
    if ruta.stat().st_size > MAX_BYTES:
        raise ValueError("El archivo supera el tamaño permitido")

    return ruta

def leer_csv(ruta: Path, separador: str = ",", decimal: str = ".") -> pd.DataFrame:
    if separador not in {",", ";", "\t"}:
        raise ValueError("Separador no soportado")
    if decimal not in {".", ","}:
        raise ValueError("Separador decimal no soportado")

    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        lector = csv.reader(archivo, delimiter=separador, strict=True)
        encabezados = next(lector, [])

        nombres = [nombre.strip().casefold() for nombre in encabezados]

        if any(not nombre or "\x00" in nombre for nombre in nombres):
            raise ValueError("Existen nombres de columnas no válidos")
        if len(set(nombres)) != len(nombres):
            raise ValueError("Existen nombres de columnas duplicados")

        if not encabezados or len(encabezados) > MAX_COLUMNAS:
            raise ValueError("Cantidad de columnas no valida")
        cantidad = 0

        for fila in lector:
            if not fila:
                continue

            if len(fila) != len(encabezados):
                raise ValueError("El CSV contiene filas con diferente cantidad de columnas")
            cantidad += 1

            if cantidad > MAX_FILAS:
                raise ValueError("El archivo supera el limite de filas")

    return pd.read_csv(ruta, sep=separador, decimal=decimal, encoding="utf-8-sig", nrows=MAX_FILAS + 1, keep_default_na=False, na_values=[""], compression=None)

def leer_excel(ruta: Path, hoja: str | None = None) -> pd.DataFrame:
    with ZipFile(ruta) as archivo:
        elementos = archivo.infolist()

        if len(elementos) > MAX_ELEMENTOS_EXCEL:
            raise ValueError("El archivo Excel contiene demasiados elementos")
        if sum(e.file_size for e in elementos) > MAX_BYTES_DESCOMPRIMIDOS:
            raise ValueError("El tamaño descomprimido del Excel supera el límite permitido")

    with pd.ExcelFile(ruta, engine="openpyxl") as libro:
        if not libro.sheet_names:
            raise ValueError("El archivo no contiene hojas")
        if hoja is not None and hoja not in libro.sheet_names:
            raise ValueError(f"La hoja no existe. Disponibles: {libro.sheet_names}")

        return pd.read_excel(libro, sheet_name=hoja if hoja is not None else 0,
                             nrows=MAX_FILAS + 1, keep_default_na=False, na_values=[""])

def validar_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ValueError("El archivo no contiene datos")
    if len(df) > MAX_FILAS:
        raise ValueError("El archivo supera el limite de filas")
    if len(df.columns) > MAX_COLUMNAS:
        raise ValueError("El archivo supera el limite de columnas")

    columnas = [str(columna).strip() for columna in df.columns]
    if any(not columna or "\x00" in columna for columna in columnas):
        raise ValueError("Nombre de columna no valido")

    if len({columna.casefold() for columna in columnas}) != len(columnas):
        raise ValueError("Existen nombres de columnas duplicados")

    df.columns = columnas
    return df


def importar_archivo( ruta: Path, hoja: str | None = None, separador: str = ",",decimal: str = ".", directorio: Path = DIR_IMPORTADOS) -> Path:
    ruta = validar_archivo(ruta)
    if ruta.suffix.lower() == ".csv":
        if hoja is not None:
            raise ValueError("Los archivos CSV no contienen hojas")
        df = leer_csv(ruta, separador, decimal)
    else:
        df = leer_excel(ruta, hoja)
    df = validar_dataframe(df)

    directorio = Path(directorio)
    directorio.mkdir(parents=True, exist_ok=True)
    destino = directorio / f"{uuid4().hex}.sqlite"

    try:
        with closing(sqlite3.connect(destino)) as conn:
            df.to_sql("Datos", conn, if_exists="fail", index=False)
    except Exception:
        destino.unlink(missing_ok=True)
        raise

    return destino