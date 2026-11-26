import sqlite3
import pytest
from contextlib import closing
from io import BytesIO
import pandas as pd
from backend.repositorio_fuentes import RepositorioFuentes
from fastapi.testclient import TestClient
from backend import main as api
from backend.conversaciones import RepositorioConversaciones


@pytest.fixture
def cliente_api(tmp_path, monkeypatch):
    repo = RepositorioConversaciones(tmp_path / "app.sqlite3")
    fuentes = RepositorioFuentes(db_path=repo.db_path, root=tmp_path)
    fuente = tmp_path / "Ventas.sqlite"

    with closing(sqlite3.connect(fuente)) as conexion:
        with conexion:
            conexion.execute("CREATE TABLE Datos (Valor INTEGER)")
            conexion.execute("INSERT INTO Datos VALUES (100)")

    fuentes.registrar_predeterminada("ventas", "Ventas", fuente)

    monkeypatch.setattr(api, "repositorio", repo)
    monkeypatch.setattr(api, "repositorio_fuentes", fuentes)

    with TestClient(api.app) as cliente:
        yield cliente, repo, fuente


def test_crear_listar_y_recuperar(cliente_api):
    cliente, _, _ = cliente_api

    respuesta = cliente.post("/api/conversaciones", json={"fuente": "ventas"})
    assert respuesta.status_code == 201
    identificador = respuesta.json()["id"]
    listado = cliente.get("/api/conversaciones")
    detalle = cliente.get(f"/api/conversaciones/{identificador}")
    assert listado.status_code == 200
    assert len(listado.json()) == 1
    assert detalle.status_code == 200
    assert detalle.json()["fuente_id"] == "ventas"
    assert detalle.json()["mensajes"] == []


def test_chat_persiste_y_recupera_historial(cliente_api, monkeypatch):
    cliente, _, _ = cliente_api
    llamadas = []

    def agente_falso(pregunta, db_path=None, historial=None):
        llamadas.append({
            "pregunta": pregunta,
            "db_path": db_path,
            "historial": historial
        })

        return {
            "pregunta": pregunta,
            "respuesta": f"Respuesta {len(llamadas)}",
            "estado": "success",
            "fuente": db_path.name if db_path else None,
            "acciones": [],
            "tablas": [],
            "graficos": [{"tipo": "bar", "titulo": "Ventas"}],
            "cantidad_acciones": 0,
            "tiempo_ms": 1.0,
            "modelo": "modelo-test"
        }

    monkeypatch.setattr(api, "ejecutar_agente", agente_falso)

    primera = cliente.post("/api/chat", json={
        "pregunta": "Analiza las ventas",
        "fuente": "ventas"
    })
    assert primera.status_code == 200
    identificador = primera.json()["conversacion_id"]
    assert primera.json()["persistido"] is True
    segunda = cliente.post("/api/chat", json={
        "pregunta": "¿Cuál es el resultado?",
        "conversacion_id": identificador
    })

    assert segunda.status_code == 200
    assert llamadas[1]["historial"] == [{
        "usuario": "Analiza las ventas",
        "asistente": "Respuesta 1"
    }]

    detalle = cliente.get(f"/api/conversaciones/{identificador}").json()

    assert len(detalle["mensajes"]) == 4
    assert detalle["mensajes"][1]["metadata"]["graficos"][0]["tipo"] == "bar"


def test_cambiar_y_limpiar_fuente(cliente_api):
    cliente, _, _ = cliente_api

    identificador = cliente.post(
        "/api/conversaciones", json={}
    ).json()["id"]

    cambio = cliente.patch(
        f"/api/conversaciones/{identificador}/fuente",
        json={"fuente": "ventas"}
    )

    assert cambio.status_code == 200
    assert cambio.json()["fuente_id"] == "ventas"

    limpieza = cliente.patch(
        f"/api/conversaciones/{identificador}/fuente",
        json={"fuente": None}
    )

    assert limpieza.status_code == 200
    assert limpieza.json()["fuente_id"] is None


def test_eliminar_conversacion_y_mensajes(cliente_api):
    cliente, repo, _ = cliente_api

    identificador = repo.crear_conversacion()
    repo.guardar_turno(identificador, "Hola", "Respuesta")

    respuesta = cliente.delete(
        f"/api/conversaciones/{identificador}"
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["eliminada"] is True

    with sqlite3.connect(repo.db_path) as conexion:
        cantidad = conexion.execute(
            "SELECT COUNT(*) FROM mensajes WHERE conversacion_id = ?",
            (identificador,)
        ).fetchone()[0]

    assert cantidad == 0


def test_conversacion_inexistente(cliente_api):
    cliente, _, _ = cliente_api

    respuesta = cliente.get("/api/conversaciones/id-inexistente")

    assert respuesta.status_code == 404


def test_fuente_inexistente(cliente_api):
    cliente, _, _ = cliente_api

    respuesta = cliente.post(
        "/api/conversaciones",
        json={"fuente": "fuente-desconocida"}
    )

    assert respuesta.status_code == 404


def test_error_agente_no_guarda_turno(cliente_api, monkeypatch):
    cliente, _, _ = cliente_api

    identificador = cliente.post(
        "/api/conversaciones", json={}
    ).json()["id"]

    def agente_fallido(*args, **kwargs):
        raise RuntimeError("Error simulado del modelo")

    monkeypatch.setattr(api, "ejecutar_agente", agente_fallido)

    respuesta = cliente.post("/api/chat", json={
        "pregunta": "Hola",
        "conversacion_id": identificador
    })

    assert respuesta.status_code == 500

    detalle = cliente.get(
        f"/api/conversaciones/{identificador}"
    ).json()

    assert detalle["mensajes"] == []


def test_fuente_no_disponible(cliente_api, monkeypatch):
    cliente, _, fuente = cliente_api

    identificador = cliente.post(
        "/api/conversaciones",
        json={"fuente": "ventas"}
    ).json()["id"]

    fuente.unlink()

    respuesta = cliente.post("/api/chat", json={
        "pregunta": "Analiza mis ventas",
        "conversacion_id": identificador
    })

    assert respuesta.status_code == 409

def test_subir_csv(cliente_api):
    cliente, _, _ = cliente_api
    respuesta = cliente.post("/api/archivos", files={"archivo": ("ventas.csv", b"Producto,Cantidad\nMouse,10\n", "text/csv")})

    assert respuesta.status_code == 201
    fuente = respuesta.json()
    assert fuente["nombre_original"] == "ventas.csv"
    assert fuente["tipo"] == "importada"
    assert fuente["disponible"] is True
    assert "ruta" not in fuente

    ruta = api.repositorio_fuentes.resolver_fuente(fuente["id"])

    with sqlite3.connect(ruta) as conexion:
        assert conexion.execute("SELECT SUM(Cantidad) FROM Datos").fetchone()[0] == 10


def test_subir_excel(cliente_api):
    cliente, _, _ = cliente_api
    contenido = BytesIO()
    pd.DataFrame({"Valor": [10, 20]}).to_excel(contenido, sheet_name="Ventas", index=False)

    respuesta = cliente.post("/api/archivos", files={"archivo": ("ventas.xlsx", contenido.getvalue())}, data={"hoja": "Ventas"})

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre_original"] == "ventas.xlsx"


def test_formato_archivo_no_permitido(cliente_api):
    cliente, _, _ = cliente_api
    respuesta = cliente.post("/api/archivos", files={"archivo": ("prueba.txt", b"Texto")})
    assert respuesta.status_code == 415


def test_archivo_mal_formado(cliente_api):
    cliente, _, _ = cliente_api
    respuesta = cliente.post("/api/archivos", files={"archivo": ("datos.csv", b"A,B\n1,2,3\n")})
    assert respuesta.status_code == 422


def test_limite_archivo_http(cliente_api, monkeypatch):
    cliente, _, _ = cliente_api
    monkeypatch.setattr(api.f, "MAX_BYTES", 5)

    respuesta = cliente.post("/api/archivos", files={"archivo": ("datos.csv", b"A,B\n10,20\n")})
    assert respuesta.status_code == 413


def test_eliminar_fuente_asociada(cliente_api):
    cliente, repo, _ = cliente_api
    fuente = cliente.post("/api/archivos", files={"archivo": ("datos.csv", b"Valor\n100\n")}).json()
    identificador = fuente["id"]
    ruta = api.repositorio_fuentes.resolver_fuente(identificador)

    conversacion = cliente.post("/api/conversaciones", json={"fuente": identificador}).json()
    chat_id = conversacion["id"]
    repo.guardar_turno(chat_id, "Hola", "Respuesta")

    assert cliente.delete(f"/api/archivos/{identificador}").status_code == 409
    assert ruta.is_file()

    cambio = cliente.patch(f"/api/conversaciones/{chat_id}/fuente", json={"fuente": None})
    assert cambio.status_code == 200

    eliminacion = cliente.delete(f"/api/archivos/{identificador}")
    assert eliminacion.status_code == 200
    assert eliminacion.json()["archivo_eliminado"] is True
    assert not ruta.exists()

    assert cliente.get(f"/api/archivos/{identificador}").status_code == 404
    assert len(cliente.get(f"/api/conversaciones/{chat_id}").json()["mensajes"]) == 2


def test_no_eliminar_predeterminada(cliente_api):
    cliente, _, _ = cliente_api
    assert cliente.delete("/api/archivos/ventas").status_code == 403


def test_recuperar_fuente_persistente(cliente_api, monkeypatch):
    cliente, repo, _ = cliente_api
    fuente = cliente.post("/api/archivos", files={"archivo": ("datos.csv", b"Valor\n100\n")}).json()
    identificador = fuente["id"]

    raiz = api.repositorio_fuentes.root
    nuevo_repo = RepositorioFuentes(db_path=repo.db_path, root=raiz)
    monkeypatch.setattr(api, "repositorio_fuentes", nuevo_repo)

    recuperada = cliente.get(f"/api/archivos/{identificador}")

    assert recuperada.status_code == 200
    assert recuperada.json()["id"] == identificador


def test_cambio_fuente_aisla_contexto(cliente_api, monkeypatch):
    cliente, _, _ = cliente_api
    historiales = []

    def agente_simulado(pregunta, db_path=None, historial=None):
        historiales.append(historial)
        return {"pregunta": pregunta, "respuesta": "Respuesta de prueba", "estado": "success"}

    monkeypatch.setattr(api, "ejecutar_agente", agente_simulado)

    primera = cliente.post("/api/chat", json={"pregunta": "Analiza las ventas", "fuente": "ventas"})
    identificador = primera.json()["conversacion_id"]

    cambio = cliente.patch(f"/api/conversaciones/{identificador}/fuente", json={"fuente": None})
    assert cambio.status_code == 200

    segunda = cliente.post("/api/chat", json={"pregunta": "Que es Python", "conversacion_id": identificador})

    assert segunda.status_code == 200
    assert historiales == [[], []]
    assert len(cliente.get(f"/api/conversaciones/{identificador}").json()["mensajes"]) == 4


def test_cors_frontend(cliente_api):
    cliente, _, _ = cliente_api
    respuesta = cliente.options("/api/chat", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "Content-Type"
    })

    assert respuesta.status_code == 200
    assert respuesta.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_salud(cliente_api):
    cliente, _, _ = cliente_api
    respuesta = cliente.get("/api/salud")
    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}


@pytest.mark.parametrize("pregunta", ["   ", "x" * 2001])
def test_pregunta_invalida(cliente_api, pregunta):
    cliente, _, _ = cliente_api
    respuesta = cliente.post("/api/chat", json={"pregunta": pregunta})
    assert respuesta.status_code == 422