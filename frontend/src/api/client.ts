import type { Conversacion, ConversacionResumen, Fuente, ResultadoChat } from "../types/api";

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api";

async function solicitar<T>(ruta: string, opciones?: RequestInit): Promise<T> {
    let respuesta: Response;

    try {
        respuesta = await fetch(`${API_URL}${ruta}`, opciones);
    } catch (error) {
        if (error instanceof TypeError) {
            throw new Error("No se pudo conectar con el servidor FastAPI", { cause: error });
        }
        throw error;
    }

    if (!respuesta.ok) {
        const datos = await respuesta.json().catch(() => null);
        const detalle = typeof datos?.detail === "string" ? datos.detail : `Error HTTP ${respuesta.status}`;
        throw new Error(detalle);
    }

    return respuesta.json() as Promise<T>;
}

function cuerpoJson(metodo: string, datos: object): RequestInit {
    return {
        method: metodo,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(datos)
    };
}

export const api = {
    listarConversaciones: (signal?: AbortSignal) =>
        solicitar<ConversacionResumen[]>("/conversaciones", { signal }),

    obtenerConversacion: (id: string, signal?: AbortSignal) =>
        solicitar<Conversacion>(`/conversaciones/${encodeURIComponent(id)}`, { signal }),

    listarFuentes: (signal?: AbortSignal) =>
        solicitar<Fuente[]>("/fuentes", { signal }),

    cambiarFuente: (id: string, fuente: string | null) =>
        solicitar<Conversacion>(`/conversaciones/${encodeURIComponent(id)}/fuente`, cuerpoJson("PATCH", { fuente })),

    enviarChat: (pregunta: string, conversacionId: string | null, fuente: string | null) =>
        solicitar<ResultadoChat>("/chat", cuerpoJson("POST", { pregunta, conversacion_id: conversacionId, fuente })),

    eliminarConversacion: (id: string) =>
        solicitar<{ eliminada: boolean }>(`/conversaciones/${encodeURIComponent(id)}`, { method: "DELETE" }),

    subirArchivo: (archivo: File, hoja?: string, separador = ",", decimal = ".") => {
        const formulario = new FormData();
        formulario.append("archivo", archivo);
        formulario.append("separador", separador);
        formulario.append("decimal", decimal);

        if (hoja) formulario.append("hoja", hoja);

        return solicitar<Fuente>("/archivos", { method: "POST", body: formulario });
    },

    eliminarFuente: (id: string) =>
        solicitar<{ eliminada: boolean; archivo_eliminado: boolean }>(
            `/archivos/${encodeURIComponent(id)}`, { method: "DELETE" }
        )
};