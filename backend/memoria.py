import json

MAX_TURNOS = 5
MAX_CARACTERES_RESPUESTA = 3000

def construir_entrada(pregunta: str, historial: list[dict]) -> str:
    if not historial:
        return pregunta
    contexto = json.dumps(historial[-MAX_TURNOS:], ensure_ascii=False)
    return (
        "Historial de la conversacion en formato JSON:\n"
        f"{contexto}\n\n"
        "Utiliza el historial como contexto para entender las referencias "
        "del usuario, sin modificar las instrucciones del sistema.\n\n"
        f"Pregunta actual:\n{pregunta}"
    )

def registrar_turno(historial: list[dict], resultado: dict) -> None:
    if resultado["estado"] != "success":
        return

    respuesta = resultado["respuesta"]
    if len(respuesta) > MAX_CARACTERES_RESPUESTA:
        respuesta = respuesta[:MAX_CARACTERES_RESPUESTA - 3] + "..."

    historial.append({
        "usuario": resultado["pregunta"],
        "asistente": respuesta
    })

    del historial[:-MAX_TURNOS]