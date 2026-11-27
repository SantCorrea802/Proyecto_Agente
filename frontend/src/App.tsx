import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import {
    ArrowUp, BarChart3, BookOpen, Database, FileSpreadsheet, Menu,
    Paperclip, Sparkles, X, PanelLeftClose, PanelLeftOpen, Trash2, LoaderCircle
} from "lucide-react";
import { Sidebar, type AppView } from "./components/layout/Sidebar";
import { ThemeToggle } from "./components/layout/ThemeToggle";
import { useWorkspace } from "./hooks/useWorkspace";
import MessageContent from "./components/MessageContent";
import { leerNavegacion, guardarNavegacion } from "./utils/navegacion";
import ResultadosAgente from "./components/ResultadosAgente";

const suggestions = [
    {
        title: "Consulta cualquier tema",
        description: "Historia, ciencia, matemáticas y tecnología.",
        prompt: "Explícame el teorema de Bayes con un ejemplo.",
        icon: BookOpen
    },
    {
        title: "Analiza mis datos",
        description: "Encuentra patrones y calcula estadísticas.",
        prompt: "Analiza mis datos e identifica los principales hallazgos.",
        icon: BarChart3
    },
    {
        title: "Consulta una base de datos",
        description: "Explora tablas, registros y relaciones.",
        prompt: "Muéstrame las tablas y la estructura de mi base de datos.",
        icon: Database
    },
    {
        title: "Genera visualizaciones",
        description: "Crea gráficos a partir de tus datos.",
        prompt: "Genera un gráfico de barras con las principales categorías.",
        icon: FileSpreadsheet
    }
];

function App() {
    const workspace = useWorkspace();
    const { mensajes, conversaciones, fuentes, ocupado } = workspace;

    const [activeView, setActiveView] = useState<AppView>(() => {
        const vista = leerNavegacion("vista");
        return vista === "history" || vista === "sources" ? vista : "chat";
    });
    const [mobileSidebarOpen, setMobileSidebarOpen] = useState(false);
    const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);
    const [prompt, setPrompt] = useState("");
    const [selectedFile, setSelectedFile] = useState<File | null>(null);
    const [notice, setNotice] = useState("");

    const fileInputRef = useRef<HTMLInputElement>(null);
    const bottomRef = useRef<HTMLDivElement>(null);

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ block: "end" });
    }, [mensajes, activeView]);

    useEffect(() => {
        guardarNavegacion("vista", activeView);
    }, [activeView]);

    function eliminarArchivo() {
        setSelectedFile(null);
        if (fileInputRef.current) fileInputRef.current.value = "";
    }

    function nuevaConversacion() {
        if (ocupado) return;

        workspace.nuevoChat();
        setActiveView("chat");
        setMobileSidebarOpen(false);
        setPrompt("");
        setNotice("");
        eliminarArchivo();
    }

    async function abrirConversacion(id: string) {
        if (!await workspace.abrirConversacion(id)) return;

        setActiveView("chat");
        setMobileSidebarOpen(false);
        setPrompt("");
        setNotice("");
        eliminarArchivo();
    }

    function seleccionarArchivo(event: ChangeEvent<HTMLInputElement>) {
        const archivo = event.target.files?.[0];

        if (!archivo) return;

        if (!/\.(csv|xlsx)$/i.test(archivo.name)) {
            eliminarArchivo();
            setNotice("Solo se admiten archivos CSV y XLSX");
            return;
        }

        if (archivo.size > 10 * 1024 * 1024 || archivo.size === 0) {
            eliminarArchivo();
            setNotice("El archivo debe contener datos y no superar 10 MiB");
            return;
        }

        setSelectedFile(archivo);
        setNotice("");
    }

    async function enviarConsulta(event: FormEvent<HTMLFormElement>) {
        event.preventDefault();

        const pregunta = prompt.trim();
        if (!pregunta || ocupado) return;

        setNotice("");

        if (await workspace.enviar(pregunta, selectedFile, eliminarArchivo)) {
            setPrompt("");
        }
    }

    const tituloChat = conversaciones.find(c => c.id === workspace.conversacionId)?.titulo;
    const titulo = activeView === "chat" ? tituloChat ?? "Nueva conversación"
        : activeView === "history" ? "Historial" : "Fuentes de datos";

    const sidebarProps = {
        activeView,
        onViewChange: setActiveView,
        onNewChat: nuevaConversacion,
        conversaciones,
        conversacionId: workspace.conversacionId,
        onOpenConversation: abrirConversacion,
        ocupado
    };

    return (
        <div className="flex h-dvh min-h-0 w-full overflow-hidden bg-slate-50 text-slate-900 dark:bg-[#0b0d12] dark:text-slate-100">
            <div id="desktop-sidebar" className={desktopSidebarOpen ? "hidden shrink-0 md:block" : "hidden"}>
                <Sidebar {...sidebarProps} />
            </div>

            {mobileSidebarOpen && (
                <div className="fixed inset-0 z-50 flex md:hidden">
                    <button type="button" aria-label="Cerrar menú" onClick={() => setMobileSidebarOpen(false)}
                        className="absolute inset-0 bg-black/50" />
                    <div className="relative z-10 h-full shadow-2xl">
                        <Sidebar {...sidebarProps} onClose={() => setMobileSidebarOpen(false)} />
                    </div>
                </div>
            )}

            <div className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden">
                <header className="flex h-16 shrink-0 items-center justify-between gap-2 border-b border-slate-200 bg-white/80 px-4 md:pl-2 md:pr-8 dark:border-slate-800 dark:bg-[#10131a]/80">
                    <div className="flex min-w-0 items-center gap-3">
                        <button type="button" onClick={() => setMobileSidebarOpen(true)} aria-label="Abrir menú"
                            className="rounded-lg p-2 hover:bg-slate-100 md:hidden dark:hover:bg-slate-800">
                            <Menu size={20} />
                        </button>

                        <button type="button" onClick={() => setDesktopSidebarOpen(current => !current)}
                            aria-expanded={desktopSidebarOpen} aria-controls="desktop-sidebar"
                            aria-label={desktopSidebarOpen ? "Contraer barra lateral" : "Expandir barra lateral"}
                            title={desktopSidebarOpen ? "Contraer barra lateral" : "Expandir barra lateral"}
                            className="hidden shrink-0 rounded-lg p-2 hover:bg-slate-100 md:flex dark:hover:bg-slate-800">
                            {desktopSidebarOpen ? <PanelLeftClose size={20} /> : <PanelLeftOpen size={20} />}
                        </button>

                        <div className="min-w-0">
                            <h2 className="truncate text-sm font-semibold">{titulo}</h2>
                            <p className="hidden text-xs text-slate-500 sm:block dark:text-slate-400">
                                Asistente inteligente de propósito general
                            </p>
                        </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                        <select value={workspace.fuenteId ?? ""} disabled={ocupado}
                            aria-label="Fuente de datos activa"
                            onChange={event => void workspace.seleccionarFuente(event.target.value || null)}
                            className="max-w-36 rounded-full border border-slate-200 bg-white px-3 py-2 text-xs outline-none sm:max-w-60 dark:border-slate-700 dark:bg-[#151923]">
                            <option value="">Sin fuente activa</option>

                            {workspace.fuenteId && !fuentes.some(f => f.id === workspace.fuenteId) && (
                                <option value={workspace.fuenteId} disabled>Fuente no disponible</option>
                            )}

                            {fuentes.map(fuente => (
                                <option key={fuente.id} value={fuente.id} disabled={!fuente.disponible}>
                                    {fuente.nombre_original}{!fuente.disponible ? " (No disponible)" : ""}
                                </option>
                            ))}
                        </select>

                        <div className="md:hidden">
                            <ThemeToggle compact />
                        </div>
                    </div>
                </header>

                {workspace.error && (
                    <div role="alert" className="shrink-0 border-b border-red-200 bg-red-50 px-5 py-3 text-sm break-words text-red-700 dark:border-red-900 dark:bg-red-950/50 dark:text-red-300">
                        {workspace.error}
                    </div>
                )}
                {workspace.aviso && (
                    <div role="status" className="shrink-0 border-b border-amber-200 bg-amber-50 px-5 py-3 text-sm text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300">
                        {workspace.aviso}
                    </div>
                )}

                <main className="flex min-h-0 flex-1 flex-col overflow-hidden">
                    {activeView === "chat" ? (
                        <div className="flex min-h-0 w-full flex-1 flex-col pb-3 pt-3">
                            <section className="flex min-h-0 w-full flex-1 flex-col overflow-x-hidden overflow-y-auto overscroll-contain px-5 py-4 sm:px-8">
                                {mensajes.length === 0 ? (
                                    <div className="mx-auto my-auto w-full max-w-3xl">
                                        <div className="mb-7 flex justify-center">
                                            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-600 text-white shadow-lg shadow-indigo-600/20">
                                                <Sparkles size={27} />
                                            </div>
                                        </div>

                                        <div className="text-center">
                                            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-indigo-600 dark:text-indigo-400">
                                                Tu asistente inteligente
                                            </p>
                                            <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
                                                ¿Qué necesitas resolver hoy?
                                            </h1>
                                            <p className="mx-auto mt-4 max-w-xl text-sm leading-6 text-slate-500 sm:text-base dark:text-slate-400">
                                                Consulta conocimientos, analiza archivos y explora tus datos desde un solo lugar.
                                            </p>
                                        </div>

                                        <div className="mt-8 grid grid-cols-1 gap-3 sm:grid-cols-2">
                                            {suggestions.map(({ title, description, prompt: texto, icon: Icon }) => (
                                                <button key={title} type="button" disabled={ocupado}
                                                    onClick={() => setPrompt(texto)}
                                                    className="group rounded-2xl border border-slate-200 bg-white p-4 text-left transition-all hover:border-indigo-300 hover:shadow-md dark:border-slate-800 dark:bg-[#121620] dark:hover:border-indigo-500/50">
                                                    <div className="flex items-center gap-3">
                                                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                                                            <Icon size={19} />
                                                        </div>
                                                        <div>
                                                            <h3 className="text-sm font-semibold">{title}</h3>
                                                            <p className="mt-1 text-xs leading-5 text-slate-500 dark:text-slate-400">{description}</p>
                                                        </div>
                                                    </div>
                                                </button>
                                            ))}
                                        </div>
                                    </div>
                                ) : (
                                    <div className="mx-auto w-full max-w-3xl space-y-7 py-4">
                                        {mensajes.map(mensaje => (
                                            <div key={mensaje.id} className={`flex gap-3 ${mensaje.rol === "user" ? "justify-end" : "justify-start"}`}>
                                                {mensaje.rol === "assistant" && (
                                                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white">
                                                        <Sparkles size={18} />
                                                    </div>
                                                )}

                                                <div className={`min-w-0 text-sm leading-7 wrap-break-word whitespace-pre-wrap ${
                                                    mensaje.rol === "user"
                                                        ? "max-w-[85%] rounded-2xl bg-indigo-600 px-4 py-3 text-white"
                                                        : "flex-1 py-1"
                                                }`}>
                                                    {mensaje.estado_temporal === "pensando" ? (
                                                        <div className="flex items-center gap-2 py-2 text-sm text-slate-500">
                                                            <LoaderCircle size={16} className="animate-spin" />
                                                            El asistente está analizando tu solicitud...
                                                        </div>
                                                    ) : mensaje.rol === "user" ? (
                                                        mensaje.contenido
                                                    ) : (
                                                        <div className="min-w-0 whitespace-normal">
                                                            <MessageContent content={mensaje.contenido} />
                                                            <ResultadosAgente metadata={mensaje.metadata} />
                                                        </div>
                                                    )}
                                                </div>
                                            </div>
                                        ))}
                                        <div ref={bottomRef} />
                                    </div>
                                )}
                            </section>

                            <section className="w-full shrink-0 px-5 pt-3 sm:px-8">
                                <form onSubmit={enviarConsulta}
                                    className="rounded-2xl border border-slate-200 bg-white p-3 shadow-sm focus-within:border-indigo-300 dark:border-slate-700 dark:bg-[#151923] dark:focus-within:border-indigo-500/60 mx-auto w-full max-w-3xl">
                                    {selectedFile && (
                                        <div className="mb-3 flex items-center gap-2 rounded-lg bg-indigo-50 px-3 py-2 text-xs text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300">
                                            <FileSpreadsheet size={16} />
                                            <span className="min-w-0 flex-1 truncate">{selectedFile.name}</span>
                                            <button type="button" disabled={ocupado} onClick={eliminarArchivo}
                                                aria-label="Eliminar archivo"
                                                className="cursor-pointer rounded-lg p-1 hover:bg-indigo-100 disabled:cursor-not-allowed dark:hover:bg-indigo-500/20">
                                                <X size={16} />
                                            </button>
                                        </div>
                                    )}

                                    <textarea value={prompt} rows={2} maxLength={2000} disabled={ocupado}
                                        onChange={event => setPrompt(event.target.value)}
                                        placeholder="Escribe una pregunta o describe el análisis que necesitas..."
                                        className="w-full resize-none bg-transparent px-2 py-2 text-sm outline-none placeholder:text-slate-400 dark:placeholder:text-slate-500"
                                        onKeyDown={event => {
                                            if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                                                event.preventDefault();
                                                event.currentTarget.form?.requestSubmit();
                                            }
                                        }} />

                                    <div className="flex items-center justify-between gap-3 pt-2">
                                        <div className="flex items-center gap-2">
                                            <label htmlFor="file-upload"
                                                className="flex cursor-pointer items-center gap-2 rounded-lg px-3 py-2 text-xs text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800">
                                                <Paperclip size={16} />
                                                Adjuntar archivo
                                            </label>
                                            <input ref={fileInputRef} id="file-upload" type="file" accept=".csv,.xlsx"
                                                onChange={seleccionarArchivo} disabled={ocupado} className="sr-only" />
                                            <span className="hidden text-[11px] text-slate-400 sm:inline">CSV · XLSX</span>
                                        </div>

                                        <button type="submit" disabled={ocupado || !prompt.trim()} aria-label="Enviar consulta"
                                            className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-400 dark:disabled:bg-slate-700">
                                            {ocupado ? <LoaderCircle size={19} className="animate-spin" /> : <ArrowUp size={19} />}
                                        </button>
                                    </div>
                                </form>

                                <p role="status" className="mt-3 text-center text-[11px] text-slate-500 dark:text-slate-400">
                                    {notice || (workspace.cargando ? "Cargando conversaciones y fuentes..."
                                        : ocupado ? "Procesando solicitud..."
                                            : "El asistente puede cometer errores. Verifica los resultados importantes.")}
                                </p>
                            </section>
                        </div>
                    ) : activeView === "history" ? (
                        <section className="mx-auto w-full max-w-4xl flex-1 overflow-y-auto p-6 sm:p-8">
                            <h1 className="text-2xl font-semibold">Historial de conversaciones</h1>
                            <p className="mt-2 text-sm text-slate-500">Recupera tus conversaciones anteriores.</p>

                            <div className="mt-6 space-y-3">
                                {conversaciones.length === 0 && <p className="text-sm text-slate-500">No hay conversaciones guardadas.</p>}

                                {conversaciones.map(conversacion => (
                                    <div key={conversacion.id}
                                        className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-[#121620]">
                                        <button type="button" disabled={ocupado} onClick={() => void abrirConversacion(conversacion.id)}
                                            className="min-w-0 flex-1 text-left">
                                            <p className="truncate text-sm font-semibold">{conversacion.titulo}</p>
                                            <p className="mt-2 text-xs text-slate-500">
                                                {new Date(conversacion.actualizada_en).toLocaleString("es-CO")} · {conversacion.cantidad_turnos} turnos
                                            </p>
                                        </button>

                                        <button type="button" disabled={ocupado} aria-label="Eliminar conversación"
                                            onClick={() => {
                                                if (window.confirm("¿Eliminar esta conversación y todos sus mensajes?")) {
                                                    void workspace.eliminarConversacion(conversacion.id);
                                                }
                                            }}
                                            className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/30">
                                            <Trash2 size={18} />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </section>
                    ) : (
                        <section className="mx-auto w-full max-w-4xl flex-1 overflow-y-auto p-6 sm:p-8">
                            <h1 className="text-2xl font-semibold">Fuentes de datos</h1>
                            <p className="mt-2 text-sm text-slate-500">Administra las bases de datos y los archivos importados.</p>

                            <div className="mt-6 space-y-3">
                                {fuentes.length === 0 && <p className="text-sm text-slate-500">No hay fuentes registradas.</p>}

                                {fuentes.map(fuente => (
                                    <div key={fuente.id}
                                        className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-[#121620]">
                                        <Database size={22} className="shrink-0 text-indigo-500" />

                                        <div className="min-w-0 flex-1">
                                            <p className="truncate text-sm font-semibold">{fuente.nombre_original}</p>
                                            <p className="mt-1 text-xs text-slate-500">
                                                {fuente.tipo === "importada" ? "Archivo importado" : "Base de datos predeterminada"} · {fuente.disponible ? "Disponible" : "No disponible"}
                                            </p>
                                        </div>

                                        {fuente.tipo === "importada" && (
                                            <button type="button" disabled={ocupado} aria-label="Eliminar fuente"
                                                onClick={() => {
                                                    if (window.confirm("¿Eliminar esta fuente de datos?")) {
                                                        void workspace.eliminarFuente(fuente.id);
                                                    }
                                                }}
                                                className="rounded-lg p-2 text-slate-400 hover:bg-red-50 hover:text-red-600 dark:hover:bg-red-950/30">
                                                <Trash2 size={18} />
                                            </button>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </section>
                    )}
                </main>
            </div>
        </div>
    );
}

export default App;