import pytest
import pandas as pd
from backend import fuentes_datos as f
from backend.herramientas import ejecutar_sql, listar_tablas, generar_grafico

@pytest.fixture
def archivo_csv(tmp_path):
    ruta = tmp_path / "ventas.csv"
    ruta.write_text("Producto,Cantidad\nMouse,10\nTeclado,20\n", encoding="utf-8")
    return ruta

@pytest.fixture
def archivo_excel(tmp_path):
    ruta = tmp_path / "ventas.xlsx"

    with pd.ExcelWriter(ruta, engine="openpyxl") as escritor:
        pd.DataFrame({"Valor": [10, 20, 30]}).to_excel(escritor, sheet_name="Ventas", index=False)
        pd.DataFrame({"Cantidad": [5, 15]}).to_excel(escritor, sheet_name="Inventario", index=False)

    return ruta

def test_importar_csv(archivo_csv, tmp_path):
    ruta = f.importar_archivo(archivo_csv, directorio=tmp_path)
    assert ruta.is_file()
    assert listar_tablas(ruta) == ["Datos"]
    assert ejecutar_sql("SELECT SUM(Cantidad) FROM Datos", ruta)["filas"] == [[30]]

def test_importar_excel(archivo_excel, tmp_path):
    ruta = f.importar_archivo(archivo_excel, directorio=tmp_path)
    assert ejecutar_sql("SELECT SUM(Valor) FROM Datos", ruta)["filas"] == [[60]]

def test_seleccionar_hoja(archivo_excel, tmp_path):
    ruta = f.importar_archivo(archivo_excel, hoja="Inventario", directorio=tmp_path)
    assert ejecutar_sql("SELECT SUM(Cantidad) FROM Datos", ruta)["filas"] == [[20]]

def test_hoja_inexistente(archivo_excel, tmp_path):
    with pytest.raises(ValueError):
        f.importar_archivo(archivo_excel, hoja="NoExiste", directorio=tmp_path)

def test_formato_no_permitido(tmp_path):
    ruta = tmp_path / "archivo.txt"
    ruta.write_text("Prueba", encoding="utf-8")
    with pytest.raises(ValueError):
        f.importar_archivo(ruta, directorio=tmp_path)

def test_archivo_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        f.importar_archivo(tmp_path / "no_existe.csv", directorio=tmp_path)

def test_archivo_sin_datos(tmp_path):
    ruta = tmp_path / "vacio.csv"
    ruta.write_text("Producto,Cantidad\n", encoding="utf-8")
    with pytest.raises(ValueError):
        f.importar_archivo(ruta, directorio=tmp_path)

def test_csv_mal_formado(tmp_path):
    ruta = tmp_path / "incorrecto.csv"
    ruta.write_text("Producto,Cantidad\nMouse,10,20\n", encoding="utf-8")
    with pytest.raises(ValueError):
        f.importar_archivo(ruta, directorio=tmp_path)

def test_limite_filas(archivo_csv, tmp_path, monkeypatch):
    monkeypatch.setattr(f, "MAX_FILAS", 1)
    with pytest.raises(ValueError):
        f.importar_archivo(archivo_csv, directorio=tmp_path)

def test_importaciones_independientes(archivo_csv, tmp_path):
    primera = f.importar_archivo(archivo_csv, directorio=tmp_path)
    segunda = f.importar_archivo(archivo_csv, directorio=tmp_path)
    assert primera != segunda
    assert primera.is_file() and segunda.is_file()

def test_grafico_csv(archivo_csv, tmp_path):
    ruta = f.importar_archivo(archivo_csv, directorio=tmp_path)
    resultado = generar_grafico(
        "SELECT Producto, Cantidad FROM Datos",
        "bar", "Ventas", ruta
    )
    assert resultado["etiquetas"] == ["Mouse", "Teclado"]
    assert resultado["valores"] == [10, 20]

def test_separadores_csv(tmp_path):
    ruta = tmp_path / "ventas.csv"
    ruta.write_text("Producto;Precio\nMouse;10,5\nTeclado;20,5\n", encoding="utf-8")

    bd = f.importar_archivo(ruta, separador=";", decimal=",", directorio=tmp_path)

    assert ejecutar_sql("SELECT SUM(Precio) FROM Datos", bd)["filas"] == [[31.0]]