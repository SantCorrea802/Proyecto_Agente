import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { ConversacionResumen, Fuente, Mensaje, Metadatos } from "../types/api";
import { leerNavegacion, guardarNavegacion } from "../utils/navegacion";

export function useWorkspace() {
    const [conversaciones, setConversaciones] = useState<ConversacionResumen[]>([]);
    const [fuentes, setFuentes] = useState<Fuente[]>([]);
    const [mensajes, setMensajes] = useState<Mensaje[]>([]);
    const [conversacionId, setConversacionId] = useState<string | null>(null);
    const [fuenteId, setFuenteId] = useState<string | null>(null);
    const [cargando, setCargando] = useState(true);
    const [procesando, setProcesando] = useState(false);
    const [error, setError] = useState("");
    const bloqueo = useRef(false);
    const [aviso, setAviso] = useState("");

    const ocupado = cargando || procesando;


    useEffect(() => {
        const controller = new AbortController();
        const signal = controller.signal;

        async function inicializar() {
            try {
                const [historial, fuentesDisponibles] = await Promise.all([
                    api.listarConversaciones(signal),
                    api.listarFuentes(signal)
                ]);

                if (signal.aborted) return;

                setConversaciones(historial);
                setFuentes(fuentesDisponibles);

                const id = leerNavegacion("conversacion");

                if (id && historial.some(c => c.id === id)) {
                    const conversacion = await api.obtenerConversacion(id, signal);

                    if (signal.aborted) return;

                    setConversacionId(conversacion.id);
                    setFuenteId(conversacion.fuente_id);
                    setMensajes(conversacion.mensajes);
                } else if (id) {
                    guardarNavegacion("conversacion", null);
                }
            } catch (error) {
                if (!signal.aborted) {
                    setError(error instanceof Error ? error.message : "Error de conexión");
                }
            } finally {
                if (!signal.aborted) setCargando(false);
            }
        }

        void inicializar();

        return () => controller.abort();
    }, []);


    async function ejecutar(operacion: () => Promise<void>): Promise<boolean> {
        if (cargando || bloqueo.current) return false;

        bloqueo.current = true;
        setProcesando(true);
        setError("");

        try {
            await operacion();
            return true;
        } catch (error) {
            setError(error instanceof Error ? error.message : "Ocurrió un error inesperado");
            return false;
        } finally {
            bloqueo.current = false;
            setProcesando(false);
        }
    }

    async function actualizarHistorial() {
        try {
            setConversaciones(await api.listarConversaciones());
        } catch {
            setError("La operación terminó, pero no se pudo actualizar el historial");
        }
    }

    function nuevoChat() {
        if (ocupado || bloqueo.current) return;

        setConversacionId(null);
        setFuenteId(null);
        setMensajes([]);
        setError("");
    }

    function abrirConversacion(id: string) {
        return ejecutar(async () => {
            const conversacion = await api.obtenerConversacion(id);

            setConversacionId(conversacion.id);
            guardarNavegacion("conversacion", conversacion.id);
            setFuenteId(conversacion.fuente_id);
            setMensajes(conversacion.mensajes);
        });
    }

    function seleccionarFuente(id: string | null) {
        return ejecutar(async () => {
            if (conversacionId) await api.cambiarFuente(conversacionId, id);

            setFuenteId(id);

            if (conversacionId) await actualizarHistorial();
        });
    }


    function enviar(pregunta: string, archivo: File | null, onArchivoImportado: () => void) {
        return ejecutar(async () => {
            const idUsuario = crypto.randomUUID();
            const idAsistente = crypto.randomUUID();
            const ahora = new Date().toISOString();

            setAviso("");
            setMensajes(actuales => [
                ...actuales,
                { id: idUsuario, rol: "user", contenido: pregunta, metadata: {}, creado_en: ahora },
                { id: idAsistente, rol: "assistant", contenido: "", metadata: {}, creado_en: ahora, estado_temporal: "pensando" }
            ]);

            try {
                let fuenteActiva = fuenteId;

                if (archivo) {
                    const fuente = await api.subirArchivo(archivo);
                    setFuentes(actuales => [...actuales, fuente]);
                    onArchivoImportado();

                    if (conversacionId) await api.cambiarFuente(conversacionId, fuente.id);

                    fuenteActiva = fuente.id;
                    setFuenteId(fuente.id);
                }

                const resultado = await api.enviarChat(pregunta, conversacionId, fuenteActiva);

                if (!resultado.respuesta?.trim()) {
                    throw new Error("El agente no devolvió una respuesta válida");
                }

                setConversacionId(resultado.conversacion_id);
                guardarNavegacion("conversacion", resultado.conversacion_id);

                const metadata: Metadatos = {
                    estado: resultado.estado,
                    fuente: resultado.fuente,
                    fuente_id: fuenteActiva,
                    acciones: resultado.acciones,
                    tablas: resultado.tablas,
                    graficos: resultado.graficos,
                    cantidad_acciones: resultado.cantidad_acciones,
                    tiempo_ms: resultado.tiempo_ms,
                    modelo: resultado.modelo
                };

                setMensajes(actuales => actuales.map(mensaje =>
                    mensaje.id === idAsistente
                        ? { ...mensaje, contenido: resultado.respuesta, metadata, estado_temporal: undefined }
                        : mensaje
                ));

                if (resultado.persistido === false) {
                    setAviso("El agente respondió, pero el servidor no confirmó el almacenamiento de la respuesta.");
                } else if (resultado.estado !== "success") {
                    setAviso("El agente devolvió una respuesta con estado: " + resultado.estado);
                }

                await actualizarHistorial();
            } catch (error) {
                setMensajes(actuales => actuales.filter(mensaje => mensaje.id !== idAsistente));
                throw error;
            }
        });
    }


    function eliminarConversacion(id: string) {
        return ejecutar(async () => {
            await api.eliminarConversacion(id);
            setConversaciones(actuales => actuales.filter(c => c.id !== id));

            if (conversacionId === id) {
                guardarNavegacion("conversacion", null);
                setConversacionId(null);
                setFuenteId(null);
                setMensajes([]);
            }
        });
    }

    function eliminarFuente(id: string) {
        return ejecutar(async () => {
            const resultado = await api.eliminarFuente(id);
            setFuentes(actuales => actuales.filter(f => f.id !== id));

            if (fuenteId === id) setFuenteId(null);

            if (!resultado.archivo_eliminado) {
                setError("Se eliminó el registro, pero no el archivo físico");
            }
        });
    }

    return {
        conversaciones, fuentes, mensajes, conversacionId, fuenteId,
        ocupado, cargando, error, aviso, nuevoChat, abrirConversacion,
        seleccionarFuente, enviar, eliminarConversacion, eliminarFuente
    };
}