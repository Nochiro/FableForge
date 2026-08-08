import json
from sqlalchemy.orm import Session
from app.models.entities import MemoryEntry
from app.services.embedding_service import embed_text, cosine_similarity

TOP_K_MEMORIES = 3  # how many relevant past memories to pull into context


def save_memory(db: Session, session_id: int, summary_text: str):
    """Embeds and stores one exchange as a retrievable long-term memory."""
    embedding = embed_text(summary_text)
    entry = MemoryEntry(
        session_id=session_id,
        summary_text=summary_text,
        embedding_json=json.dumps(embedding),
    )
    db.add(entry)
    db.commit()


def retrieve_relevant_memories(db: Session, session_id: int, query_text: str) -> list[str]:
    """
    Returns the TOP_K_MEMORIES most semantically relevant past memories for this session,
    based on similarity to the current message - regardless of how long ago they happened.
    """
    entries = db.query(MemoryEntry).filter(MemoryEntry.session_id == session_id).all()
    if not entries:
        return []

    query_vec = embed_text(query_text)
    scored = []
    for entry in entries:
        entry_vec = json.loads(entry.embedding_json)
        score = cosine_similarity(query_vec, entry_vec)
        scored.append((score, entry.summary_text))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [text for score, text in scored[:TOP_K_MEMORIES]]