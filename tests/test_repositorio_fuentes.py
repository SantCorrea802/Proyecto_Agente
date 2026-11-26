import sqlite3
import pytest
from backend.repositorio_fuentes import RepositorioFuentes

@pytest.fixture
def repositorio(tmp_path):
    return RepositorioFuentes(
        db_path=tmp_path / "app.sqlite3",
        root=tmp_path
    )

@pytest.fixture
def archivo_sqlite(tmp_path):
    directorio = tmp_path / "data" / "importados"
    directorio.mkdir(parents=True)

    ruta = directorio / "ventas.sqlite"

    with sqlite3.connect(ruta) as conexion:
        conexion.execute("CREATE TABLE Datos (Valor INTEGER)")
        conexion.execute("INSERT INTO Datos VALUES (100)")

    return ruta

def test_registrar_fuente_importada(repositorio, archivo_sqlite):
    fuente = repositorio.registrar_importada("ventas.csv", archivo_sqlite)

    assert fuente["nombre"] == "ventas"
    assert fuente["nombre_original"] == "ventas.csv"
    assert fuente["tipo"] == "importada"
    assert fuente["disponible"] is True

def test_recuperar_fuente_registrada(repositorio, archivo_sqlite):
    fuente = repositorio.registrar_importada("ventas.csv", archivo_sqlite)

    recuperada = repositorio.obtener_fuente(fuente["id"])

    assert recuperada["id"] == fuente["id"]
    assert recuperada["ruta"] == archivo_sqlite.resolve()

def test_persistencia_entre_repositorios(tmp_path, archivo_sqlite):
    db_path = tmp_path / "app.sqlite3"

    primero = RepositorioFuentes(db_path=db_path, root=tmp_path)
    fuente = primero.registrar_importada("ventas.csv", archivo_sqlite)

    segundo = RepositorioFuentes(db_path=db_path, root=tmp_path)

    assert segundo.resolver_fuente(fuente["id"]) == archivo_sqlite.resolve()

def test_listar_fuentes(repositorio, archivo_sqlite):
    repositorio.registrar_importada("ventas.csv", archivo_sqlite)

    fuentes = repositorio.listar_fuentes()

    assert len(fuentes) == 1
    assert fuentes[0]["nombre"] == "ventas"

def test_fuente_inexistente(repositorio):
    with pytest.raises(KeyError):
        repositorio.resolver_fuente("no_existe")


def test_archivo_fuera_del_directorio_permitido(repositorio, tmp_path):
    archivo = tmp_path / "externo.sqlite"

    with sqlite3.connect(archivo):
        pass

    with pytest.raises(ValueError):
        repositorio.registrar_importada("externo.sqlite", archivo)


def test_archivo_no_sqlite(repositorio, tmp_path):
    directorio = tmp_path / "data" / "importados"
    directorio.mkdir(parents=True)

    archivo = directorio / "incorrecto.sqlite"
    archivo.write_text("Esto no es SQLite", encoding="utf-8")

    with pytest.raises(ValueError):
        repositorio.registrar_importada("incorrecto.csv", archivo)

def test_fuente_predeterminada_no_disponible(repositorio, tmp_path):
    ruta = tmp_path / "data" / "Chinook.sqlite"

    fuente = repositorio.registrar_predeterminada("chinook", "Chinook", ruta)

    assert fuente["id"] == "chinook"
    assert fuente["disponible"] is False