export interface Fuente {
    id: string;
    nombre: string;
    nombre_original: string;
    tipo: "predeterminada" | "importada";
    creada_en: string;
    disponible: boolean;
}

export interface Metadatos {
    estado?: string;
    fuente?: string | null;
    fuente_id?: string | null;
    acciones?: Record<string, unknown>[];
    tablas?: Record<string, unknown>[];
    graficos?: Record<string, unknown>[];
    cantidad_acciones?: number;
    tiempo_ms?: number;
    modelo?: string | null;
}

export interface Mensaje {
    id: number | string;
    rol: "user" | "assistant";
    contenido: string;
    metadata: Metadatos;
    creado_en: string;
    estado_temporal?: "pensando";
}

export interface ConversacionResumen {
    id: string;
    titulo: string;
    creada_en: string;
    actualizada_en: string;
    fuente_id: string | null;
    nombre_fuente: string | null;
    cantidad_mensajes: number;
    cantidad_turnos: number;
}

export interface Conversacion {
    id: string;
    titulo: string;
    creada_en: string;
    actualizada_en: string;
    fuente_id: string | null;
    nombre_fuente: string | null;
    fuente_disponible: boolean | null;
    mensajes: Mensaje[];
}

export interface ResultadoChat extends Metadatos {
    conversacion_id: string;
    pregunta: string;
    respuesta: string;
    estado: string;
    persistido?: boolean;
}