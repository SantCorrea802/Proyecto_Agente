import type { ReactNode } from "react";
import {
    ResponsiveContainer, BarChart, Bar, LineChart, Line,
    PieChart, Pie, ScatterChart, Scatter, CartesianGrid,
    XAxis, YAxis, Tooltip, Legend
} from "recharts";
import { useTheme } from "../../hooks/useTheme";

interface GraficoProps {
    grafico: Record<string, unknown>;
}

const PALETA = [
    "#6366f1", "#14b8a6", "#f59e0b", "#ec4899",
    "#3b82f6", "#8b5cf6", "#84cc16", "#ef4444"
];

const formato = new Intl.NumberFormat("es-CO", { maximumSignificantDigits: 8 });

function esNumero(valor: unknown): valor is number {
    return typeof valor === "number" && Number.isFinite(valor);
}

function esNumeros(valor: unknown): valor is number[] {
    return Array.isArray(valor) && valor.length > 0 && valor.every(esNumero);
}

function esEtiquetas(valor: unknown): valor is (string | number)[] {
    return Array.isArray(valor) && valor.length > 0
        && valor.every(v => typeof v === "string" || esNumero(v));
}

function esPunto(valor: unknown): valor is { x: number; y: number } {
    return typeof valor === "object" && valor !== null
        && "x" in valor && "y" in valor
        && esNumero(valor.x) && esNumero(valor.y);
}

export default function Grafico({ grafico }: GraficoProps) {
    const { theme } = useTheme();
    const oscuro = theme === "dark";

    const colorTexto = oscuro ? "#cbd5e1" : "#475569";
    const colorBorde = oscuro ? "#334155" : "#e2e8f0";
    const colorFondo = oscuro ? "#151923" : "#ffffff";

    const tipo = grafico.tipo;
    const titulo = String(grafico.titulo ?? "Visualización");
    const ejeX = String(grafico.eje_x ?? "");
    const ejeY = String(grafico.eje_y ?? "");
    const etiquetas = grafico.etiquetas;
    const valores = grafico.valores;

    const tooltipStyle = {
        backgroundColor: colorFondo,
        borderColor: colorBorde,
        color: colorTexto,
        borderRadius: 8,
        fontSize: 12
    };

    const tick = { fill: colorTexto, fontSize: 11 };

    let contenido: ReactNode = null;

    if ((tipo === "bar" || tipo === "line" || tipo === "pie")
        && esEtiquetas(etiquetas) && esNumeros(valores)
        && etiquetas.length === valores.length) {

        const datos = etiquetas.map((etiqueta, i) => ({
            etiqueta: String(etiqueta),
            valor: valores[i],
            fill: tipo === "pie" ? PALETA[i % PALETA.length] : PALETA[0]
        }));

        if (tipo === "bar") {
            contenido = (
                <BarChart data={datos}>
                    <CartesianGrid stroke={colorBorde} strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="etiqueta" tick={tick} />
                    <YAxis tick={tick} tickFormatter={v => formato.format(v)} />
                    <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colorTexto }} />
                    <Bar dataKey="valor" name={ejeY || "Valor"} fill={PALETA[0]}
                        radius={[5, 5, 0, 0]} isAnimationActive={false} />
                </BarChart>
            );
        } else if (tipo === "line") {
            contenido = (
                <LineChart data={datos}>
                    <CartesianGrid stroke={colorBorde} strokeDasharray="3 3" />
                    <XAxis dataKey="etiqueta" tick={tick} />
                    <YAxis tick={tick} tickFormatter={v => formato.format(v)} />
                    <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colorTexto }} />
                    <Line type="linear" dataKey="valor" name={ejeY || "Valor"}
                        stroke={PALETA[0]} strokeWidth={2.5} isAnimationActive={false} />
                </LineChart>
            );
        } else if (valores.every(v => v >= 0) && valores.some(v => v > 0)) {
            contenido = (
                <PieChart>
                    <Pie data={datos} dataKey="valor" nameKey="etiqueta"
                        outerRadius="75%" isAnimationActive={false} />
                    <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colorTexto }} />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
            );
        }

    } else if (tipo === "scatter") {
        const puntos = grafico.puntos;

        if (Array.isArray(puntos) && puntos.length > 0 && puntos.every(esPunto)) {
            contenido = (
                <ScatterChart>
                    <CartesianGrid stroke={colorBorde} strokeDasharray="3 3" />
                    <XAxis type="number" dataKey="x" name={ejeX || "X"}
                        tick={tick} domain={["auto", "auto"]} />
                    <YAxis type="number" dataKey="y" name={ejeY || "Y"}
                        tick={tick} domain={["auto", "auto"]} />
                    <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colorTexto }} />
                    <Scatter data={puntos} fill={PALETA[0]} isAnimationActive={false} />
                </ScatterChart>
            );
        }

    } else if (tipo === "histogram") {
        const bordes = grafico.bordes;
        const frecuencias = grafico.frecuencias;

        if (esNumeros(bordes) && esNumeros(frecuencias)
            && bordes.length === frecuencias.length + 1) {

            const datos = frecuencias.map((frecuencia, i) => ({
                intervalo: `[${formato.format(bordes[i])}, ${formato.format(bordes[i + 1])}${i === frecuencias.length - 1 ? "]" : ")"}`,
                frecuencia
            }));

            contenido = (
                <BarChart data={datos} barCategoryGap={0}>
                    <CartesianGrid stroke={colorBorde} strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="intervalo" tick={tick} />
                    <YAxis tick={tick} allowDecimals={false} />
                    <Tooltip contentStyle={tooltipStyle} itemStyle={{ color: colorTexto }} />
                    <Bar dataKey="frecuencia" name="Frecuencia" fill={PALETA[0]}
                        stroke={colorFondo} isAnimationActive={false} />
                </BarChart>
            );
        }
    }

    if (tipo === "confusion_matrix") {
        const matriz = grafico.matriz;

        if (esEtiquetas(etiquetas) && Array.isArray(matriz)
            && matriz.length === etiquetas.length
            && matriz.every(fila => esNumeros(fila) && fila.length === etiquetas.length)) {

            const maximo = Math.max(1, ...matriz.flat());

            return (
                <figure aria-label={titulo} className="my-4 overflow-hidden rounded-xl border border-slate-200 p-4 dark:border-slate-700">
                    <figcaption className="mb-4 text-center font-semibold">{titulo}</figcaption>
                    <p className="mb-3 text-center text-xs text-slate-500 dark:text-slate-400">
                        Filas: clases reales · Columnas: clases predichas
                    </p>

                    <div className="overflow-x-auto">
                        <table className="mx-auto border-separate border-spacing-1 text-center text-xs">
                            <thead>
                                <tr>
                                    <th scope="col" />
                                    {etiquetas.map((etiqueta, i) => (
                                        <th key={i} scope="col" className="p-2">{etiqueta}</th>
                                    ))}
                                </tr>
                            </thead>
                            <tbody>
                                {matriz.map((fila, i) => (
                                    <tr key={i}>
                                        <th scope="row" className="p-2">{etiquetas[i]}</th>
                                        {fila.map((valor: number, j: number) => {
                                            const intensidad = valor / maximo;

                                            return (
                                                <td key={j} className="min-w-12 rounded p-3 font-semibold"
                                                    style={{
                                                        backgroundColor: `rgba(99, 102, 241, ${0.1 + intensidad * 0.9})`,
                                                        color: intensidad > 0.6 ? "#ffffff" : colorTexto
                                                    }}>
                                                    {valor}
                                                </td>
                                            );
                                        })}
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </figure>
            );
        }
    }

    if (!contenido) {
        return (
            <p className="my-3 text-xs text-amber-600 dark:text-amber-400">
                No fue posible visualizar el gráfico: {titulo}
            </p>
        );
    }

    return (
        <figure aria-label={titulo} className="my-4 min-w-0 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-700 dark:bg-[#121620]">
            <figcaption className="mb-4 text-center text-sm font-semibold">{titulo}</figcaption>

            <ResponsiveContainer width="100%" height={300} minWidth={0}>
                {contenido}
            </ResponsiveContainer>

            {tipo !== "pie" && (
                <div className="mt-3 flex flex-wrap justify-center gap-x-5 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
                    {ejeX && <span>Eje X: {ejeX}</span>}
                    {ejeY && <span>Eje Y: {ejeY}</span>}
                </div>
            )}
        </figure>
    );
}