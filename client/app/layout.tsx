import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

// Fonts are bundled so builds do not depend on reaching Google Fonts.
const sansFont = localFont({
  src: "./fonts/plus-jakarta-sans-latin-wght-normal.woff2",
  variable: "--font-sans",
  display: "swap",
  weight: "200 800",
});

const headingFont = localFont({
  src: "./fonts/space-grotesk-latin-wght-normal.woff2",
  variable: "--font-heading",
  display: "swap",
  weight: "300 700",
});

const monoFont = localFont({
  src: "./fonts/jetbrains-mono-latin-wght-normal.woff2",
  variable: "--font-mono",
  display: "swap",
  weight: "100 800",
});

export const metadata: Metadata = {
  title: "CodeMind — AST-Aware Codebase Q&A",
  description:
    "Locally-deployed RAG framework for codebase question answering using AST-aware chunking.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${sansFont.variable} ${headingFont.variable} ${monoFont.variable} dark h-full antialiased`}
    >
      <body className="min-h-full flex flex-col bg-background text-foreground font-sans">
        {children}
      </body>
    </html>
  );
}
