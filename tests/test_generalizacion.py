import sqlite3
import pytest
from backend.herramientas import (listar_tablas, obtener_esquema, ejecutar_sql, calcular_estadisticas, generar_grafico)

@pytest.fixture
def bd_prueba(tmp_path):
    ruta = tmp_path / "prueba.sqlite"
    conn = sqlite3.connect(ruta)
    try:
        conn.execute("CREATE TABLE Mediciones (Id INTEGER PRIMARY KEY, Valor REAL)")
        conn.executemany("INSERT INTO Mediciones VALUES (?, ?)", [(1, 10), (2, 20), (3, 30)])
        conn.commit()
    finally:
        conn.close()
    return ruta

def test_esquema_generalizado(bd_prueba):
    assert listar_tablas(bd_prueba) == ["Mediciones"]
    assert "Mediciones" in obtener_esquema(bd_prueba)

def test_consulta_generalizada(bd_prueba):
    resultado = ejecutar_sql("SELECT SUM(Valor) FROM Mediciones", bd_prueba)
    assert resultado["filas"] == [[60.0]]

def test_estadisticas_generalizadas(bd_prueba):
    resultado = calcular_estadisticas("SELECT Valor FROM Mediciones", bd_prueba)
    assert resultado["media"] == 20
    assert resultado["cantidad"] == 3

def test_grafico_generalizado(bd_prueba):
    resultado = generar_grafico(
        "SELECT Id, Valor FROM Mediciones ORDER BY Id",
        "scatter", "Mediciones", bd_prueba
    )
    assert len(resultado["puntos"]) == 3
    assert resultado["puntos"][0] == {"x": 1, "y": 10}

def test_aislamiento_fuentes(bd_prueba):
    assert "Artist" in listar_tablas()
    assert "Artist" not in listar_tablas(bd_prueba)
    with pytest.raises(sqlite3.Error):
        ejecutar_sql("SELECT * FROM Artist", bd_prueba)

def test_seguridad_generalizada(bd_prueba):
    with pytest.raises(sqlite3.Error):
        ejecutar_sql("DELETE FROM Mediciones", bd_prueba)
    assert ejecutar_sql("SELECT COUNT(*) FROM Mediciones", bd_prueba)["filas"] == [[3]]