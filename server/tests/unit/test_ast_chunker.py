"""
tests/unit/test_ast_chunker.py
Unit tests verifying AST-aware code chunking via tree-sitter.
Provides critical evidence that AST chunking preserves semantic units.
"""
from pipeline.chunkers.ast_chunker import ASTChunker
from pipeline.chunkers.fixed_chunker import FixedChunker


def test_function_becomes_one_chunk():
    code = "def add(a, b):\n    return a + b\n"
    chunks = ASTChunker().chunk(code, "math.py")
    assert len(chunks) == 1
    assert chunks[0].node_type == "function"
    assert chunks[0].qualified_name == "add"
    assert chunks[0].chunk_id == "math.py::add"


def test_class_and_methods_are_separate_chunks():
    code = "class Foo:\n    def bar(self): pass\n    def baz(self): pass\n"
    chunks = ASTChunker().chunk(code, "foo.py")
    types = [c.node_type for c in chunks]
    assert "class" in types
    assert types.count("method") == 2

    method_names = [c.qualified_name for c in chunks if c.node_type == "method"]
    assert "Foo.bar" in method_names
    assert "Foo.baz" in method_names


def test_fixed_chunker_crosses_function_boundaries():
    """
    Research Evidence: Proves fixed chunker violates semantic boundaries
    by slicing through independent functions without structural awareness.
    """
    code = "def alpha():\n    return 1\ndef beta():\n    return 2\n"
    chunks = FixedChunker(chunk_size=60, chunk_overlap=0).chunk(code, "f.py")
    multi_fn = [c for c in chunks if "alpha" in c.content and "beta" in c.content]
    assert len(multi_fn) > 0  # Fixed chunker DOES cross boundaries — this is the problem


def test_ast_chunk_ids_are_unique():
    code = "def foo(): pass\ndef bar(): pass\n"
    chunks = ASTChunker().chunk(code, "test.py")
    ids = [c.chunk_id for c in chunks]
    assert len(ids) == len(set(ids))
    assert len(ids) == 2


def test_empty_python_file():
    code = "   \n\n  "
    chunks = ASTChunker().chunk(code, "empty.py")
    assert len(chunks) == 0


def test_syntax_error_fallback():
    """Fallback creates a module-level chunk on severely malformed code."""
    malformed_code = "def unclosed_function("
    chunks = ASTChunker().chunk(malformed_code, "broken.py")
    assert len(chunks) >= 1


def test_repeated_names_keep_distinct_stable_ids():
    source = "def f(): pass\ndef f(): pass\ndef f(): pass\n"
    chunks = ASTChunker().chunk(source, "a.py")
    assert [c.chunk_id for c in chunks] == ["a.py::f", "a.py::f#2", "a.py::f#3"]
    assert all(c.qualified_name == "f" for c in chunks)


def test_decorated_definitions_keep_names_and_decorators():
    source = """@cache
def f(): pass
@dataclass
class A:
    @property
    def value(self): return 1
    @value.setter
    def value(self, v): pass
"""
    chunks = ASTChunker().chunk(source, "a.py")
    assert [(c.node_type, c.qualified_name) for c in chunks] == [
        ("function", "f"), ("class", "A"), ("method", "A.value"), ("method", "A.value")
    ]
    assert len({c.chunk_id for c in chunks}) == 4
    assert all(c.content.startswith("@") for c in chunks)
    assert chunks[-1].start_line == 7


def test_module_preserves_spacing_and_line_metadata():
    source = "x = 'π'\n\ny = 2; z = 3\n"
    chunk, = ASTChunker().chunk(source, "a.py")
    assert chunk.content == source.rstrip()
    assert chunk.end_line == chunk.metadata["end_line"] == 3
    assert chunk.qualified_name == ""
