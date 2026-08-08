import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.db import get_db
from app.models.entities import StorySession, Message, WorldState, Character
from app.models.schemas import MessageCreate, ChatResponse
from app.services.prompt_builder import build_messages_for_groq
from app.services.groq_client import generate_reply
from app.services.world_state_extractor import extract_world_state_update
from app.services.character_router import route_message
from app.services.narrator import generate_narrator_beat, should_suggest_plot_advance
from app.services.memory_service import save_memory, retrieve_relevant_memories
from app.services.auth import get_current_user_id

router = APIRouter(prefix="/chat", tags=["chat"])

RECENT_MESSAGE_LIMIT = 20


def format_context(messages: list[Message], characters: list[Character]) -> str:
    lines = []
    for m in messages:
        if m.speaker_type == "user":
            speaker = "User"
        elif m.speaker_type == "narrator":
            speaker = "Narrator"
        else:
            speaker = next((c.name for c in characters if c.id == m.character_id), "?")
        lines.append(f"{speaker}: {m.content}")
    return "\n".join(lines)


@router.post("/", response_model=ChatResponse)
def send_message(
    payload: MessageCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    session = db.query(StorySession).filter(
        StorySession.id == payload.session_id, StorySession.user_id == user_id
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.characters:
        raise HTTPException(status_code=400, detail="Session has no characters assigned")

    content = payload.content.strip()

    if not content and not payload.advance_plot:
        raise HTTPException(status_code=400, detail="Message content required unless advancing the plot")

    user_message = None
    if content:
        user_message = Message(
            session_id=session.id, speaker_type="user", character_id=None, content=content,
        )
        db.add(user_message)
        db.commit()
        db.refresh(user_message)

    world_state_row = db.query(WorldState).filter(WorldState.session_id == session.id).first()
    world_state = json.loads(world_state_row.state_json) if world_state_row else {}

    recent_messages = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.id.desc())
        .limit(RECENT_MESSAGE_LIMIT)
        .all()
    )
    recent_messages.reverse()

    turn_messages = list(recent_messages)
    narrator_message = None

    if payload.advance_plot:
        context_text = format_context(turn_messages[-10:], session.characters)
        beat_text = generate_narrator_beat(session.setting or "", world_state, context_text)
        narrator_message = Message(
            session_id=session.id, speaker_type="narrator", character_id=None, content=beat_text,
        )
        db.add(narrator_message)
        db.commit()
        db.refresh(narrator_message)
        turn_messages.append(narrator_message)

    if payload.character_id is not None:
        target = next((c for c in session.characters if c.id == payload.character_id), None)
        if not target:
            raise HTTPException(status_code=400, detail="That character is not part of this session")
        responding_ids = [target.id]
    elif content:
        recent_context_text = format_context(turn_messages[-6:], session.characters)
        responding_ids = route_message(session.characters, content, recent_context_text)
    else:
        responding_ids = [c.id for c in session.characters]

    character_replies = []
    query_for_memory = content or "(narrator advanced the scene)"

    for char_id in responding_ids:
        character = next(c for c in session.characters if c.id == char_id)

        relevant_memories = retrieve_relevant_memories(db, session.id, query_for_memory)
        groq_messages = build_messages_for_groq(session, character, world_state, turn_messages, relevant_memories)
        reply_text = generate_reply(groq_messages)

        character_message = Message(
            session_id=session.id, speaker_type="character", character_id=character.id, content=reply_text,
        )
        db.add(character_message)
        db.commit()
        db.refresh(character_message)

        character_replies.append(character_message)
        turn_messages.append(character_message)

        updates = extract_world_state_update(
            current_state=world_state,
            user_message=query_for_memory,
            character_name=character.name,
            character_reply=reply_text,
        )
        if updates:
            world_state.update(updates)

        exchange_summary = f"{query_for_memory} -> {character.name}: {reply_text}"
        save_memory(db, session.id, exchange_summary)

    world_state_row.state_json = json.dumps(world_state)
    db.commit()

    suggest_advance = False
    if not payload.advance_plot:
        context_text = format_context(turn_messages[-10:], session.characters)
        suggest_advance = should_suggest_plot_advance(context_text)

    return ChatResponse(
        user_message=user_message,
        narrator_beat=narrator_message,
        character_replies=character_replies,
        suggest_plot_advance=suggest_advance,
    )