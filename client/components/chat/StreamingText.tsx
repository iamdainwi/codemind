"use client";

import { MarkdownRenderer } from "./MarkdownRenderer";

interface StreamingTextProps {
  content: string;
  isStreaming?: boolean;
}

export function StreamingText({ content, isStreaming }: StreamingTextProps) {
  return <MarkdownRenderer content={content} isStreaming={isStreaming} />;
}
