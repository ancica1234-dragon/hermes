# ============================================================
# Hermes - Semantic Search
# Uses nomic-embed-text via Ollama to embed emails
# and find semantically similar ones via cosine similarity.
# ============================================================

import json
import math
import requests
from typing import List, Tuple
from sqlalchemy.orm import Session
from backend.models.email_models import Email

OLLAMA_URL   = "http://localhost:11434"
EMBED_MODEL  = "nomic-embed-text"
EMBED_DIM    = 768


def get_embedding(text: str) -> List[float]:
    """Get embedding vector for a text string via Ollama."""
    resp = requests.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text[:1000]},
        timeout=30
    )
    resp.raise_for_status()
    return resp.json()["embedding"]


def cosine_similarity(a: List[float], b: List[float]) -> float:
    """Compute cosine similarity between two vectors."""
    dot   = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x * x for x in a))
    mag_b = math.sqrt(sum(x * x for x in b))
    if mag_a == 0 or mag_b == 0:
        return 0.0
    return dot / (mag_a * mag_b)


def email_to_text(email: Email) -> str:
    """Convert email to text for embedding."""
    parts = []
    if email.subject:
        parts.append(f"Subject: {email.subject}")
    if email.sender_name:
        parts.append(f"From: {email.sender_name} <{email.sender_email}>")
    elif email.sender_email:
        parts.append(f"From: {email.sender_email}")
    if email.body_preview:
        parts.append(email.body_preview[:500])
    return " ".join(parts)


# In-memory embedding store: {email_id: embedding_vector}
_embedding_cache: dict = {}
_cache_loaded = False


def load_embeddings_from_db(db: Session):
    """Load pre-computed embeddings from the database."""
    global _embedding_cache, _cache_loaded
    # Always reload if we have fewer than expected (e.g. after server restart)
    if _cache_loaded and len(_embedding_cache) > 100:
        return
    _cache_loaded = False  # force reload

    # Check if embeddings table exists
    try:
        from backend.database import engine
        with engine.connect() as conn:
            result = conn.execute(
                __import__('sqlalchemy').text(
                    "SELECT email_id, vector FROM email_embeddings"
                )
            )
            rows = result.fetchall()
            for row in rows:
                _embedding_cache[int(row[0])] = json.loads(row[1])
        _cache_loaded = True
        print(f"Loaded {len(_embedding_cache)} embeddings from DB")
    except Exception as e:
        print(f"No embeddings table yet: {e}")
        _cache_loaded = True


def semantic_search(
    query: str,
    db: Session,
    limit: int = 20,
    folder: str = None,
    min_similarity: float = 0.3
) -> List[Tuple[Email, float]]:
    """
    Search emails by semantic similarity to query.
    Returns list of (email, similarity_score) tuples.
    """
    if not _embedding_cache:
        load_embeddings_from_db(db)

    # Embed the query
    query_vec = get_embedding(query)

    # Get emails that have embeddings
    email_ids = list(_embedding_cache.keys())
    if not email_ids:
        return []

    # Filter by folder if specified
    q = db.query(Email).filter(Email.id.in_(email_ids))
    if folder:
        q = q.filter(Email.folder == folder)
    else:
        q = q.filter(Email.folder == "inbox")

    emails = q.all()

    # Score each email
    scored = []
    for email in emails:
        vec = _embedding_cache.get(email.id)
        if vec is None:
            continue
        score = cosine_similarity(query_vec, vec)
        if score >= min_similarity:
            scored.append((email, score))

    # Sort by score descending
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def index_email(email_id: int, text: str, db_session=None):
    """Compute and store embedding for one email."""
    global _embedding_cache
    try:
        vec = get_embedding(text)
        _embedding_cache[email_id] = vec

        # Persist to DB
        if db_session:
            from sqlalchemy import text
            db_session.execute(
                text("""
                    INSERT OR REPLACE INTO email_embeddings (email_id, vector)
                    VALUES (:eid, :vec)
                """),
                {"eid": email_id, "vec": json.dumps(vec)}
            )
            db_session.commit()
        return True
    except Exception as e:
        print(f"Embedding failed for email {email_id}: {e}")
        return False


def get_index_stats() -> dict:
    """Returns stats about the embedding index."""
    return {
        "indexed":    len(_embedding_cache),
        "cache_loaded": _cache_loaded
    }
