from types import SimpleNamespace
from backend import agente as a
from backend import memoria as m

def crear_resultado(pregunta="Pregunta", respuesta="Respuesta", estado="success"):
    return {"pregunta": pregunta, "respuesta": respuesta, "estado": estado}

def test_sin_historial():
    assert m.construir_entrada("Hola", []) == "Hola"

def test_contexto_con_historial():
    historial = [{"usuario": "Que es Python", "asistente": "Un lenguaje de programacion"}]
    entrada = m.construir_entrada("Quien lo creo", historial)
    assert "Que es Python" in entrada
    assert "Un lenguaje de programacion" in entrada
    assert "Quien lo creo" in entrada

def test_limite_turnos():
    historial = []

    for i in range(10):
        m.registrar_turno(historial, crear_resultado(f"Pregunta {i}"))
    assert len(historial) == m.MAX_TURNOS
    assert historial[0]["usuario"] == "Pregunta 5"
    assert historial[-1]["usuario"] == "Pregunta 9"

def test_limite_respuesta():
    historial = []
    respuesta = "x" * 5000
    m.registrar_turno(historial, crear_resultado(respuesta=respuesta))
    assert len(historial[0]["asistente"]) == m.MAX_CARACTERES_RESPUESTA
    assert historial[0]["asistente"].endswith("...")

def test_no_registrar_fallo():
    historial = []
    m.registrar_turno(historial, crear_resultado(estado="max_steps_error"))
    assert historial == []

def test_aislamiento_conversaciones():
    primera, segunda = [], []
    m.registrar_turno(primera, crear_resultado("Pregunta privada"))
    assert len(primera) == 1
    assert segunda == []
    assert "Pregunta privada" not in m.construir_entrada("Hola", segunda)

    primera.clear()
    assert primera == []


def test_integracion_memoria_agente(monkeypatch):
    entradas = []

    def run(entrada):
        entradas.append(entrada)
        return SimpleNamespace(output="Respuesta de prueba", state="success")

    monkeypatch.setattr(a, "crear_modelo", lambda: None)
    monkeypatch.setattr(a, "ToolCallingAgent", lambda **kwargs: SimpleNamespace(run=run))

    historial = [{"usuario": "Que es Python", "asistente": "Un lenguaje"}]
    resultado = a.ejecutar_agente("Quien lo creo", historial=historial)

    assert "Que es Python" in entradas[0]
    assert "Quien lo creo" in entradas[0]
    assert resultado["pregunta"] == "Quien lo creo"
    assert resultado["respuesta"] == "Respuesta de prueba"
    assert resultado["cantidad_acciones"] == 0
    assert len(historial) == 1