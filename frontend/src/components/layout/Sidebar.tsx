import { Database, History, MessageSquare, Plus, Sparkles } from "lucide-react";
import { ThemeToggle } from "./ThemeToggle";
import type { ConversacionResumen } from "../../types/api";
export type AppView = "chat" | "history" | "sources";

interface SidebarProps {
    activeView: AppView;
    onViewChange: (view: AppView) => void;
    onNewChat: () => void;
    conversaciones: ConversacionResumen[];
    conversacionId: string | null;
    onOpenConversation: (id: string) => void;
    ocupado: boolean;
    onClose?: () => void;
}

export function Sidebar({ activeView, onViewChange, onNewChat, conversaciones, conversacionId, onOpenConversation, ocupado, onClose }: SidebarProps) {
    const cambiarVista = (view: AppView) => {
        onViewChange(view);
        onClose?.();
    };

    const claseNavegacion = (view: AppView) =>
        `flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition-colors ${
            activeView === view
                ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300"
                : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
        }`;

    return (
        <aside className="flex h-full w-72 shrink-0 flex-col border-r border-slate-200 bg-white px-4 py-5 dark:border-slate-800 dark:bg-[#10131a]">
            <div className="flex items-center gap-3 px-2">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 text-white">
                    <Sparkles size={21} />
                </div>
                <div>
                    <h1 className="font-semibold tracking-tight">Asistente IA</h1>
                    <p className="text-xs text-slate-500 dark:text-slate-400">Inteligencia y análisis</p>
                </div>
            </div>

            <button
                type="button"
                onClick={onNewChat}
                disabled={ocupado}
                className="mt-8 flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-sm font-semibold text-white transition-colors hover:bg-indigo-700"
            >
                <Plus size={18} />
                Nueva conversación
            </button>

            <nav className="mt-8 space-y-1">
                <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.15em] text-slate-400">
                    ESPACIO DE TRABAJO
                </p>

                <button type="button" onClick={() => cambiarVista("history")} className={claseNavegacion("history")}>
                    <History size={18} />
                    Historial
                </button>

                <button type="button" onClick={() => cambiarVista("sources")} className={claseNavegacion("sources")}>
                    <Database size={18} />
                    Fuentes de datos
                </button>
            </nav>

            
            <div className="mt-9 min-h-0 flex-1 overflow-y-auto">
                <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.15em] text-slate-400">
                    CONVERSACIONES RECIENTES
                </p>

                {conversaciones.length === 0 ? (
                    <div className="rounded-xl border border-dashed border-slate-200 px-3 py-5 text-center dark:border-slate-700">
                        <MessageSquare className="mx-auto text-slate-400" size={20} />
                        <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
                            Tus conversaciones aparecerán aquí.
                        </p>
                    </div>
                ) : (
                    <div className="space-y-1">
                        {conversaciones.map(conversacion => (
                            <button key={conversacion.id} type="button" disabled={ocupado}
                                onClick={() => onOpenConversation(conversacion.id)}
                                title={conversacion.titulo}
                                className={`flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-left text-sm disabled:opacity-50 ${
                                    conversacionId === conversacion.id && activeView === "chat"
                                        ? "bg-indigo-50 text-indigo-700 dark:bg-indigo-500/10 dark:text-indigo-300"
                                        : "hover:bg-slate-100 dark:hover:bg-slate-800"
                                }`}>
                                <MessageSquare size={15} className="shrink-0" />
                                <span className="truncate">{conversacion.titulo}</span>
                            </button>
                        ))}
                    </div>
                )}
            </div>


            <div className="border-t border-slate-200 pt-4 dark:border-slate-800">
                <ThemeToggle />
                <div className="mt-3 flex items-center gap-3 rounded-xl bg-slate-50 p-3 dark:bg-slate-800/50">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-100 text-indigo-700 dark:bg-indigo-500/20 dark:text-indigo-300">
                        <Database size={17} />
                    </div>
                    <div>
                        <p className="text-xs font-medium">Fuentes de datos</p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400">
                            Análisis conectado
                        </p>
                    </div>
                </div>
            </div>
        </aside>
    );
}