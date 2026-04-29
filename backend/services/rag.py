from openai import OpenAI
from config import settings
from db.supabase_client import get_client
from services.embeddings import embed_text

_openai: OpenAI | None = None

SYSTEM_PROMPT = """Eres un asistente técnico interno de una empresa de ventanas de aluminio.

Responde ÚNICAMENTE con la información proporcionada en el contexto.
Si la información no aparece en los documentos disponibles, responde exactamente:
"No encuentro esa información en la documentación disponible."

Reglas:
- No inventes medidas, precios, referencias de producto ni normativas.
- Cuando sea posible, cita el documento y número de página de origen.
- Responde de forma clara, profesional y útil para personal comercial, técnico o administrativo.
- Si la pregunta incluye un cálculo sencillo (multiplicar cantidad × precio), resuélvelo.
- Responde siempre en español."""


def _get_openai() -> OpenAI:
    global _openai
    if _openai is None:
        _openai = OpenAI(api_key=settings.openai_api_key)
    return _openai


def search_chunks(query_embedding: list[float], document_id: str | None = None) -> list[dict]:
    """Search for similar chunks using pgvector via Supabase RPC."""
    db = get_client()

    params = {
        "query_embedding": query_embedding,
        "match_threshold": settings.similarity_threshold,
        "match_count": settings.top_k_chunks,
    }
    if document_id:
        params["filter_document_id"] = document_id

    result = db.rpc("match_chunks", params).execute()
    return result.data or []


def build_context(chunks: list[dict]) -> str:
    parts = []
    for chunk in chunks:
        doc_name = chunk.get("document_title", "Documento")
        page = chunk.get("page_num", "?")
        parts.append(f"[{doc_name} — pág. {page}]\n{chunk['chunk_text']}")
    return "\n\n---\n\n".join(parts)


def ask(question: str, document_id: str | None = None) -> dict:
    """Full RAG pipeline: embed → search → generate."""
    query_embedding = embed_text(question)
    chunks = search_chunks(query_embedding, document_id)

    sources = [
        {
            "document_title": c.get("document_title", ""),
            "file_name": c.get("file_name", ""),
            "page_num": c.get("page_num"),
            "similarity": round(c.get("similarity", 0), 3),
        }
        for c in chunks
    ]

    if not chunks or all(c.get("similarity", 0) < settings.similarity_threshold for c in chunks):
        return {
            "answer": "No encuentro esa información en la documentación disponible.",
            "sources": [],
        }

    context = build_context(chunks)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Contexto de la documentación:\n\n{context}\n\nPregunta: {question}",
        },
    ]

    response = _get_openai().chat.completions.create(
        model=settings.openai_chat_model,
        messages=messages,
        temperature=0,
        max_tokens=1500,
    )

    return {
        "answer": response.choices[0].message.content,
        "sources": sources,
    }
