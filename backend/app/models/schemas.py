from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CharacterCreate(BaseModel):
    """What the client sends us to create a character."""
    user_id: str  # temporary - will come from auth token later
    name: str
    personality: str
    speaking_style: Optional[str] = None
    backstory: Optional[str] = None


class CharacterResponse(BaseModel):
    """What we send back after creating/fetching a character."""
    id: int
    user_id: str
    name: str
    personality: str
    speaking_style: Optional[str]
    backstory: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True  # lets Pydantic read directly from SQLAlchemy objects

class SessionCreate(BaseModel):
    """What the client sends to start a new story session."""
    user_id: str
    title: str
    setting: Optional[str] = None
    character_ids: list[int]  # which characters are part of this story


class SessionResponse(BaseModel):
    """What we send back after creating/fetching a session."""
    id: int
    user_id: str
    title: str
    setting: Optional[str]
    created_at: datetime
    characters: list[CharacterResponse]

    class Config:
        from_attributes = True   


class MessageCreate(BaseModel):
    session_id: int
    content: str
    character_id: Optional[int] = None  # if set, forces this character to respond, skipping auto-routing


class MessageResponse(BaseModel):
    id: int
    session_id: int
    speaker_type: str
    character_id: Optional[int]
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatResponse(BaseModel):
    user_message: MessageResponse
    character_replies: list[MessageResponse]  # renamed from character_reply, now a list