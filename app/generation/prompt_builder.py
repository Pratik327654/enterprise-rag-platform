


def build_rag_prompt(query: str, context_chunks: list[dict]) -> str:
    """Build a concise prompt for grounded document question answering."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query must be a non-empty string.")

    if not isinstance(context_chunks, list):
        raise ValueError("Context chunks must be a list.")

    if not context_chunks:
        raise ValueError("Context chunks cannot be empty.")

    context_sections = []

    for index, chunk in enumerate(context_chunks, start=1):
        if not isinstance(chunk, dict):
            raise ValueError("Each context chunk must be a dictionary.")

        text = chunk.get("text")

        if not isinstance(text, str) or not text.strip():
            raise ValueError(
                "Each context chunk must contain non-empty text."
            )

        context_sections.append(
          f'<document_excerpt source="S{index}">\n'
          f'[S{index}] {text.strip()}\n'
          f'</document_excerpt>'
        )
    context = (
    "<untrusted_document_context>\n"
    + "\n\n".join(context_sections)
    + "\n</untrusted_document_context>"
)


    source_ids = ", ".join(
    f"[S{index}]"
    for index in range(1, len(context_chunks) + 1)
    )

    return f"""Answer using only the document excerpts.

Document excerpts:
{context}

Question: {query.strip()}

Give a short answer based on the excerpts.

Rules:
1. Add at least one exact source citation like [S1].
2. Use only these source IDs: {source_ids}
3. Never create or guess a source ID.
4. Put the citation at the end of the answer.
5. If the answer is not in the excerpts, say you do not know.

Answer:"""