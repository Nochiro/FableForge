from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.models.db import get_db
from app.models.entities import Character
from app.models.schemas import CharacterCreate, CharacterResponse

router = APIRouter(prefix="/characters", tags=["characters"])


@router.post("/", response_model=CharacterResponse)
def create_character(payload: CharacterCreate, db: Session = Depends(get_db)):
    character = Character(
        user_id=payload.user_id,
        name=payload.name,
        personality=payload.personality,
        speaking_style=payload.speaking_style,
        backstory=payload.backstory,
    )
    db.add(character)
    db.commit()
    db.refresh(character)  # pulls back the auto-generated id + created_at
    return character


@router.get("/", response_model=list[CharacterResponse])
def list_characters(user_id: str, db: Session = Depends(get_db)):
    characters = db.query(Character).filter(Character.user_id == user_id).all()
    return characters


@router.get("/{character_id}", response_model=CharacterResponse)
def get_character(character_id: int, db: Session = Depends(get_db)):
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character

@router.delete("/{character_id}")
def delete_character(character_id: int, db: Session = Depends(get_db)):
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    db.delete(character)
    db.commit()
    return {"status": "deleted", "id": character_id}