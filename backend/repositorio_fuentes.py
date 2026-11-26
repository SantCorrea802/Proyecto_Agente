import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from backend.conversaciones import DB_APP_PATH

ROOT = Path(__file__).resolve().parent.parent
DIR_IMPORTADOS = ROOT / "data" / "importados"

class RepositorioFuentes:
    def __init__(self, db_path: Path = DB_APP_PATH, root: Path = ROOT):
        self.db_path = Path(db_path).resolve()
        self.root = Path(root).resolve()
        self.directorio_importados = (self.root / "data" / "importados").resolve()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._inicializar()

    @contextmanager
    def _conexion(self):
        conexion = sqlite3.connect(self.db_path, timeout=10)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA busy_timeout = 10000")

        try:
            yield conexion
            conexion.commit()
        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()

    def _inicializar(self):
        with self._conexion() as conexion:
            conexion.execute("""
                CREATE TABLE IF NOT EXISTS fuentes_datos (
                    id TEXT PRIMARY KEY,
                    nombre TEXT NOT NULL,
                    nombre_original TEXT NOT NULL,
                    ruta_relativa TEXT NOT NULL UNIQUE,
                    tipo TEXT NOT NULL CHECK (
                        tipo IN ('predeterminada', 'importada')
                    ),
                    creada_en TEXT NOT NULL
                )
            """)

    def _ruta_relativa(self, ruta: Path) -> str:
        ruta = Path(ruta).resolve()

        try:
            return ruta.relative_to(self.root).as_posix()
        except ValueError as error:
            raise ValueError("La fuente debe estar dentro del proyecto") from error

    def _resolver_ruta(self, ruta_relativa: str) -> Path:
        ruta = (self.root / ruta_relativa).resolve()

        try:
            ruta.relative_to(self.root)
        except ValueError as error:
            raise ValueError("La ruta de la fuente no es válida") from error

        return ruta

    def _serializar(self, fila: sqlite3.Row) -> dict:
        ruta = self._resolver_ruta(fila["ruta_relativa"])

        return {
            "id": fila["id"],
            "nombre": fila["nombre"],
            "nombre_original": fila["nombre_original"],
            "tipo": fila["tipo"],
            "creada_en": fila["creada_en"],
            "ruta": ruta,
            "disponible": ruta.is_file()
        }

    def registrar_predeterminada(self, identificador: str, nombre: str, ruta: Path) -> dict:
        if not identificador or not nombre.strip():
            raise ValueError("El identificador y nombre son obligatorios")

        ruta_relativa = self._ruta_relativa(ruta)
        ahora = datetime.now(timezone.utc).isoformat()

        with self._conexion() as conexion:
            conexion.execute("""
                INSERT INTO fuentes_datos (
                    id, nombre, nombre_original, ruta_relativa, tipo, creada_en
                )
                VALUES (?, ?, ?, ?, 'predeterminada', ?)
                ON CONFLICT(id) DO UPDATE SET
                    nombre = excluded.nombre,
                    nombre_original = excluded.nombre_original,
                    ruta_relativa = excluded.ruta_relativa,
                    tipo = 'predeterminada'
            """, (identificador, nombre, Path(ruta).name, ruta_relativa, ahora))

        return self.obtener_fuente(identificador)

    def registrar_importada(self, nombre_original: str, ruta: Path) -> dict:
        ruta = Path(ruta).resolve()

        try:
            ruta.relative_to(self.directorio_importados)
        except ValueError as error:
            raise ValueError("La fuente debe estar en data/importados") from error

        if not ruta.is_file():
            raise FileNotFoundError("No se encontró la base de datos importada")

        if ruta.suffix.lower() != ".sqlite":
            raise ValueError("La fuente importada debe ser SQLite")

        with ruta.open("rb") as archivo:
            if archivo.read(16) != b"SQLite format 3\x00":
                raise ValueError("El archivo no es una base de datos SQLite válida")

        nombre_original = str(nombre_original).replace("\\", "/").split("/")[-1].strip()

        if not nombre_original:
            nombre_original = "archivo_importado"

        identificador = uuid4().hex
        nombre = Path(nombre_original).stem or "Datos importados"
        ruta_relativa = self._ruta_relativa(ruta)
        ahora = datetime.now(timezone.utc).isoformat()

        with self._conexion() as conexion:
            conexion.execute("""
                INSERT INTO fuentes_datos (
                    id, nombre, nombre_original, ruta_relativa, tipo, creada_en
                )
                VALUES (?, ?, ?, ?, 'importada', ?)
            """, (identificador, nombre, nombre_original, ruta_relativa, ahora))

        return self.obtener_fuente(identificador)

    def obtener_fuente(self, identificador: str) -> dict | None:
        with self._conexion() as conexion:
            fila = conexion.execute("""
                SELECT * FROM fuentes_datos WHERE id = ?
            """, (identificador,)).fetchone()

        return self._serializar(fila) if fila else None

    def listar_fuentes(self) -> list[dict]:
        with self._conexion() as conexion:
            filas = conexion.execute("""
                SELECT * FROM fuentes_datos
                ORDER BY CASE tipo WHEN 'predeterminada' THEN 0 ELSE 1 END, nombre
            """).fetchall()

        return [self._serializar(fila) for fila in filas]

    def resolver_fuente(self, identificador: str | None) -> Path | None:
        if identificador is None:
            return None

        fuente = self.obtener_fuente(identificador)

        if fuente is None:
            raise KeyError("Fuente de datos no encontrada")

        if not fuente["disponible"]:
            raise FileNotFoundError("El archivo de datos no está disponible")

        return fuente["ruta"]

    def eliminar_importada(self, identificador: str) -> Path:
        with self._conexion() as conexion:
            conexion.execute("BEGIN IMMEDIATE")
            fila = conexion.execute("SELECT * FROM fuentes_datos WHERE id = ?", (identificador,)).fetchone()

            if fila is None:
                raise KeyError("Fuente de datos no encontrada")
            if fila["tipo"] != "importada":
                raise PermissionError("No se pueden eliminar fuentes predeterminadas")

            cantidad = conexion.execute(
                "SELECT COUNT(*) FROM conversaciones WHERE fuente_id = ?", (identificador,)
            ).fetchone()[0]

            if cantidad > 0:
                raise ValueError("La fuente está asociada a una o más conversaciones")

            ruta = self._resolver_ruta(fila["ruta_relativa"])

            if not ruta.is_relative_to(self.directorio_importados):
                raise PermissionError("Ruta de eliminación no autorizada")

            conexion.execute("DELETE FROM fuentes_datos WHERE id = ?", (identificador,))

        return ruta