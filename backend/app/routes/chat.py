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

router = APIRouter(prefix="/chat", tags=["chat"])

RECENT_MESSAGE_LIMIT = 20


@router.post("/", response_model=ChatResponse)
def send_message(payload: MessageCreate, db: Session = Depends(get_db)):
    session = db.query(StorySession).filter(StorySession.id == payload.session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.characters:
        raise HTTPException(status_code=400, detail="Session has no characters assigned")

    # save the user's message first
    user_message = Message(
        session_id=session.id,
        speaker_type="user",
        character_id=None,
        content=payload.content,
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    # load world-state
    world_state_row = db.query(WorldState).filter(WorldState.session_id == session.id).first()
    world_state = json.loads(world_state_row.state_json) if world_state_row else {}

    # load recent message history
    recent_messages = (
        db.query(Message)
        .filter(Message.session_id == session.id)
        .order_by(Message.id.desc())
        .limit(RECENT_MESSAGE_LIMIT)
        .all()
    )
    recent_messages.reverse()

    # decide who responds
    if payload.character_id is not None:
        target = next((c for c in session.characters if c.id == payload.character_id), None)
        if not target:
            raise HTTPException(status_code=400, detail="That character is not part of this session")
        responding_ids = [target.id]
    else:
        recent_context_text = "\n".join(
            f"{'User' if m.speaker_type == 'user' else next((c.name for c in session.characters if c.id == m.character_id), '?')}: {m.content}"
            for m in recent_messages[-6:]  # short window just for routing context
        )
        responding_ids = route_message(session.characters, payload.content, recent_context_text)

    character_replies = []
    turn_messages = list(recent_messages)  # working copy we append to as each character responds this turn

    for char_id in responding_ids:
        character = next(c for c in session.characters if c.id == char_id)

        groq_messages = build_messages_for_groq(session, character, world_state, turn_messages)
        reply_text = generate_reply(groq_messages)

        character_message = Message(
            session_id=session.id,
            speaker_type="character",
            character_id=character.id,
            content=reply_text,
        )
        db.add(character_message)
        db.commit()
        db.refresh(character_message)

        character_replies.append(character_message)
        turn_messages.append(character_message)  # so the next character (if any) sees this reply

        # extract world-state updates per reply
        updates = extract_world_state_update(
            current_state=world_state,
            user_message=payload.content,
            character_name=character.name,
            character_reply=reply_text,
        )
        if updates:
            world_state.update(updates)

    world_state_row.state_json = json.dumps(world_state)
    db.commit()

    return ChatResponse(user_message=user_message, character_replies=character_replies)