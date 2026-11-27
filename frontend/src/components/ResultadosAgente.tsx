import Grafico from "./charts/Grafico";
import type { Metadatos } from "../types/api";

interface ResultadosAgenteProps {
    metadata: Metadatos;
}

export default function ResultadosAgente({ metadata }: ResultadosAgenteProps) {
    const graficos = metadata.graficos ?? [];
    const tablas = metadata.tablas ?? [];
    const acciones = metadata.acciones ?? [];

    return (
        <div className="min-w-0 max-w-full whitespace-normal">
            {graficos.map((grafico, i) => (
                <Grafico key={i} grafico={grafico} />
            ))}

            {tablas.map((tabla, i) => {
                const columnas = tabla.columnas;
                const filas = tabla.filas;

                if (!Array.isArray(columnas) || !Array.isArray(filas)) return null;

                return (
                    <details key={i} className="my-3 rounded-xl border border-slate-200 p-3 dark:border-slate-700">
                        <summary className="cursor-pointer text-sm font-medium">
                            Resultado de consulta {i + 1} · {filas.length} filas
                        </summary>

                        <div className="mt-3 max-h-80 overflow-auto">
                            <table className="w-full border-collapse text-left text-xs">
                                <thead className="sticky top-0 bg-slate-100 dark:bg-slate-800">
                                    <tr>
                                        {columnas.map((columna, j) => (
                                            <th key={j} className="border-b border-slate-200 p-3 dark:border-slate-700">
                                                {String(columna)}
                                            </th>
                                        ))}
                                    </tr>
                                </thead>
                                <tbody>
                                    {filas.map((fila, j) => (
                                        <tr key={j} className="border-b border-slate-100 dark:border-slate-800">
                                            {Array.isArray(fila) && fila.map((valor, k) => (
                                                <td key={k} className="p-3">
                                                    {valor === null ? "NULL" : String(valor)}
                                                </td>
                                            ))}
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>

                        {tabla.truncado === true && (
                            <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">
                                El resultado está truncado.
                            </p>
                        )}
                    </details>
                );
            })}

            {acciones.length > 0 && (
                <details className="my-3 rounded-xl border border-slate-200 p-3 dark:border-slate-700">
                    <summary className="cursor-pointer text-xs font-medium text-slate-500 dark:text-slate-400">
                        {acciones.length} herramientas ejecutadas
                        {typeof metadata.tiempo_ms === "number" && (
                            <> · {(metadata.tiempo_ms / 1000).toFixed(2)} s totales</>
                        )}
                    </summary>

                    <div className="mt-3 space-y-2">
                        {acciones.map((accion, i) => (
                            <div key={i} className="rounded-lg bg-slate-100 p-3 text-xs dark:bg-slate-800/60">
                                <div className="flex items-center justify-between gap-2">
                                    <span className="font-mono font-medium">
                                        {String(accion.herramienta ?? "Herramienta")}
                                    </span>
                                    <span className={accion.estado === "ok"
                                        ? "text-emerald-600 dark:text-emerald-400"
                                        : "text-red-500"}>
                                        {accion.estado === "ok" ? "Correcto" : String(accion.estado ?? "Desconocido")}
                                    </span>
                                </div>

                                {accion.argumentos != null && (
                                    <pre className="mt-2 overflow-x-auto whitespace-pre-wrap wrap-break-word text-slate-500 dark:text-slate-400">
                                        {JSON.stringify(accion.argumentos, null, 2)}
                                    </pre>
                                )}

                                {accion.error != null && (
                                    <p className="mt-2 text-red-500">{String(accion.error)}</p>
                                )}
                            </div>
                        ))}
                    </div>
                </details>
            )}
        </div>
    );
}