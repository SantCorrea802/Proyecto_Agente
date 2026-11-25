import numpy as np
import matplotlib.pyplot as plt
import json
from backend.agente import ejecutar_agente

def mostrar_grafico(grafico: dict):
    tipo = grafico["tipo"]
    fig, ax = plt.subplots(figsize=(10, 5))

    if tipo == "bar":
        ax.bar(grafico["etiquetas"], grafico["valores"])

    elif tipo == "line":
        ax.plot(grafico["etiquetas"], grafico["valores"], marker="o", markersize=3)

    elif tipo == "pie":
        ax.pie(grafico["valores"], labels=grafico["etiquetas"], autopct="%1.1f%%")

    elif tipo == "scatter":
        x = [p["x"] for p in grafico["puntos"]]
        y = [p["y"] for p in grafico["puntos"]]
        ax.scatter(x, y, alpha=0.6, s=20)

    elif tipo == "histogram":
        ax.stairs(grafico["frecuencias"], grafico["bordes"], fill=True)

    elif tipo == "confusion_matrix":
        matriz = np.array(grafico["matriz"])
        etiquetas = grafico["etiquetas"]

        imagen = ax.imshow(matriz, cmap="Blues")
        fig.colorbar(imagen, ax=ax)

        ax.set_xticks(range(len(etiquetas)), etiquetas)
        ax.set_yticks(range(len(etiquetas)), etiquetas)

        for i in range(len(etiquetas)):
            for j in range(len(etiquetas)):
                color = "white" if matriz[i, j] > matriz.max() / 2 else "black"
                ax.text(j, i, matriz[i, j], ha="center", va="center", color=color)

    else:
        plt.close(fig)
        raise ValueError("Tipo de grafico no soportado")

    ax.set_title(grafico["titulo"])

    if tipo != "pie":
        ax.set_xlabel(grafico["eje_x"])
        ax.set_ylabel(grafico["eje_y"])

    if tipo in {"bar", "line"}:
        ax.tick_params(axis="x", labelrotation=45)

    if tipo in {"bar", "line", "scatter", "histogram"}:
        ax.grid(axis="y", alpha=0.2)

    fig.tight_layout()
    plt.show()
    plt.close(fig)

def main():
    print("=" * 55)
    print("AGENTE ANALISTA DE DATOS - CHINOOK")
    print("Escribe 'salir' para terminar")
    print("=" * 55)

    while True:
        try:
            pregunta = input("\nUsuario: ").strip()
            if pregunta.lower() == "salir":
                break
            if not pregunta:
                continue

            resultado = ejecutar_agente(pregunta)
            print("\nAgente:")
            print(resultado["respuesta"])
            print("\nAcciones ejecutadas:")
            for i, accion in enumerate(resultado["acciones"], start=1):
                print(f"\n{i}. {accion['herramienta']}")
                print(f"Argumentos: {accion['argumentos']}")
                print(f"Estado: {accion['estado']}")
                print(f"Tiempo: {accion['tiempo_ms']} ms")

                if accion["error"]:
                    print(f"Error: {accion['error']}")

            print("\nGraficos generados:")

            for grafico in resultado["graficos"]:
                print(f'{grafico["tipo"]}: {grafico["titulo"]}')
                mostrar_grafico(grafico)

            print(f"\nEstado final: {resultado['estado']}")
            print(f"Total de acciones: {resultado['cantidad_acciones']}")
            print(f"Tiempo total: {resultado['tiempo_ms'] / 1000:.2f} s")

        except (KeyboardInterrupt, EOFError):
            break
        except Exception as error:
            print(f"Error durante la ejecucion: {type(error).__name__}")

    print("\nSesion finalizada")

if __name__ == "__main__":
    main()