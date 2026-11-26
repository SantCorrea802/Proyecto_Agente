import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "Academico.sqlite"
conn = sqlite3.connect(DB_PATH)
try:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS Calificaciones (
            Id INTEGER PRIMARY KEY,
            Estudiante TEXT NOT NULL,
            Asignatura TEXT NOT NULL,
            Nota REAL NOT NULL CHECK (Nota BETWEEN 0 AND 5)
        )
    """)

    datos = [
        (1, "Estudiante A", "Matematicas", 4.5),
        (2, "Estudiante B", "Matematicas", 3.8),
        (3, "Estudiante C", "Matematicas", 4.9),
        (4, "Estudiante A", "Programacion", 4.8),
        (5, "Estudiante B", "Programacion", 4.2),
        (6, "Estudiante C", "Programacion", 3.9),
        (7, "Estudiante A", "Fisica", 3.7),
        (8, "Estudiante B", "Fisica", 4.1),
        (9, "Estudiante C", "Fisica", 4.6)
    ]

    conn.executemany("INSERT OR IGNORE INTO Calificaciones VALUES (?, ?, ?, ?)", datos)
    conn.commit()

    print(f"Base de datos creada: {DB_PATH}")
finally:
    conn.close()