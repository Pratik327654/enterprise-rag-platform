

import pytest

from app.mcp import tools


class FakeRetriever:
    def __init__(self):
        self.last_where = None

    def retrieve(self, query, top_k, where=None):
        self.last_where = where

        return [
            {
                "text": "Annual leave allowance is 20 days.",
                "metadata": {"source": "employee_policy.pdf"},
                "distance": 0.25,
            }
        ]


class FakeReranker:
    def rerank(self, query, retrieved_chunks, top_n):
        return [
            {
                **retrieved_chunks[0],
                "rerank_score": 0.95,
                "rerank_rank": 1,
            }
        ][:top_n]


class FakeVectorStore:
    def __init__(self):
        self.last_where = None

    def count(self, where=None):
        self.last_where = where
        return 5


class FakePipeline:
    def __init__(self):
        self.retriever = FakeRetriever()
        self.reranker = FakeReranker()
        self.vector_store = FakeVectorStore()
        self.last_owner_id = None
        self.last_is_admin = None

    def ask(
        self,
        query,
        top_k,
        top_n,
        owner_id=None,
        is_admin=False,
    ):
        self.last_owner_id = owner_id
        self.last_is_admin = is_admin

        return {
            "answer": "Annual leave is 20 days.",
            "sources": [{"source": "employee_policy.pdf"}],
            "model": "llama3.2:1b",
        }


@pytest.fixture
def fake_pipeline(monkeypatch):
    pipeline = FakePipeline()

    monkeypatch.setattr(
        tools,
        "_rag_pipeline",
        pipeline,
    )

    monkeypatch.setattr(
        tools,
        "get_mcp_service_user_id",
        lambda: 1,
    )

    return pipeline


def test_ask_knowledge_base(fake_pipeline):
    result = tools.ask_knowledge_base(
        "How many annual leave days?"
    )

    assert result["answer"] == "Annual leave is 20 days."
    assert result["model"] == "llama3.2:1b"
    assert fake_pipeline.last_owner_id == 1
    assert fake_pipeline.last_is_admin is False


def test_search_company_documents(fake_pipeline):
    result = tools.search_company_documents(
        "Annual leave",
        top_k=5,
        top_n=3,
    )

    assert len(result) == 1
    assert result[0]["rerank_score"] == 0.95
    assert result[0]["rerank_rank"] == 1
    assert fake_pipeline.retriever.last_where == {"owner_id": 1}


def test_get_document_count(fake_pipeline):
    result = tools.get_document_count()

    assert result["total_chunks"] == 5
    assert fake_pipeline.vector_store.last_where == {"owner_id": 1}


def test_empty_query():
    with pytest.raises(ValueError):
        tools.ask_knowledge_base("   ")


def test_invalid_top_k():
    with pytest.raises(ValueError):
        tools.search_company_documents(
            "Annual leave",
            top_k=0,
        )


def test_top_n_greater_than_top_k():
    with pytest.raises(ValueError):
        tools.ask_knowledge_base(
            "Annual leave",
            top_k=2,
            top_n=3,
        )



class FakeUser:
    def __init__(self, user_id, role="user", is_active=True):
        self.id = user_id
        self.role = role
        self.is_active = is_active


class FakeDB:
    def __init__(self, user):
        self.user = user

    def get(self, model, user_id):
        return self.user

    def close(self):
        pass


def test_invalid_mcp_service_user_id(monkeypatch):
    monkeypatch.setattr(
        tools.settings,
        "MCP_SERVICE_USER_ID",
        0,
    )

    with pytest.raises(ValueError, match="valid MCP service user ID"):
        tools.get_mcp_service_user_id()


def test_inactive_mcp_service_user(monkeypatch):
    monkeypatch.setattr(
        tools.settings,
        "MCP_SERVICE_USER_ID",
        1,
    )

    monkeypatch.setattr(
        tools,
        "SessionLocal",
        lambda: FakeDB(FakeUser(1, is_active=False)),
    )

    with pytest.raises(ValueError, match="missing or inactive"):
        tools.get_mcp_service_user_id()


def test_admin_cannot_be_mcp_service_user(monkeypatch):
    monkeypatch.setattr(
        tools.settings,
        "MCP_SERVICE_USER_ID",
        2,
    )

    monkeypatch.setattr(
        tools,
        "SessionLocal",
        lambda: FakeDB(FakeUser(2, role="admin")),
    )

    with pytest.raises(ValueError, match="must not be an admin"):
        tools.get_mcp_service_user_id()
