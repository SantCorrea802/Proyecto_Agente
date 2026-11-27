import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import rehypeHighlight from "rehype-highlight";

import "katex/dist/katex.min.css";

interface MessageContentProps {
    content: string;
}

const components: Components = {
    h1: ({ children }) => (
        <h1 className="mb-4 mt-6 text-2xl font-bold">{children}</h1>
    ),
    h2: ({ children }) => (
        <h2 className="mb-3 mt-5 text-xl font-semibold">{children}</h2>
    ),
    h3: ({ children }) => (
        <h3 className="mb-2 mt-4 text-lg font-semibold">{children}</h3>
    ),
    p: ({ children }) => (
        <p className="my-3 leading-7">{children}</p>
    ),
    ul: ({ children }) => (
        <ul className="my-3 list-disc space-y-1 pl-6">{children}</ul>
    ),
    ol: ({ children }) => (
        <ol className="my-3 list-decimal space-y-1 pl-6">{children}</ol>
    ),
    li: ({ children }) => <li className="pl-1">{children}</li>,
    blockquote: ({ children }) => (
        <blockquote className="my-4 border-l-4 border-indigo-500 pl-4 italic text-slate-500 dark:text-slate-400">
            {children}
        </blockquote>
    ),
    a: ({ href, children }) => (
        <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="text-indigo-600 underline decoration-indigo-400 underline-offset-2 hover:text-indigo-500 dark:text-indigo-400"
        >
            {children}
        </a>
    ),
    pre: ({ children }) => (
        <pre className="my-4 max-w-full overflow-x-auto rounded-xl border border-slate-700 bg-slate-950 p-4 text-sm leading-6 text-slate-100">
            {children}
        </pre>
    ),
    code: ({ className, children }) => (
        <code
            className={
                className
                    ? `${className} font-mono`
                    : "rounded bg-slate-200 px-1.5 py-0.5 font-mono text-sm text-slate-800 dark:bg-slate-800 dark:text-slate-200"
            }
        >
            {children}
        </code>
    ),
    table: ({ children }) => (
        <div className="my-4 max-w-full overflow-x-auto rounded-lg border border-slate-200 dark:border-slate-700">
            <table className="w-full border-collapse text-sm">
                {children}
            </table>
        </div>
    ),
    thead: ({ children }) => (
        <thead className="bg-slate-100 dark:bg-slate-800">{children}</thead>
    ),
    th: ({ children }) => (
        <th className="border-b border-slate-200 px-4 py-3 text-left font-semibold dark:border-slate-700">
            {children}
        </th>
    ),
    td: ({ children }) => (
        <td className="border-t border-slate-200 px-4 py-3 dark:border-slate-700">
            {children}
        </td>
    ),
    hr: () => <hr className="my-6 border-slate-200 dark:border-slate-700" />,
};

export default function MessageContent({ content }: MessageContentProps) {
    return (
        <div className="message-markdown min-w-0 max-w-full break-words text-sm text-slate-800 dark:text-slate-200">
            <ReactMarkdown
                remarkPlugins={[remarkGfm, remarkMath]}
                rehypePlugins={[rehypeKatex, rehypeHighlight]}
                components={components}
                skipHtml
            >
                {content}
            </ReactMarkdown>
        </div>
    );
}