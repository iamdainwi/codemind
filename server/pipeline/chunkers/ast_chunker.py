"""
pipeline/chunkers/ast_chunker.py

THE RESEARCH CONTRIBUTION — AST-aware Python code chunker.

Uses tree-sitter to parse Python source into an Abstract Syntax Tree,
then extracts top-level functions, classes, and methods as individual chunks.

Key principle: semantic boundaries are never crossed.
A function definition is always one complete chunk.
A class body is one chunk; each method within it is also a separate chunk.

This is the strategy being validated against fixed-window chunking.
"""
import logging
from collections import Counter

import tree_sitter_python as tspython
from tree_sitter import Language, Node, Parser

from pipeline.chunkers.base import BaseChunker, Chunk

logger = logging.getLogger(__name__)

# Build the Python language once at module import
_PY_LANGUAGE = Language(tspython.language())
_PARSER: Parser | None = None


def _get_parser() -> Parser:
    global _PARSER
    if _PARSER is None:
        _PARSER = Parser(_PY_LANGUAGE)
    return _PARSER


class ASTChunker(BaseChunker):
    """
    AST-aware chunker for Python source code.

    Extraction strategy:
    1. Parse the file into an AST with tree-sitter.
    2. Walk the top-level nodes of the module.
    3. For each function_definition -> one chunk (node_type="function").
    4. For each class_definition -> one chunk for the class body (node_type="class"),
       plus one chunk per method_definition (node_type="method").
    5. Everything else (imports, module-level statements) -> one "module" chunk
       per contiguous block (node_type="module").
    6. Fallback: if parsing fails, the entire file is a single "module" chunk.
    """

    def chunk(self, source_code: str, file_path: str) -> list[Chunk]:
        """
        Parse source_code and return semantically meaningful chunks.
        Deterministic — same input always produces same output.
        """
        if not source_code.strip():
            return []

        chunks: list[Chunk] = []

        try:
            parser = _get_parser()
            source = source_code.encode("utf-8")
            tree = parser.parse(source)
            root = tree.root_node

            if root.has_error:
                logger.warning(
                    "AST parse errors in %s — falling back to module chunk.", file_path
                )
                return self._fallback_chunk(source_code, file_path)

            module_start = None
            for node in root.children:
                definition = self._definition(node)
                if definition.type not in ("function_definition", "class_definition"):
                    if module_start is None:
                        module_start = node
                    module_end = node
                    continue

                if module_start is not None:
                    chunks.append(self._node_to_chunk(
                        module_start, source, file_path, "module", len(chunks), end=module_end
                    ))
                    module_start = None

                kind = "class" if definition.type == "class_definition" else "function"
                chunk = self._node_to_chunk(node, source, file_path, kind, len(chunks))
                chunks.append(chunk)
                if kind == "class":
                    body = definition.child_by_field_name("body")
                    for method in body.named_children:
                        if self._definition(method).type == "function_definition":
                            chunks.append(self._node_to_chunk(
                                method, source, file_path, "method", len(chunks),
                                class_name=chunk.qualified_name,
                            ))

            if module_start is not None:
                chunks.append(self._node_to_chunk(
                    module_start, source, file_path, "module", len(chunks), end=module_end
                ))

        except Exception:
            logger.exception("AST chunking failed for %s. Using fallback.", file_path)
            return self._fallback_chunk(source_code, file_path)

        if not chunks:
            return self._fallback_chunk(source_code, file_path)

        # Keep existing IDs for first occurrences, including overloaded methods.
        occurrences = Counter()
        for chunk in chunks:
            occurrences[chunk.chunk_id] += 1
            count = occurrences[chunk.chunk_id]
            if count > 1:
                chunk.chunk_id += f"#{count}"

        return chunks

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _node_to_chunk(
        self,
        node: Node,
        source: bytes,
        file_path: str,
        node_type: str,
        index: int,
        class_name: str | None = None,
        end: Node | None = None,
    ) -> Chunk:
        end = end or node
        identifier = self._definition(node).child_by_field_name("name") if node_type != "module" else None
        name = identifier.text.decode("utf-8") if identifier else ""
        start_line = node.start_point[0] + 1
        end_line = end.end_point[0] + 1
        content = source[node.start_byte:end.end_byte].decode("utf-8")

        # Build chunk_id following the project convention
        if class_name and node_type == "method":
            chunk_id = f"{file_path}::{class_name}.{name}"
        elif name:
            chunk_id = f"{file_path}::{name}"
        else:
            chunk_id = f"{file_path}::{node_type}_{index}"

        metadata: dict = {
            "file_path": file_path,
            "node_type": node_type,
            "start_line": start_line,
            "end_line": end_line,
        }
        if name:
            metadata["name"] = name
        if class_name:
            metadata["class_name"] = class_name

        return Chunk(
            content=content,
            file_path=file_path,
            chunk_id=chunk_id,
            start_line=start_line,
            end_line=end_line,
            node_type=node_type,
            metadata=metadata,
        )

    @staticmethod
    def _definition(node: Node) -> Node:
        """Inspect the wrapped definition while keeping decorators in the source span."""
        if node.type == "decorated_definition":
            return node.child_by_field_name("definition") or node
        return node

    def _fallback_chunk(self, source_code: str, file_path: str) -> list[Chunk]:
        """Return the entire file as a single module chunk."""
        line_count = source_code.count("\n") + int(not source_code.endswith("\n"))
        return [
            Chunk(
                content=source_code,
                file_path=file_path,
                chunk_id=f"{file_path}::module_0",
                start_line=1,
                end_line=line_count,
                node_type="module",
                metadata={"file_path": file_path, "node_type": "module",
                          "start_line": 1, "end_line": line_count},
            )
        ]
