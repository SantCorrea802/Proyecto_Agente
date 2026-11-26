import sqlite3
import pytest
from backend.conversaciones import RepositorioConversaciones

@pytest.fixture
def repo(tmp_path):
    return RepositorioConversaciones(tmp_path / "app.sqlite3")


def test_crear_y_listar_conversaciones(repo):
    primera = repo.crear_conversacion()
    segunda = repo.crear_conversacion()

    resultado = repo.listar_conversaciones()
    identificadores = {c["id"] for c in resultado}

    assert primera != segunda
    assert len(resultado) == 2
    assert identificadores == {primera, segunda}

def test_persistencia_y_recuperacion(tmp_path):
    ruta = tmp_path / "app.sqlite3"
    repo1 = RepositorioConversaciones(ruta)

    identificador = repo1.crear_conversacion()
    repo1.guardar_mensaje(identificador, "user", "¿Qué es Python?")
    repo1.guardar_mensaje(
        identificador, "assistant", "Es un lenguaje de programación."
    )

    repo2 = RepositorioConversaciones(ruta)
    conversacion = repo2.obtener_conversacion(identificador)

    assert len(conversacion["mensajes"]) == 2
    assert conversacion["historial"][0]["usuario"] == "¿Qué es Python?"
    assert conversacion["historial"][0]["asistente"] == "Es un lenguaje de programación."
    assert conversacion["titulo"] == "¿Qué es Python?"

def test_aislamiento_conversaciones(repo):
    primera = repo.crear_conversacion()
    segunda = repo.crear_conversacion()
    repo.guardar_mensaje(primera, "user", "Mensaje privado")

    assert len(repo.obtener_conversacion(primera)["mensajes"]) == 1
    assert repo.obtener_conversacion(segunda)["mensajes"] == []


def test_cambiar_fuente_y_ocultar_ruta(repo, tmp_path):
    identificador = repo.crear_conversacion()
    ruta = tmp_path / "Chinook.sqlite"

    repo.cambiar_fuente(identificador, "chinook", ruta, "Chinook.sqlite")

    detalle = repo.obtener_conversacion(identificador)
    resumen = repo.listar_conversaciones()[0]
    assert detalle["fuente_id"] == "chinook"
    assert detalle["db_path"] == ruta.resolve()
    assert "ruta_fuente" not in resumen
    assert "db_path" not in resumen

def test_limpiar_historial(repo):
    identificador = repo.crear_conversacion()
    repo.guardar_mensaje(identificador, "user", "Hola")
    repo.guardar_mensaje(identificador, "assistant", "Hola, ¿cómo estás?")
    repo.limpiar_historial(identificador)
    resultado = repo.obtener_conversacion(identificador)
    assert resultado["mensajes"] == []
    assert resultado["historial"] == []
    assert resultado["titulo"] == "Nueva conversación"

def test_eliminar_conversacion_y_mensajes(repo):
    identificador = repo.crear_conversacion()
    repo.guardar_mensaje(identificador, "user", "Hola")

    assert repo.eliminar_conversacion(identificador)
    assert not repo.eliminar_conversacion(identificador)

    with sqlite3.connect(repo.db_path) as conexion:
        cantidad = conexion.execute(
            "SELECT COUNT(*) FROM mensajes WHERE conversacion_id = ?",
            (identificador,)
        ).fetchone()[0]

    assert cantidad == 0


def test_metadata_de_mensajes(repo):
    identificador = repo.crear_conversacion()
    metadata = {"tipo": "bar", "valores": [10, 20, 30]}

    repo.guardar_mensaje(
        identificador, "assistant", "Gráfico generado", metadata
    )

    mensajes = repo.obtener_conversacion(identificador)["mensajes"]

    assert mensajes[0]["metadata"] == metadata

def test_rol_invalido(repo):
    identificador = repo.crear_conversacion()

    with pytest.raises(ValueError):
        repo.guardar_mensaje(identificador, "admin", "Mensaje")

def test_conversacion_inexistente(repo):
    with pytest.raises(KeyError):
        repo.obtener_conversacion("id-inexistente")