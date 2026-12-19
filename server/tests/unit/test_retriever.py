from unittest.mock import Mock

from pipeline import retriever


def test_empty_collection_skips_embedding_and_query(monkeypatch):
    collection = Mock()
    collection.count.return_value = 0
    embeddings = Mock()
    monkeypatch.setattr(retriever, "get_collection", lambda *_: collection)
    monkeypatch.setattr(retriever, "get_embeddings", embeddings)
    assert retriever.retrieve("question", "repo", "ast") == []
    embeddings.assert_not_called()
    collection.query.assert_not_called()
