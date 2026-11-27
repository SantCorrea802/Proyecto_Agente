import { Moon, Sun } from "lucide-react";
import { useTheme } from "../../hooks/useTheme";

interface ThemeToggleProps {
    compact?: boolean;
}

export function ThemeToggle({ compact = false }: ThemeToggleProps) {
    const { theme, toggleTheme } = useTheme();
    const oscuro = theme === "dark";
    const etiqueta = oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro";
    const Icono = oscuro ? Sun : Moon;

    return (
        <button
            type="button"
            onClick={toggleTheme}
            aria-label={etiqueta}
            title={etiqueta}
            className={`flex items-center gap-3 rounded-xl text-sm transition-colors ${
                compact
                    ? "h-10 w-10 justify-center hover:bg-slate-100 dark:hover:bg-slate-800"
                    : "w-full justify-between px-3 py-3 hover:bg-slate-100 dark:hover:bg-slate-800"
            }`}
        >
            <span className="flex items-center gap-3">
                <Icono size={18} />
                {!compact && <span>{oscuro ? "Modo claro" : "Modo oscuro"}</span>}
            </span>
            {!compact && (
                <span className="text-xs text-slate-400">
                    {oscuro ? "Oscuro" : "Claro"}
                </span>
            )}
        </button>
    );
}