from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class CharacterCreate(BaseModel):
    name: str
    personality: str
    speaking_style: Optional[str] = None
    backstory: Optional[str] = None
    avatar_url: Optional[str] = None


class CharacterResponse(BaseModel):
    id: int
    user_id: str
    name: str
    personality: str
    speaking_style: Optional[str]
    backstory: Optional[str]
    avatar_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SessionCreate(BaseModel):
    title: str
    setting: Optional[str] = None
    character_ids: list[int]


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
    """User sends this to speak in a session."""
    session_id: int
    content: str
    character_id: Optional[int] = None  # if set, forces this character to respond, skipping auto-routing
    advance_plot: bool = False  # true if user manually triggered narrator progression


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
    """Returned after sending a message - includes the character's reply(ies)."""
    user_message: Optional[MessageResponse] = None
    narrator_beat: Optional[MessageResponse] = None
    character_replies: list[MessageResponse]
    suggest_plot_advance: bool = False  # frontend can show "advance the story?" prompt 