"use client";

import React, { createContext, useContext, useState, isValidElement, memo } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import rehypeHighlight from "rehype-highlight";
import "highlight.js/styles/tokyo-night-dark.css";
import { Check, Copy, Terminal } from "lucide-react";

const InPreContext = createContext(false);

function extractTextContent(node: React.ReactNode): string {
  if (node === null || node === undefined || typeof node === "boolean") {
    return "";
  }
  if (typeof node === "string" || typeof node === "number") {
    return String(node);
  }
  if (Array.isArray(node)) {
    return node.map(extractTextContent).join("");
  }
  if (isValidElement<{ children?: React.ReactNode }>(node)) {
    return extractTextContent(node.props.children);
  }
  return "";
}

function extractLanguage(node: React.ReactNode): string | undefined {
  if (!isValidElement<{ className?: string }>(node)) {
    return undefined;
  }
  const className = node.props.className;
  if (!className) return undefined;
  const match = /language-([a-zA-Z0-9_+-]+)/.exec(className);
  return match?.[1];
}

function CodeBlock({
  children,
  lang,
  rawCode,
}: {
  children: React.ReactNode;
  lang?: string;
  rawCode: string;
}) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(rawCode);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard API unavailable (e.g. insecure context)
    }
  };

  return (
    <div className="my-2.5 rounded-xl border border-border/80 bg-zinc-950/90 overflow-hidden font-mono text-xs shadow-xs">
      <div className="flex items-center justify-between px-3 py-1.5 border-b border-border/60 bg-zinc-900/70 text-muted-foreground">
        <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-zinc-300">
          <Terminal className="size-3 text-violet-400" />
          <span>{lang || "code"}</span>
        </span>
        <button
          type="button"
          onClick={handleCopy}
          aria-label="Copy code to clipboard"
          className="flex items-center gap-1 hover:text-foreground transition-colors text-[10px] cursor-pointer"
        >
          {copied ? (
            <Check className="size-3 text-emerald-400" />
          ) : (
            <Copy className="size-3" />
          )}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>
      </div>
      <pre className="p-3.5 overflow-x-auto text-zinc-100 leading-relaxed text-xs font-mono">
        {children}
      </pre>
    </div>
  );
}

function CodeNode({
  className,
  children,
}: {
  className?: string;
  children?: React.ReactNode;
}) {
  const inPre = useContext(InPreContext);

  if (inPre) {
    return <code className={className}>{children}</code>;
  }

  return (
    <code className="px-1.5 py-0.5 mx-0.5 rounded-md font-mono text-[12px] bg-violet-500/10 text-violet-300 border border-violet-500/20 break-words">
      {children}
    </code>
  );
}

const markdownComponents: Components = {
  h1: ({ children }) => (
    <h1 className="text-base font-semibold font-heading text-foreground mt-4 mb-2 first:mt-0 border-b border-border/60 pb-1">
      {children}
    </h1>
  ),
  h2: ({ children }) => (
    <h2 className="text-[15px] font-semibold font-heading text-foreground mt-3.5 mb-1.5 first:mt-0">
      {children}
    </h2>
  ),
  h3: ({ children }) => (
    <h3 className="text-sm font-semibold font-heading text-foreground mt-3 mb-1 first:mt-0">
      {children}
    </h3>
  ),
  h4: ({ children }) => (
    <h4 className="text-xs font-semibold uppercase tracking-wide text-foreground/90 mt-2.5 mb-1 first:mt-0">
      {children}
    </h4>
  ),
  p: ({ children }) => (
    <p className="leading-relaxed text-foreground/95 mb-2.5 last:mb-0">{children}</p>
  ),
  ul: ({ children }) => (
    <ul className="list-disc pl-5 space-y-1 my-2 marker:text-violet-400 [&_li>p]:mb-1">
      {children}
    </ul>
  ),
  ol: ({ children }) => (
    <ol className="list-decimal pl-5 space-y-1 my-2 marker:text-violet-400 marker:font-mono marker:text-xs [&_li>p]:mb-1">
      {children}
    </ol>
  ),
  li: ({ children }) => <li className="leading-relaxed pl-0.5">{children}</li>,
  blockquote: ({ children }) => (
    <blockquote className="my-2.5 border-l-2 border-violet-500/70 bg-violet-500/5 pl-3.5 pr-3 py-1.5 rounded-r-lg text-muted-foreground italic">
      {children}
    </blockquote>
  ),
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-cyan-400 hover:text-cyan-300 underline decoration-cyan-400/40 underline-offset-2 transition-colors break-all"
    >
      {children}
    </a>
  ),
  hr: () => <hr className="my-4 border-border/70" />,
  strong: ({ children }) => (
    <strong className="font-semibold text-foreground">{children}</strong>
  ),
  em: ({ children }) => <em className="italic text-foreground/90">{children}</em>,
  del: ({ children }) => (
    <del className="line-through text-muted-foreground">{children}</del>
  ),
  table: ({ children }) => (
    <div className="my-3 w-full overflow-x-auto rounded-xl border border-border/80 bg-zinc-950/40">
      <table className="w-full border-collapse text-left text-xs">{children}</table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="bg-muted/40 border-b border-border/80">{children}</thead>
  ),
  tbody: ({ children }) => <tbody>{children}</tbody>,
  tr: ({ children }) => (
    <tr className="border-b border-border/50 last:border-b-0 hover:bg-muted/20 transition-colors">
      {children}
    </tr>
  ),
  th: ({ children }) => (
    <th className="px-3 py-2 font-semibold text-foreground whitespace-nowrap">
      {children}
    </th>
  ),
  td: ({ children }) => (
    <td className="px-3 py-2 text-foreground/90 align-top">{children}</td>
  ),
  input: ({ type, checked, ...props }) => {
    if (type === "checkbox") {
      return (
        <input
          type="checkbox"
          checked={Boolean(checked)}
          readOnly
          className="mr-2 accent-violet-500 align-middle rounded"
          {...props}
        />
      );
    }
    return <input type={type} {...props} />;
  },
  pre: ({ children }) => {
    const lang = extractLanguage(children);
    const rawCode = extractTextContent(children).replace(/\n$/, "");
    return (
      <InPreContext.Provider value={true}>
        <CodeBlock lang={lang} rawCode={rawCode}>
          {children}
        </CodeBlock>
      </InPreContext.Provider>
    );
  },
  code: ({ className, children }) => (
    <CodeNode className={className}>{children}</CodeNode>
  ),
};

interface MarkdownRendererProps {
  content: string;
  isStreaming?: boolean;
}

export const MarkdownRenderer = memo(function MarkdownRenderer({
  content,
  isStreaming,
}: MarkdownRendererProps) {
  if (!content && isStreaming) {
    return (
      <div className="flex items-center gap-2 text-xs text-muted-foreground py-0.5">
        <span className="inline-block size-2 rounded-full bg-violet-400 animate-pulse" />
        <span className="font-mono">Thinking…</span>
      </div>
    );
  }

  return (
    <div className="markdown-body text-sm leading-relaxed text-foreground break-words">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={markdownComponents}
      >
        {content}
      </ReactMarkdown>
      {isStreaming && (
        <span
          className="inline-block size-2 rounded-full bg-violet-400 animate-pulse ml-1 mt-1 align-middle"
          aria-hidden="true"
        />
      )}
    </div>
  );
});
