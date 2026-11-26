import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
DB_APP_PATH = ROOT / "data" / "app.sqlite3"

class RepositorioConversaciones:
    def __init__(self, db_path: Path = DB_APP_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._inicializar()

    @contextmanager
    def _conexion(self):
        conexion = sqlite3.connect(self.db_path, timeout=10)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys = ON")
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
            conexion.execute("PRAGMA journal_mode = WAL")

            conexion.executescript("""
                CREATE TABLE IF NOT EXISTS conversaciones (
                    id TEXT PRIMARY KEY,
                    titulo TEXT NOT NULL DEFAULT 'Nueva conversación',
                    creada_en TEXT NOT NULL,
                    actualizada_en TEXT NOT NULL,
                    fuente_id TEXT,
                    nombre_fuente TEXT,
                    ruta_fuente TEXT
                );

                CREATE TABLE IF NOT EXISTS mensajes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversacion_id TEXT NOT NULL,
                    rol TEXT NOT NULL CHECK (rol IN ('user', 'assistant')),
                    contenido TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    creado_en TEXT NOT NULL,
                    FOREIGN KEY (conversacion_id)
                        REFERENCES conversaciones(id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_mensajes_conversacion
                ON mensajes(conversacion_id, id);
            """)

    def crear_conversacion(self, fuente_id: str | None = None, db_path: Path | None = None, nombre_fuente: str | None = None) -> str:
        identificador = str(uuid4())
        ahora = datetime.now(timezone.utc).isoformat()
        ruta = str(Path(db_path).resolve()) if db_path else None

        with self._conexion() as conexion:
            conexion.execute("""
                INSERT INTO conversaciones (
                    id, creada_en, actualizada_en,
                    fuente_id, nombre_fuente, ruta_fuente
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (identificador, ahora, ahora, fuente_id, nombre_fuente, ruta))

        return identificador

    def listar_conversaciones(self) -> list[dict]:
        with self._conexion() as conexion:
            filas = conexion.execute("""
                SELECT c.id, c.titulo, c.creada_en, c.actualizada_en,
                       c.fuente_id, c.nombre_fuente,
                       COUNT(m.id) AS cantidad_mensajes,
                       COALESCE(SUM(m.rol = 'user'), 0) AS cantidad_turnos
                FROM conversaciones c
                LEFT JOIN mensajes m ON c.id = m.conversacion_id
                GROUP BY c.id
                ORDER BY c.actualizada_en DESC
            """).fetchall()

        return [dict(fila) for fila in filas]

    def obtener_conversacion(self, conversacion_id: str) -> dict:
        with self._conexion() as conexion:
            conversacion = conexion.execute("""
                SELECT * FROM conversaciones WHERE id = ?
            """, (conversacion_id,)).fetchone()

            if conversacion is None:
                raise KeyError("Conversación no encontrada")

            mensajes = conexion.execute("""
                SELECT id, rol, contenido, metadata_json, creado_en
                FROM mensajes
                WHERE conversacion_id = ?
                ORDER BY id ASC
            """, (conversacion_id,)).fetchall()

        mensajes_json = [
            {
                "id": m["id"],
                "rol": m["rol"],
                "contenido": m["contenido"],
                "metadata": json.loads(m["metadata_json"]),
                "creado_en": m["creado_en"]
            }
            for m in mensajes
        ]

        historial = []

        for mensaje in mensajes_json:
            if mensaje["rol"] == "user":
                historial.append({
                    "usuario": mensaje["contenido"],
                    "asistente": ""
                })
            elif historial and not historial[-1]["asistente"]:
                historial[-1]["asistente"] = mensaje["contenido"]

        return {
            "id": conversacion["id"],
            "titulo": conversacion["titulo"],
            "creada_en": conversacion["creada_en"],
            "actualizada_en": conversacion["actualizada_en"],
            "fuente_id": conversacion["fuente_id"],
            "nombre_fuente": conversacion["nombre_fuente"],
            "db_path": Path(conversacion["ruta_fuente"]) if conversacion["ruta_fuente"] else None,
            "historial": historial,
            "mensajes": mensajes_json
        }


    def guardar_turno(self, conversacion_id: str, pregunta: str, respuesta: str, metadata: dict | None = None) -> dict:
        if not isinstance(pregunta, str) or not pregunta.strip():
            raise ValueError("La pregunta no puede estar vacía")

        if not isinstance(respuesta, str) or not respuesta.strip():
            raise ValueError("La respuesta no puede estar vacía")

        metadata_json = json.dumps(metadata or {}, ensure_ascii=False, allow_nan=False)
        ahora = datetime.now(timezone.utc).isoformat()
        with self._conexion() as conexion:
            conversacion = conexion.execute(
                "SELECT titulo FROM conversaciones WHERE id = ?",
                (conversacion_id,)
            ).fetchone()

            if conversacion is None:
                raise KeyError("Conversación no encontrada")

            usuario = conexion.execute("""
                INSERT INTO mensajes (
                    conversacion_id, rol, contenido, creado_en
                )
                VALUES (?, 'user', ?, ?)
            """, (conversacion_id, pregunta, ahora))

            asistente = conexion.execute("""
                INSERT INTO mensajes (
                    conversacion_id, rol, contenido, metadata_json, creado_en
                )
                VALUES (?, 'assistant', ?, ?, ?)
            """, (conversacion_id, respuesta, metadata_json, ahora))

            if conversacion["titulo"] == "Nueva conversación":
                titulo = pregunta.strip().replace("\n", " ")
                if len(titulo) > 60:
                    titulo = titulo[:57].rstrip() + "..."

                conexion.execute("""
                    UPDATE conversaciones SET titulo = ? WHERE id = ?
                """, (titulo, conversacion_id))

            conexion.execute("""
                UPDATE conversaciones SET actualizada_en = ? WHERE id = ?
            """, (ahora, conversacion_id))

            return {
                "mensaje_usuario_id": usuario.lastrowid,
                "mensaje_asistente_id": asistente.lastrowid
            }


    def guardar_mensaje(self, conversacion_id: str, rol: str, contenido: str, metadata: dict | None = None) -> int:
        if rol not in ("user", "assistant"):
            raise ValueError("El rol debe ser user o assistant")

        if not isinstance(contenido, str) or not contenido.strip():
            raise ValueError("El contenido del mensaje no puede estar vacío")

        metadata_json = json.dumps(
            metadata or {},
            ensure_ascii=False,
            allow_nan=False
        )
        ahora = datetime.now(timezone.utc).isoformat()

        with self._conexion() as conexion:
            conversacion = conexion.execute("""
                SELECT titulo FROM conversaciones WHERE id = ?
            """, (conversacion_id,)).fetchone()

            if conversacion is None:
                raise KeyError("Conversación no encontrada")

            cursor = conexion.execute("""
                INSERT INTO mensajes (
                    conversacion_id, rol, contenido, metadata_json, creado_en
                )
                VALUES (?, ?, ?, ?, ?)
            """, (conversacion_id, rol, contenido, metadata_json, ahora))

            if rol == "user" and conversacion["titulo"] == "Nueva conversación":
                titulo = contenido.strip().replace("\n", " ")
                if len(titulo) > 60:
                    titulo = titulo[:57].rstrip() + "..."

                conexion.execute("""
                    UPDATE conversaciones SET titulo = ? WHERE id = ?
                """, (titulo, conversacion_id))

            conexion.execute("""
                UPDATE conversaciones SET actualizada_en = ? WHERE id = ?
            """, (ahora, conversacion_id))

            return cursor.lastrowid

    def cambiar_fuente(self, conversacion_id: str, fuente_id: str | None, db_path: Path | None, nombre_fuente: str | None) -> None:
        ruta = str(Path(db_path).resolve()) if db_path else None

        with self._conexion() as conexion:
            cursor = conexion.execute("""
                UPDATE conversaciones
                SET fuente_id = ?, ruta_fuente = ?, nombre_fuente = ?,
                    actualizada_en = ?
                WHERE id = ?
            """, (
                fuente_id, ruta, nombre_fuente,
                datetime.now(timezone.utc).isoformat(),
                conversacion_id
            ))

            if cursor.rowcount == 0:
                raise KeyError("Conversación no encontrada")

    def limpiar_historial(self, conversacion_id: str) -> None:
        with self._conexion() as conexion:
            cursor = conexion.execute("""
                DELETE FROM mensajes WHERE conversacion_id = ?
            """, (conversacion_id,))

            existe = conexion.execute("""
                SELECT 1 FROM conversaciones WHERE id = ?
            """, (conversacion_id,)).fetchone()

            if existe is None:
                raise KeyError("Conversación no encontrada")

            conexion.execute("""
                UPDATE conversaciones
                SET titulo = 'Nueva conversación', actualizada_en = ?
                WHERE id = ?
            """, (datetime.now(timezone.utc).isoformat(), conversacion_id))

    def eliminar_conversacion(self, conversacion_id: str) -> bool:
        with self._conexion() as conexion:
            cursor = conexion.execute("""
                DELETE FROM conversaciones WHERE id = ?
            """, (conversacion_id,))

            return cursor.rowcount > 0