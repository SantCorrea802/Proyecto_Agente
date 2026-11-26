import argparse
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import json
from backend.agente import ejecutar_agente
from backend.memoria import registrar_turno
from backend.fuentes_datos import importar_archivo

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
    parser = argparse.ArgumentParser(description="Asistente inteligente de IA")

    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--db", type=Path, help="Base de datos SQLite")
    grupo.add_argument("--archivo", type=Path, help="Archivo CSV o Excel")

    parser.add_argument("--hoja", type=str, help="Hoja del archivo Excel")
    parser.add_argument("--separador", default=",", help="Separador del CSV")
    parser.add_argument("--decimal", default=".", help="Separador decimal del CSV")
    args = parser.parse_args()

    db_path = None
    fuente = "Ninguna"

    if args.hoja is not None and args.archivo is None:
        parser.error("--hoja requiere --archivo")

    try:
        if args.db:
            db_path = args.db.resolve()

            if not db_path.is_file():
                raise FileNotFoundError("No se encontro la base de datos")

            fuente = args.db.name

        elif args.archivo:
            db_path = importar_archivo(
                args.archivo, hoja=args.hoja,
                separador=args.separador, decimal=args.decimal
            )
            fuente = args.archivo.name

            if args.hoja:
                fuente += f" - {args.hoja}"

    except Exception as error:
        parser.error(str(error))

    print("=" * 55)
    print("ASISTENTE INTELIGENTE DE IA")
    print(f"Fuente de datos: {fuente}")
    print("Escribe 'salir' para terminar o '/limpiar' para reiniciar la conversacion")
    print("=" * 55)

    historial = []

    while True:
        try:
            pregunta = input("\nUsuario: ").strip()

            if pregunta.lower() == "salir":
                break

            if pregunta.lower() == "/limpiar":
                historial.clear()
                print("Historial eliminado")
                continue

            if not pregunta:
                continue

            resultado = ejecutar_agente(pregunta, db_path, historial)
            registrar_turno(historial, resultado)
            print("\nAgente:")
            print(resultado["respuesta"])
            if resultado["acciones"]:
                print("\nAcciones ejecutadas:")

                for i, accion in enumerate(resultado["acciones"], start=1):
                    print(f"\n{i}. {accion['herramienta']}")
                    print(f"Argumentos: {accion['argumentos']}")
                    print(f"Estado: {accion['estado']}")
                    print(f"Tiempo: {accion['tiempo_ms']} ms")

                    if accion["error"]:
                        print(f"Error: {accion['error']}")

            print("\nGraficos generados:")
            print(f"Turnos en memoria: {len(historial)}")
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