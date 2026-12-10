
import pytest

from fastapi.testclient import TestClient

from app.api import main
from app.api.routes import get_rag_pipeline
from types import SimpleNamespace
from app.security.dependencies import get_current_user


class FakeVectorStore:
    def count(self, where=None):
        return 5


class FakeRAGPipeline:
    def __init__(self):
        self.vector_store = FakeVectorStore()
        self.last_owner_id = None
        self.last_is_admin = None

    def ingest_document(self, file_path,owner_id=None):
        return {
            "source": file_path,
            "documents_processed": 2,
            "chunks_created": 5,
            "chunks_stored": 5,
            "status": "success",
        }

    def ask(
        self,
        query,
        top_k=5,
        top_n=3,
        where=None,
        owner_id=None,
        is_admin=False,

    ):

        self.last_owner_id = owner_id
        self.last_is_admin = is_admin

        return {
            "answer": "Employees receive 20 days of annual leave. [S1]",
            "sources": [
                {
                    "source_id": "S1",
                    "source": "employee_policy_sample.pdf",
                    "page_number": 1,
                    "chunk_id": "chunk-001",
                }
            ],
            "model": "fake-model",
        }


@pytest.fixture
def client_factory(monkeypatch, tmp_path):
    def make_client(user_id=1, role="user"):
        fake_pipeline = FakeRAGPipeline()

        monkeypatch.setattr(
            main,
            "RAGPipeline",
            lambda: fake_pipeline,
        )

        monkeypatch.setattr(
            "app.api.routes.UPLOAD_DIR",
            tmp_path,
        )

        monkeypatch.setitem(
            main.app.dependency_overrides,
            get_current_user,
            lambda: SimpleNamespace(
                id=user_id,
                username=f"test_user_{user_id}",
                role=role,
                is_active=True,
            ),
        )

        main.app.state.test_pipeline = fake_pipeline
        main.app.state.rag_pipeline = fake_pipeline

        return TestClient(main.app), fake_pipeline

    return make_client


@pytest.fixture
def client(client_factory):
    test_client, _ = client_factory()
    return test_client

def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_document_count_endpoint(client):
    response = client.get("/documents/count")

    assert response.status_code == 200
    assert response.json()["total_chunks"] == 5


def test_query_endpoint(client):
    response = client.post(
        "/query",
        json={
            "question": "How many annual leave days?",
            "top_k": 5,
            "top_n": 3,
        },
    )

    assert response.status_code == 200
    assert "20 days" in response.json()["answer"]
    assert response.json()["sources"][0]["source_id"] == "S1"
    assert client.app.state.test_pipeline.last_owner_id == 1
    assert client.app.state.test_pipeline.last_is_admin is False


def test_admin_query_endpoint(client_factory):
    client, fake_pipeline = client_factory(
        user_id=99,
        role="admin",
    )

    response = client.post(
        "/query",
        json={
            "question": "How many annual leave days?",
            "top_k": 5,
            "top_n": 3,
        },
    )

    assert response.status_code == 200
    assert fake_pipeline.last_owner_id == 99
    assert fake_pipeline.last_is_admin is True

    client.close()


def test_query_endpoint_uses_defaults(client):
    response = client.post(
        "/query",
        json={
            "question": "How many annual leave days?"
        },
    )

    assert response.status_code == 200


def test_query_endpoint_rejects_empty_question(client):
    response = client.post(
        "/query",
        json={"question": ""},
    )

    assert response.status_code == 422


def test_query_endpoint_rejects_invalid_top_k(client):
    response = client.post(
        "/query",
        json={
            "question": "Test question?",
            "top_k": 0,
        },
    )

    assert response.status_code == 422


def test_upload_endpoint(client):
    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.txt",
                b"Employees receive 20 days of annual leave.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 201
    assert response.json()["status"] == "success"
    assert response.json()["chunks_stored"] == 5


def test_upload_rejects_unsupported_extension(client):
    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "sample.exe",
                b"invalid content",
                "application/octet-stream",
            )
        },
    )

    assert response.status_code == 400


def test_upload_rejects_empty_file(client):
    response = client.post(
        "/documents/upload",
        files={
            "file": (
                "empty.txt",
                b"",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400


def test_metrics_endpoint(client):
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "rag_api_requests_total" in response.text
