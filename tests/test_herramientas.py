import sqlite3
import pytest
from backend.herramientas import (listar_tablas, obtener_esquema, ejecutar_sql, calcular_estadisticas, generar_grafico, MAX_FILAS)

def test_listar_tablas():
    tablas = listar_tablas()
    assert len(tablas) == 11
    assert "Artist" in tablas
    assert "Track" in tablas
    assert "Invoice" in tablas

def test_obtener_esquema():
    esquema = obtener_esquema()
    columnas = [col["nombre"] for col in esquema["Track"]["columnas"]]
    assert "TrackId" in columnas
    assert "AlbumId" in columnas
    assert "GenreId" in columnas
    assert any(fk["tabla_referenciada"] == "Album" for fk in esquema["Track"]["claves_foraneas"])

def test_consulta_simple():
    resultado = ejecutar_sql("SELECT COUNT(*) AS cantidad FROM Track")
    assert resultado["columnas"] == ["cantidad"]
    assert resultado["filas"] == [[3503]]

def test_consulta_join():
    resultado = ejecutar_sql("""
        SELECT Artist.Name, Album.Title
        FROM Artist
        JOIN Album
            ON Artist.ArtistId = Album.ArtistId
        LIMIT 5
    """)

    assert resultado["cantidad_filas"] == 5
    assert len(resultado["columnas"]) == 2

def test_consulta_agregacion():
    resultado = ejecutar_sql("""
        SELECT
            BillingCountry,
            ROUND(SUM(Total), 2) AS ingresos
        FROM Invoice
        GROUP BY BillingCountry
        ORDER BY ingresos DESC
        LIMIT 5
    """)
    assert resultado["cantidad_filas"] == 5
    assert resultado["filas"][0][0] == "USA"

def test_limite_filas():
    resultado = ejecutar_sql("SELECT * FROM Track")
    assert resultado["cantidad_filas"] == MAX_FILAS
    assert resultado["truncado"] is True

def test_consulta_vacia():
    with pytest.raises(ValueError):
        ejecutar_sql("")

def test_tabla_inexistente():
    with pytest.raises(sqlite3.Error):
        ejecutar_sql("SELECT * FROM TablaInexistente")

@pytest.mark.parametrize("consulta", ["DELETE FROM Track", "DROP TABLE Artist", "UPDATE Invoice SET Total = 0", "INSERT INTO Genre VALUES (999, 'Test')", "ATTACH DATABASE ':memory:' AS extra", "SELECT load_extension('test')"])
def test_operaciones_prohibidas(consulta):
    with pytest.raises(sqlite3.Error):
        ejecutar_sql(consulta)

def test_multiples_sentencias():
    with pytest.raises(sqlite3.Error):
        ejecutar_sql("SELECT 1; SELECT 2;")

def test_calcular_estadisticas():
    resultado = calcular_estadisticas("""
        SELECT 10 AS valor
        UNION ALL SELECT 20
        UNION ALL SELECT 30
        UNION ALL SELECT 40
        UNION ALL SELECT 50
    """)
    assert resultado["cantidad"] == 5
    assert resultado["media"] == 30
    assert resultado["mediana"] == 30
    assert resultado["suma"] == 150
    assert resultado["varianza"] == 200
    assert resultado["desviacion_estandar"] == pytest.approx(14.142136)
    assert resultado["minimo"] == 10
    assert resultado["maximo"] == 50
    assert resultado["rango"] == 40

def test_estadisticas_nulos():
    resultado = calcular_estadisticas("""
        SELECT 10 AS valor
        UNION ALL SELECT NULL
        UNION ALL SELECT 30
    """)

    assert resultado["cantidad"] == 2
    assert resultado["valores_nulos"] == 1
    assert resultado["media"] == 20

def test_estadisticas_texto():
    with pytest.raises(ValueError):
        calcular_estadisticas("SELECT Name FROM Genre")

def test_estadisticas_sin_datos():
    with pytest.raises(ValueError):
        calcular_estadisticas("SELECT Total FROM Invoice WHERE 1 = 0")

def test_estadisticas_varias_columnas():
    with pytest.raises(ValueError):
        calcular_estadisticas("SELECT InvoiceId, Total FROM Invoice LIMIT 5")

def test_estadisticas_truncadas():
    with pytest.raises(ValueError):
        calcular_estadisticas("SELECT a.Total FROM Invoice a CROSS JOIN Invoice b")

@pytest.mark.parametrize("tipo", ["bar", "line", "pie"])
def test_generar_grafico(tipo):
    resultado = generar_grafico(
        "SELECT 'A' AS categoria, 10 AS valor UNION ALL SELECT 'B', 20",
        tipo,
        "Grafico de prueba"
    )

    assert resultado["tipo"] == tipo
    assert resultado["etiquetas"] == ["A", "B"]
    assert resultado["valores"] == [10, 20]
    assert resultado["eje_x"] == "categoria"
    assert resultado["eje_y"] == "valor"

def test_grafico_tipo_invalido():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name, GenreId FROM Genre", "otro", "Prueba")

def test_grafico_columnas_invalidas():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name FROM Genre", "bar", "Prueba")

def test_grafico_valores_invalidos():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name, Name FROM Genre", "bar", "Prueba")

def test_grafico_circular_negativo():
    with pytest.raises(ValueError):
        generar_grafico("SELECT 'A', -10", "pie", "Prueba")

def test_grafico_sin_datos():
    with pytest.raises(ValueError):
        generar_grafico(
            "SELECT Name, GenreId FROM Genre WHERE 1 = 0",
            "bar",
            "Prueba"
        )

def test_grafico_truncado():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name, UnitPrice FROM Track", "bar", "Prueba")

## PRUEBAS SCATTER
def test_scatter():
    resultado = generar_grafico(
        "SELECT 10 AS x, 20 AS y UNION ALL SELECT 30, 40",
        "scatter", "Prueba"
    )

    assert resultado["tipo"] == "scatter"
    assert resultado["puntos"] == [{"x": 10, "y": 20}, {"x": 30, "y": 40}]
    assert resultado["eje_x"] == "x"
    assert resultado["eje_y"] == "y"

def test_scatter_texto():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name, GenreId FROM Genre", "scatter", "Prueba")

def test_scatter_facturas():
    resultado = generar_grafico(
        "SELECT InvoiceId, Total FROM Invoice",
        "scatter", "Facturas"
    )

    assert len(resultado["puntos"]) == 412

def test_scatter_truncado():
    with pytest.raises(ValueError):
        generar_grafico("SELECT TrackId, UnitPrice FROM Track", "scatter", "Prueba")

## pRUEBAS HISTOGRAMA

def test_histograma():
    resultado = generar_grafico(
        "SELECT 0 AS valor UNION ALL SELECT 1 UNION ALL SELECT 2 UNION ALL SELECT 3",
        "histogram", "Prueba"
    )

    assert resultado["tipo"] == "histogram"
    assert resultado["bordes"] == [0, 1.5, 3]
    assert resultado["frecuencias"] == [2, 2]
    assert resultado["cantidad"] == 4

def test_histograma_constante():
    resultado = generar_grafico(
        "SELECT 5 AS valor UNION ALL SELECT 5",
        "histogram", "Prueba"
    )

    assert resultado["frecuencias"] == [2]
    assert resultado["cantidad"] == 2

def test_histograma_facturas():
    resultado = generar_grafico(
        "SELECT Total FROM Invoice",
        "histogram", "Distribucion de facturas"
    )

    assert resultado["cantidad"] == 412
    assert sum(resultado["frecuencias"]) == 412
    assert len(resultado["bordes"]) == len(resultado["frecuencias"]) + 1

def test_histograma_texto():
    with pytest.raises(ValueError):
        generar_grafico("SELECT Name FROM Genre", "histogram", "Prueba")

## MATRIZ DE CONFUSION

def test_matriz_confusion():
    resultado = generar_grafico("""
        SELECT 'A' AS etiqueta_real, 'A' AS prediccion
        UNION ALL SELECT 'A', 'A'
        UNION ALL SELECT 'A', 'B'
        UNION ALL SELECT 'B', 'A'
        UNION ALL SELECT 'B', 'B'
        UNION ALL SELECT 'C', 'C'
    """, "confusion_matrix", "Prueba")
    assert resultado["etiquetas"] == ["A", "B", "C"]
    assert resultado["matriz"] == [[2, 1, 0], [1, 1, 0], [0, 0, 1]]
    assert resultado["cantidad"] == 6

def test_matriz_confusion_numerica():
    resultado = generar_grafico(
        "SELECT 0 AS etiqueta_real, 1 AS prediccion UNION ALL SELECT 1, 1",
        "confusion_matrix", "Prueba"
    )
    assert resultado["etiquetas"] == [0, 1]
    assert resultado["matriz"] == [[0, 1], [0, 1]]

def test_matriz_confusion_nulos():
    with pytest.raises(ValueError):
        generar_grafico("SELECT NULL, 'A'", "confusion_matrix", "Prueba")



# OTRAS PRUEBAS
def test_estadisticas_facturas():
    resultado = calcular_estadisticas("SELECT Total FROM Invoice")
    assert resultado["cantidad"] == 412
    assert resultado["media"] > 0
    assert resultado["varianza"] >= 0