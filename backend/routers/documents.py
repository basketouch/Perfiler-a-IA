import uuid
from pathlib import Path
import tempfile
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from pydantic import BaseModel
from routers.auth import get_current_user, require_admin
from db.supabase_client import get_client
from services.pdf_processor import process_pdf
from services.embeddings import embed_batch
from config import settings

router = APIRouter()

ALLOWED_TYPES = {"application/pdf"}


class DocumentOut(BaseModel):
    id: str
    title: str
    file_name: str
    file_type: str
    status: str
    uploaded_at: str
    chunk_count: int = 0


def _ingest_document(doc_id: str, pdf_path: str, title: str, file_name: str):
    """Background task: chunk PDF, embed, save to Supabase."""
    db = get_client()
    try:
        db.table("documents").update({"status": "processing"}).eq("id", doc_id).execute()

        chunks = process_pdf(pdf_path, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)

        texts = [c["text"] for c in chunks]
        batch_size = 100
        all_embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            all_embeddings.extend(embed_batch(batch))

        rows = [
            {
                "id": str(uuid.uuid4()),
                "document_id": doc_id,
                "chunk_text": chunks[i]["text"],
                "chunk_index": chunks[i]["chunk_index"],
                "page_num": chunks[i]["page_num"],
                "embedding": all_embeddings[i],
            }
            for i in range(len(chunks))
        ]

        batch_size_db = 50
        for i in range(0, len(rows), batch_size_db):
            db.table("document_chunks").insert(rows[i : i + batch_size_db]).execute()

        db.table("documents").update(
            {"status": "ready", "chunk_count": len(chunks)}
        ).eq("id", doc_id).execute()

    except Exception as e:
        db.table("documents").update({"status": f"error: {str(e)[:200]}"}).eq("id", doc_id).execute()
    finally:
        Path(pdf_path).unlink(missing_ok=True)


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    title: str = Form(...),
    current: dict = Depends(require_admin),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Solo se admiten archivos PDF")

    doc_id = str(uuid.uuid4())
    db = get_client()

    content = await file.read()

    # Save to Supabase Storage
    storage_path = f"{doc_id}/{file.filename}"
    db.storage.from_(settings.supabase_bucket).upload(storage_path, content)

    # Save temp file for processing
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    tmp.write(content)
    tmp.close()

    row = {
        "id": doc_id,
        "title": title,
        "file_name": file.filename,
        "file_type": "pdf",
        "storage_path": storage_path,
        "status": "pending",
        "created_by": current["sub"],
        "chunk_count": 0,
    }
    db.table("documents").insert(row).execute()

    background_tasks.add_task(_ingest_document, doc_id, tmp.name, title, file.filename)

    return DocumentOut(
        id=doc_id,
        title=title,
        file_name=file.filename,
        file_type="pdf",
        status="pending",
        uploaded_at="",
        chunk_count=0,
    )


@router.get("/", response_model=list[DocumentOut])
def list_documents(current: dict = Depends(get_current_user)):
    db = get_client()
    result = (
        db.table("documents")
        .select("id, title, file_name, file_type, status, uploaded_at, chunk_count")
        .order("uploaded_at", desc=True)
        .execute()
    )
    return result.data or []


@router.delete("/{doc_id}")
def delete_document(doc_id: str, current: dict = Depends(require_admin)):
    db = get_client()

    doc = db.table("documents").select("storage_path").eq("id", doc_id).execute()
    if not doc.data:
        raise HTTPException(status_code=404, detail="Documento no encontrado")

    storage_path = doc.data[0].get("storage_path", "")
    if storage_path:
        try:
            db.storage.from_(settings.supabase_bucket).remove([storage_path])
        except Exception:
            pass

    db.table("document_chunks").delete().eq("document_id", doc_id).execute()
    db.table("documents").delete().eq("id", doc_id).execute()

    return {"message": "Documento eliminado correctamente"}


@router.get("/{doc_id}/status")
def document_status(doc_id: str, current: dict = Depends(get_current_user)):
    db = get_client()
    result = db.table("documents").select("id, status, chunk_count").eq("id", doc_id).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Documento no encontrado")
    return result.data[0]
