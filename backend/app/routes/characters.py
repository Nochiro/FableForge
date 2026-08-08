import os
import shutil
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.models.db import get_db
from app.models.entities import Character
from app.models.schemas import CharacterCreate, CharacterResponse
from app.services.auth import get_current_user_id
from app.services.avatar_service import generate_avatar_url

router = APIRouter(prefix="/characters", tags=["characters"])

AVATAR_DIR = "static/avatars"
os.makedirs(AVATAR_DIR, exist_ok=True)


@router.post("/", response_model=CharacterResponse)
def create_character(
    payload: CharacterCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    avatar_url = payload.avatar_url
    if not avatar_url:
        avatar_url = generate_avatar_url(payload.name, payload.personality, payload.backstory or "")

    character = Character(
        user_id=user_id,
        name=payload.name,
        personality=payload.personality,
        speaking_style=payload.speaking_style,
        backstory=payload.backstory,
        avatar_url=avatar_url,
    )
    db.add(character)
    db.commit()
    db.refresh(character)
    return character


@router.post("/upload-avatar")
def upload_avatar(
    file: UploadFile = File(...),
    user_id: str = Depends(get_current_user_id),
):
    """Uploads a custom avatar image, returns the URL to use when creating a character."""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    ext = file.filename.split(".")[-1] if "." in file.filename else "png"
    filename = f"{user_id}_{os.urandom(4).hex()}.{ext}"
    filepath = os.path.join(AVATAR_DIR, filename)

    with open(filepath, "wb") as f:
        shutil.copyfileobj(file.file, f)

    return {"avatar_url": f"http://127.0.0.1:8000/static/avatars/{filename}"}


@router.get("/", response_model=list[CharacterResponse])
def list_characters(
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    return db.query(Character).filter(Character.user_id == user_id).all()


@router.get("/{character_id}", response_model=CharacterResponse)
def get_character(
    character_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    character = db.query(Character).filter(
        Character.id == character_id, Character.user_id == user_id
    ).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    return character


@router.delete("/{character_id}")
def delete_character(
    character_id: int,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user_id),
):
    character = db.query(Character).filter(
        Character.id == character_id, Character.user_id == user_id
    ).first()
    if not character:
        raise HTTPException(status_code=404, detail="Character not found")
    db.delete(character)
    db.commit()
    return {"status": "deleted", "id": character_id}