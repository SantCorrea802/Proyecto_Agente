import sqlite3
from pathlib import Path
from contextlib import closing

# Path de sqlite
DB_PATH = (Path(__file__).resolve().parent.parent / "data" / "Chinook.sqlite")

def verificar_base_datos() -> None:
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"No se encontró la base de datos: {DB_PATH}")

    # transforma a uri y solo lectura
    uri = f"{DB_PATH.as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as conn:
        conn.execute("PRAGMA query_only = ON") # Solo lectura doble seguridad

        print("Conexión exitosa")
        print(f"SQLite: {sqlite3.sqlite_version}")
        print(f"Base de datos: {DB_PATH}")
        integridad = conn.execute("PRAGMA integrity_check").fetchone()[0] # si retorna ok, está bien, si no, está dañada
        print(f"Integridad: {integridad}")

        if integridad != "ok":
            raise RuntimeError("Base de datos dañada") # dañada

        tablas = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

        print(f"\nTotal de tablas: {len(tablas)}")
        print("\n" + "=" * 50)
        print("TABLAS Y CANTIDAD DE REGISTROS")
        print("=" * 50)

        for (tabla,) in tablas:
            nombre_seguro = tabla.replace('"', '""')
            cantidad = conn.execute(f'SELECT COUNT(*) FROM "{nombre_seguro}"').fetchone()[0]
            print(f"{tabla:20} {cantidad:>8}")

        print("\n" + "=" * 50)
        print("ESQUEMA DE LA BASE DE DATOS")
        print("=" * 50)

        for (tabla,) in tablas:
            nombre_seguro = tabla.replace('"', '""')
            columnas = conn.execute(f'PRAGMA table_info("{nombre_seguro}")').fetchall()
            print(f"\n{tabla}")

            for columna in columnas:
                nombre = columna[1]
                tipo = columna[2]
                es_pk = columna[5]

                print(f"  {nombre:25} {tipo:15}\n{' PK' if es_pk else ''}")

        print("\n" + "=" * 50)
        print("TOP 5 PAÍSES POR INGRESOS")
        print("=" * 50)

        resultados = conn.execute("""
            SELECT
                BillingCountry,
                ROUND(SUM(Total), 2) AS Revenue
            FROM Invoice
            GROUP BY BillingCountry
            ORDER BY Revenue DESC
            LIMIT 5
        """).fetchall()

        for pais, ingresos in resultados:
            print(f"{pais:20} {ingresos:>10.2f}")

if __name__ == "__main__":
    verificar_base_datos()