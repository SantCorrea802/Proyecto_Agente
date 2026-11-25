import os
import secrets
from pathlib import Path
from dotenv import load_dotenv
from smolagents import (ToolCallingAgent, OpenAIServerModel, tool,)

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
ejecuciones: list[str] = []

@tool
def obtener_codigo_verificacion() -> str:
    """Genera un código aleatorio de verificación"""

    codigo = str(secrets.randbelow(900000) + 100000)
    ejecuciones.append(codigo)
    print(f"\n[HERRAMIENTA] Código generado: {codigo}")
    return codigo

def verificar_llm() -> None:
    api_key = os.getenv("LLM_API_KEY")
    model_id = os.getenv("LLM_MODEL")
    api_base = os.getenv("LLM_BASE_URL")

    if not all([api_key, model_id, api_base]):
        raise RuntimeError("Faltan variables de entorno en el archivo .env")

    model = OpenAIServerModel(model_id=model_id, api_base=api_base, api_key=api_key,)
    agent = ToolCallingAgent(tools=[obtener_codigo_verificacion], model=model, max_steps=4, add_base_tools=False, verbosity_level=0,)

    print(f"Modelo: {model_id}")
    print("Ejecutando prueba de herramientas...\n")
    ejecuciones.clear()
    respuesta = agent.run(
        "Utiliza la herramienta obtener_codigo_verificacion. "
        "Devuelve únicamente el código generado, sin modificarlo."
    )

    respuesta = str(respuesta).strip()
    print(f"\nRespuesta final: {respuesta}")

    if not ejecuciones:
        raise RuntimeError("El LLM no ejecutó la herramienta.")

    if respuesta != ejecuciones[-1]:
        raise RuntimeError("La respuesta no coincide con el resultado real.")

    print("\nPRUEBA SUPERADA")

if __name__ == "__main__":
    verificar_llm()