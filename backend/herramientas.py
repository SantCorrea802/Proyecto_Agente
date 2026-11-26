from bisect import bisect_right
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager
import math
import statistics

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "Chinook.sqlite"
MAX_FILAS = 100
MAX_TIEMPO_SQL = 5.0
MAX_LONGITUD_SQL = 10_000
MAX_FILAS_ANALISIS = 10_000
MAX_PUNTOS_SCATTER = 1000
MAX_CLASES = 20


@contextmanager
def conectar_bd(db_path: Path = DB_PATH):
    """Abre una conexion de solo lectura a la base de datos"""

    db_path = Path(db_path).resolve()

    if not db_path.is_file():
        raise FileNotFoundError(f"No se encontro la base de datos: {db_path}")

    uri = f"{db_path.as_uri()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=2.0)

    try:
        conn.execute("PRAGMA query_only = ON")
        conn.execute("PRAGMA trusted_schema = OFF")
        yield conn
    finally:
        conn.close()

def listar_tablas(db_path: Path = DB_PATH) -> list[str]:
    """Devuelve los nombres de las tablas disponibles"""

    with conectar_bd(db_path) as conn:
        resultados = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT GLOB 'sqlite_*'
            ORDER BY name
        """).fetchall()

    return [fila[0] for fila in resultados]


def obtener_esquema(db_path: Path = DB_PATH) -> dict:
    """Devuelve las columnas y relaciones de las tablas."""

    esquema = {}
    with conectar_bd(db_path) as conn:
        for tabla in listar_tablas(db_path):
            nombre = tabla.replace('"', '""')
            columnas = conn.execute(f'PRAGMA table_info("{nombre}")').fetchall()

            relaciones = conn.execute(f'PRAGMA foreign_key_list("{nombre}")').fetchall()
            esquema[tabla] = {
                "columnas": [
                    {
                        "nombre": col[1],
                        "tipo": col[2],
                        "clave_primaria": bool(col[5]),
                        "no_nulo": bool(col[3])
                    }
                    for col in columnas
                ],
                "claves_foraneas": [
                    {
                        "columna": fk[3],
                        "tabla_referenciada": fk[2],
                        "columna_referenciada": fk[4]
                    }
                    for fk in relaciones
                ]
            }

    return esquema








## PERMISOS







FUNCIONES_PERMITIDAS = {
    "count", "sum", "avg", "min", "max",
    "round", "abs", "total",
    "lower", "upper", "length", "trim",
    "substr", "substring", "replace",
    "date", "datetime", "strftime",
    "julianday", "unixepoch",
    "coalesce", "ifnull", "nullif",
    "like", "glob", "instr",
    "typeof", "group_concat",
    "rank", "dense_rank", "row_number",
    "lag", "lead"
}


def autorizar_sql(
    accion,
    argumento1,
    argumento2,
    base_datos,
    origen
):
    """Autoriza únicamente operaciones SQL de lectura."""

    if accion in (
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_RECURSIVE
    ):
        return sqlite3.SQLITE_OK

    if accion == sqlite3.SQLITE_READ:

        if base_datos in ("main", None):
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    if accion == sqlite3.SQLITE_FUNCTION:

        nombre = (argumento2 or "").lower()

        if nombre in FUNCIONES_PERMITIDAS:
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    return sqlite3.SQLITE_DENY


def _ejecutar_sql(consulta: str, max_filas: int, db_path: Path = DB_PATH) -> dict:
    """Ejecuta una consulta SQL controlada sobre Chinook"""

    if not isinstance(consulta, str):
        raise TypeError("La consulta debe ser una cadena.")

    consulta = consulta.strip()

    if not consulta:
        raise ValueError("La consulta está vacía.")

    if len(consulta) > MAX_LONGITUD_SQL:
        raise ValueError("La consulta es demasiado larga.")

    with conectar_bd(db_path) as conn:
        conn.set_authorizer(autorizar_sql)
        conn.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
        inicio = time.monotonic()

        def controlar_tiempo():
            transcurrido = time.monotonic() - inicio
            return int(transcurrido > MAX_TIEMPO_SQL)

        conn.set_progress_handler(controlar_tiempo, 1000)
        cursor = conn.execute(consulta)
        if cursor.description is None:
            raise ValueError("La consulta no devuelve resultados")

        columnas = [columna[0] for columna in cursor.description]
        filas = cursor.fetchmany(max_filas + 1)
        truncado = len(filas) > max_filas
        filas = filas[:max_filas]
        duracion = time.monotonic() - inicio
        return {
            "columnas": columnas,
            "filas": [list(fila) for fila in filas],
            "cantidad_filas": len(filas),
            "truncado": truncado,
            "tiempo_ms": round(duracion * 1000, 3)
        }

def ejecutar_sql(consulta: str, db_path: Path = DB_PATH) -> dict:
    """Ejecuta una consulta SQL controlada"""
    return _ejecutar_sql(consulta, MAX_FILAS, db_path)

def es_numero(valor) -> bool:
    return (isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor))

def calcular_estadisticas(consulta: str, db_path: Path = DB_PATH) -> dict:
    """Calcula estadisticas descriptivas sobre una columna numerica"""

    resultado = _ejecutar_sql(consulta, MAX_FILAS_ANALISIS, db_path)

    if len(resultado["columnas"]) != 1:
        raise ValueError("La consulta debe devolver una sola columna")
    if resultado["truncado"]:
        raise ValueError("No se pueden calcular estadisticas sobre resultados truncados")

    datos = [fila[0] for fila in resultado["filas"]]
    valores = [valor for valor in datos if valor is not None]

    if not valores:
        raise ValueError("No hay valores para analizar")

    if not all(es_numero(valor) for valor in valores):
        raise ValueError("La columna contiene valores no numericos")

    minimo = min(valores)
    maximo = max(valores)

    return {
        "columna": resultado["columnas"][0],
        "cantidad": len(valores),
        "valores_nulos": len(datos) - len(valores),
        "suma": round(math.fsum(valores), 6),
        "media": round(statistics.mean(valores), 6),
        "mediana": round(statistics.median(valores), 6),
        "varianza": round(statistics.pvariance(valores), 6),
        "desviacion_estandar": round(statistics.pstdev(valores), 6),
        "minimo": minimo,
        "maximo": maximo,
        "rango": maximo - minimo
    }

def generar_grafico(consulta: str, tipo: str, titulo: str, db_path: Path = DB_PATH) -> dict:
    """Prepara los datos necesarios para generar un grafico"""

    tipos_permitidos = {
        "bar", "line", "pie", "scatter",
        "histogram", "confusion_matrix"
    }

    if tipo not in tipos_permitidos:
        raise ValueError("Tipo de grafico no permitido")

    if not titulo.strip() or len(titulo) > 150:
        raise ValueError("Titulo no valido")

    titulo = titulo.strip()

    if tipo == "scatter":
        return generar_scatter(consulta, titulo, db_path)

    if tipo == "histogram":
        return generar_histograma(consulta, titulo, db_path)

    if tipo == "confusion_matrix":
        return generar_matriz_confusion(consulta, titulo, db_path)

    resultado = ejecutar_sql(consulta, db_path)

    if len(resultado["columnas"]) != 2:
        raise ValueError("La consulta debe devolver dos columnas")

    if resultado["truncado"]:
        raise ValueError("Los datos del grafico estan incompletos")

    if not resultado["filas"]:
        raise ValueError("No hay datos para graficar")

    etiquetas, valores = [], []

    for etiqueta, valor in resultado["filas"]:
        if not isinstance(etiqueta, str) and not es_numero(etiqueta):
            raise ValueError("Etiqueta no valida")

        if not es_numero(valor):
            raise ValueError("Los valores del grafico deben ser numericos")

        etiquetas.append(str(etiqueta))
        valores.append(valor)

    if tipo == "pie" and (any(v < 0 for v in valores) or sum(valores) <= 0):
        raise ValueError("Valores no validos para un grafico circular")

    return {
        "tipo": tipo,
        "titulo": titulo,
        "eje_x": resultado["columnas"][0],
        "eje_y": resultado["columnas"][1],
        "etiquetas": etiquetas,
        "valores": valores
    }


def generar_scatter(consulta: str, titulo: str, db_path: Path = DB_PATH) -> dict:
    """Prepara los puntos de un grafico de dispersion"""

    resultado = _ejecutar_sql(consulta, MAX_PUNTOS_SCATTER, db_path)

    if len(resultado["columnas"]) != 2:
        raise ValueError("El scatter requiere dos columnas")

    if resultado["truncado"]:
        raise ValueError("Demasiados puntos para el scatter")

    if not resultado["filas"]:
        raise ValueError("No hay datos para graficar")

    puntos = []

    for x, y in resultado["filas"]:
        if not es_numero(x) or not es_numero(y):
            raise ValueError("Ambas columnas deben ser numericas")

        puntos.append({"x": x, "y": y})

    return {
        "tipo": "scatter",
        "titulo": titulo,
        "eje_x": resultado["columnas"][0],
        "eje_y": resultado["columnas"][1],
        "puntos": puntos
    }

def generar_histograma(consulta: str, titulo: str, db_path: Path = DB_PATH) -> dict:
    """Calcula los intervalos y frecuencias de un histograma"""

    resultado = _ejecutar_sql(consulta, MAX_FILAS_ANALISIS, db_path)

    if len(resultado["columnas"]) != 1:
        raise ValueError("El histograma requiere una columna")

    if resultado["truncado"]:
        raise ValueError("Los datos del histograma estan incompletos")

    valores = [fila[0] for fila in resultado["filas"] if fila[0] is not None]

    if not valores or not all(es_numero(v) for v in valores):
        raise ValueError("Se requieren valores numericos")

    minimo, maximo = min(valores), max(valores)

    if minimo == maximo:
        bordes = [minimo, maximo]
        frecuencias = [len(valores)]
    else:
        bins = min(30, math.ceil(math.sqrt(len(valores))))
        amplitud = (maximo - minimo) / bins

        bordes = [minimo + i * amplitud for i in range(bins)]
        bordes.append(maximo)

        if not all(math.isfinite(b) for b in bordes):
            raise ValueError("Rango numerico demasiado grande")

        if any(a >= b for a, b in zip(bordes, bordes[1:])):
            raise ValueError("No se pueden separar los intervalos")

        frecuencias = [0] * bins

        for valor in valores:
            indice = min(bisect_right(bordes, valor) - 1, bins - 1)
            frecuencias[indice] += 1

    return {
        "tipo": "histogram",
        "titulo": titulo,
        "eje_x": resultado["columnas"][0],
        "eje_y": "Frecuencia",
        "bordes": bordes,
        "frecuencias": frecuencias,
        "cantidad": len(valores),
        "valores_nulos": resultado["cantidad_filas"] - len(valores)
    }

def generar_matriz_confusion(consulta: str, titulo: str, db_path: Path = DB_PATH) -> dict:
    """Compara las etiquetas reales con las etiquetas predichas"""

    resultado = _ejecutar_sql(consulta, MAX_FILAS_ANALISIS, db_path)

    if len(resultado["columnas"]) != 2:
        raise ValueError("Se requieren las etiquetas reales y predichas")

    if resultado["truncado"]:
        raise ValueError("Los datos de la matriz estan incompletos")

    filas = resultado["filas"]

    if not filas:
        raise ValueError("No hay datos para construir la matriz")

    clases = [valor for fila in filas for valor in fila]

    if not (all(isinstance(v, str) for v in clases) or all(es_numero(v) for v in clases)):
        raise ValueError("Las etiquetas deben ser todas numericas o todas de texto")

    etiquetas = sorted(set(clases))

    if len(etiquetas) > MAX_CLASES:
        raise ValueError("Demasiadas clases para la matriz")

    indices = {etiqueta: i for i, etiqueta in enumerate(etiquetas)}
    matriz = [[0] * len(etiquetas) for _ in etiquetas]

    for real, prediccion in filas:
        matriz[indices[real]][indices[prediccion]] += 1

    return {
        "tipo": "confusion_matrix",
        "titulo": titulo,
        "eje_x": resultado["columnas"][1],
        "eje_y": resultado["columnas"][0],
        "etiquetas": etiquetas,
        "matriz": matriz,
        "cantidad": len(filas)
    }