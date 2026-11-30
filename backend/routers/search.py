from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import text
from backend.database import get_db, SessionLocal, engine
from backend.models.email_models import Email, EmailAnalysis
from backend.semantic_search import (
    semantic_search, index_email, email_to_text,
    load_embeddings_from_db, get_index_stats
)

# ============================================================
# Hermes - Semantic Search Router
# /search/semantic  — natural language email search
# /search/index     — build embedding index
# /search/status    — index stats
# ============================================================

router = APIRouter()

index_status = {
    "running": False,
    "indexed": 0,
    "total": 0,
    "done": False,
    "error": None
}


def _ensure_embeddings_table():
    """Create embeddings table if it doesn't exist."""
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS email_embeddings (
                email_id INTEGER PRIMARY KEY,
                vector   TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """))
        conn.commit()


_ensure_embeddings_table()


def _run_indexing(batch_size: int):
    """Background task — embeds unindexed emails."""
    global index_status

    db = SessionLocal()
    try:
        # Find emails not yet indexed
        indexed_ids = db.execute(
            text("SELECT email_id FROM email_embeddings")
        ).scalars().all()
        indexed_set = set(indexed_ids)

        unindexed = db.query(Email).filter(
            ~Email.id.in_(indexed_set)
        ).limit(batch_size).all()

        index_status = {
            "running": True,
            "indexed": 0,
            "total": len(unindexed),
            "done": False,
            "error": None
        }

        print(f"Indexing {len(unindexed)} emails...")

        for i, email in enumerate(unindexed):
            text_content = email_to_text(email)
            success = index_email(email.id, text_content, db)
            if success:
                index_status["indexed"] += 1

            if i % 20 == 0:
                print(f"Indexing progress: {i}/{len(unindexed)}")

        print(f"Indexing complete: {index_status['indexed']} emails indexed")

    except Exception as e:
        index_status["error"] = str(e)
        print(f"Indexing error: {e}")
    finally:
        db.close()
        index_status["running"] = False
        index_status["done"] = True


@router.get("/semantic")
async def semantic_search_endpoint(
    q: str,
    limit: int = 20,
    folder: str = None,
    db: Session = Depends(get_db)
):
    """
    Natural language semantic search across all indexed emails.
    Finds emails by meaning, not just keyword matching.
    """
    if not q or len(q.strip()) < 2:
        return []

    load_embeddings_from_db(db)

    results = semantic_search(q, db, limit=limit, folder=folder)

    return [
        {
            "id":            email.id,
            "subject":       email.subject,
            "sender_email":  email.sender_email,
            "sender_name":   email.sender_name,
            "received_at":   email.received_at,
            "folder":        email.folder,
            "score":         round(score, 3),
            "body_preview":  email.body_preview,
            "summary":       email.analysis.summary   if email.analysis else None,
            "category":      email.analysis.category  if email.analysis else None,
            "priority":      email.analysis.priority  if email.analysis else None,
        }
        for email, score in results
    ]


@router.get("/index")
async def build_index(
    batch_size: int = 200,
    background_tasks: BackgroundTasks = BackgroundTasks()
):
    """Builds the semantic search index by embedding emails in the background."""
    if index_status["running"]:
        return {"status": "already_running", **index_status}

    background_tasks.add_task(_run_indexing, batch_size)
    return {
        "status": "started",
        "batch_size": batch_size,
        "message": f"Indexing up to {batch_size} emails. Check /search/status"
    }


@router.get("/status")
async def search_status():
    """Returns semantic search index stats."""
    stats = get_index_stats()
    return {**stats, **index_status}
