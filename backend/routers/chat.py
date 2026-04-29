import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from routers.auth import get_current_user
from db.supabase_client import get_client
from services.rag import ask

router = APIRouter()


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None


class SourceOut(BaseModel):
    document_title: str
    file_name: str
    page_num: int | None
    similarity: float


class ChatResponse(BaseModel):
    id: str
    question: str
    answer: str
    sources: list[SourceOut]


@router.post("/", response_model=ChatResponse)
def chat(body: ChatRequest, current: dict = Depends(get_current_user)):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="La pregunta no puede estar vacía")

    result = ask(body.question, document_id=body.document_id)

    entry_id = str(uuid.uuid4())
    db = get_client()
    db.table("chat_history").insert(
        {
            "id": entry_id,
            "user_id": current["sub"],
            "question": body.question,
            "answer": result["answer"],
            "sources": result["sources"],
        }
    ).execute()

    return ChatResponse(
        id=entry_id,
        question=body.question,
        answer=result["answer"],
        sources=result["sources"],
    )


@router.get("/history", response_model=list[ChatResponse])
def history(limit: int = 20, current: dict = Depends(get_current_user)):
    db = get_client()
    result = (
        db.table("chat_history")
        .select("id, question, answer, sources")
        .eq("user_id", current["sub"])
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    )
    return result.data or []
