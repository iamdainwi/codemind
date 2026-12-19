"""
tests/integration/test_chat_stream.py
Integration tests for RAG streaming generation pipeline.
"""
import pytest

from features.chat.service import stream_rag_response
from tests.conftest import OLLAMA_AVAILABLE


@pytest.mark.asyncio
@pytest.mark.skipif(not OLLAMA_AVAILABLE, reason="Ollama LLM service not running locally")
async def test_chat_stream_tokens():
    """
    Verifies that stream_rag_response yields valid SSE formatted chunks
    ending with data: [DONE].
    """
    repo_id = "test_repo_001"
    user_id = "test_user_001"
    query = "Explain what DataLoader does."

    tokens = []
    async for sse_chunk in stream_rag_response(query, repo_id, user_id):
        assert sse_chunk.startswith("data: ")
        assert sse_chunk.endswith("\n\n")
        tokens.append(sse_chunk)

    assert len(tokens) > 0
    assert tokens[-1] == "data: [DONE]\n\n"
    print(f"\n[RESEARCH] Chat stream completed with {len(tokens)} SSE tokens received.")


@pytest.mark.asyncio
async def test_retrieval_failure_emits_error_then_done(monkeypatch):
    def unavailable(*args, **kwargs):
        raise RuntimeError("retrieval unavailable")

    monkeypatch.setattr("features.chat.service.retrieve", unavailable)
    frames = [frame async for frame in stream_rag_response("hello", "repo", "user")]
    assert len(frames) == 2
    assert frames[0].startswith('data: {"error":')
    assert frames[1] == "data: [DONE]\n\n"


@pytest.mark.parametrize("operation", ["find_one", "update_one", "delete_one"])
def test_history_reports_database_failure(monkeypatch, operation):
    from unittest.mock import MagicMock

    from langchain_core.messages import HumanMessage
    from pymongo.errors import PyMongoError

    from features.chat import memory

    client = MagicMock()
    monkeypatch.setattr(memory.pymongo, "MongoClient", lambda *args, **kwargs: client)
    history = memory.MongoDBChatMessageHistory("local", "session", "db")
    getattr(client["db"]["chat_histories"], operation).side_effect = PyMongoError("offline")
    with pytest.raises(PyMongoError):
        if operation == "find_one":
            _ = history.messages
        elif operation == "update_one":
            history.add_message(HumanMessage(content="hello"))
        else:
            history.clear()
