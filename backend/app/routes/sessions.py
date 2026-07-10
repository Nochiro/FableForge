from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.db import get_db
from app.models.entities import StorySession, Character, WorldState
from app.models.schemas import SessionCreate, SessionResponse
import json

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("/", response_model=SessionResponse)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)):
    # fetch the actual character objects the client referenced
    characters = db.query(Character).filter(Character.id.in_(payload.character_ids)).all()
    if len(characters) != len(payload.character_ids):
        raise HTTPException(status_code=404, detail="One or more characters not found")

    session = StorySession(
        user_id=payload.user_id,
        title=payload.title,
        setting=payload.setting,
    )
    session.characters = characters  # SQLAlchemy handles the many-to-many link table
    db.add(session)
    db.commit()
    db.refresh(session)

    # every session starts with an empty world-state record
    world_state = WorldState(session_id=session.id, state_json=json.dumps({}))
    db.add(world_state)
    db.commit()

    return session


@router.get("/", response_model=list[SessionResponse])
def list_sessions(user_id: str, db: Session = Depends(get_db)):
    return db.query(StorySession).filter(StorySession.user_id == user_id).all()


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: int, db: Session = Depends(get_db)):
    session = db.query(StorySession).filter(StorySession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.get("/{session_id}/world-state")
def get_world_state(session_id: int, db: Session = Depends(get_db)):
    world_state = db.query(WorldState).filter(WorldState.session_id == session_id).first()
    if not world_state:
        raise HTTPException(status_code=404, detail="World state not found")
    return json.loads(world_state.state_json)