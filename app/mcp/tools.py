

import logging

from app.core.config import settings
from app.pipeline.rag_pipeline import RAGPipeline
from app.security.database import SessionLocal
from app.security.models import User

logger = logging.getLogger(__name__)

_rag_pipeline = None


def get_mcp_service_user_id() -> int:
    """Validate and return the configured MCP service user's ID."""

    service_user_id = settings.MCP_SERVICE_USER_ID

    if (
        not isinstance(service_user_id, int)
        or isinstance(service_user_id, bool)
        or service_user_id <= 0
    ):
        raise ValueError("A valid MCP service user ID is required.")

    db = SessionLocal()

    try:
        service_user = db.get(User, service_user_id)

        if service_user is None or not service_user.is_active:
            raise ValueError("MCP service user is missing or inactive.")

        if service_user.role == "admin":
            raise ValueError("MCP service user must not be an admin.")

        return service_user.id

    finally:
        db.close()


def get_rag_pipeline():
    """Create and reuse a single RAG pipeline instance."""

    global _rag_pipeline

    if _rag_pipeline is None:
        logger.info("Initializing RAG pipeline for MCP server.")
        _rag_pipeline = RAGPipeline()

    return _rag_pipeline


def ask_knowledge_base(
    query: str,
    top_k: int = 5,
    top_n: int = 3,
) -> dict:
    """Answer a question using the service user's documents."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must not be empty.")

    if not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10.")

    if not 1 <= top_n <= 5 or top_n > top_k:
        raise ValueError(
            "top_n must be between 1 and 5 and not exceed top_k."
        )

    service_user_id = get_mcp_service_user_id()
    pipeline = get_rag_pipeline()

    return pipeline.ask(
        query=query,
        top_k=top_k,
        top_n=top_n,
        owner_id=service_user_id,
        is_admin=False,
    )


def search_company_documents(
    query: str,
    top_k: int = 5,
    top_n: int = 3,
) -> list[dict]:
    """Search only documents owned by the MCP service user."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must not be empty.")

    if not 1 <= top_k <= 10:
        raise ValueError("top_k must be between 1 and 10.")

    if not 1 <= top_n <= 5 or top_n > top_k:
        raise ValueError(
            "top_n must be between 1 and 5 and not exceed top_k."
        )

    service_user_id = get_mcp_service_user_id()
    pipeline = get_rag_pipeline()

    retrieved_chunks = pipeline.retriever.retrieve(
        query=query,
        top_k=top_k,
        where={"owner_id": service_user_id},
    )

    reranked_chunks = pipeline.reranker.rerank(
        query=query,
        retrieved_chunks=retrieved_chunks,
        top_n=top_n,
    )

    return [
        {
            "text": chunk.get("text", ""),
            "metadata": chunk.get("metadata", {}),
            "distance": chunk.get("distance"),
            "rerank_score": chunk.get("rerank_score"),
            "rerank_rank": chunk.get("rerank_rank"),
        }
        for chunk in reranked_chunks
    ]


def get_document_count() -> dict:
    """Return the service user's total document chunk count."""

    service_user_id = get_mcp_service_user_id()
    pipeline = get_rag_pipeline()

    return {
        "total_chunks": pipeline.vector_store.count(
            where={"owner_id": service_user_id}
        )
    }
