from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.models.db import Base

# Many-to-many: sessions <-> characters
session_characters = Table(
    "session_characters",
    Base.metadata,
    Column("session_id", Integer, ForeignKey("story_sessions.id")),
    Column("character_id", Integer, ForeignKey("characters.id")),
)


class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)  # will link to real auth later
    name = Column(String, nullable=False)
    personality = Column(Text, nullable=False)      # core personality description
    speaking_style = Column(Text, nullable=True)     # tone/verbal quirks
    backstory = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    sessions = relationship("StorySession", secondary=session_characters, back_populates="characters")


class StorySession(Base):
    __tablename__ = "story_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, index=True)
    title = Column(String, nullable=False)
    setting = Column(Text, nullable=True)  # the "world"/premise description
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    characters = relationship("Character", secondary=session_characters, back_populates="sessions")
    messages = relationship("Message", back_populates="session", order_by="Message.id")
    world_state = relationship("WorldState", back_populates="session", uselist=False)


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("story_sessions.id"))
    speaker_type = Column(String, nullable=False)   # "user" or "character"
    character_id = Column(Integer, ForeignKey("characters.id"), nullable=True)  # null if speaker_type == "user"
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    session = relationship("StorySession", back_populates="messages")


class WorldState(Base):
    __tablename__ = "world_states"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("story_sessions.id"), unique=True)
    state_json = Column(Text, nullable=False, default="{}")  # structured facts as JSON string
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    session = relationship("StorySession", back_populates="world_state")


class MemoryEntry(Base):
    __tablename__ = "memory_entries"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("story_sessions.id"), index=True)
    summary_text = Column(Text, nullable=False)      # the compressed memory chunk
    embedding_json = Column(Text, nullable=False)    # embedding vector stored as JSON array
    created_at = Column(DateTime(timezone=True), server_default=func.now())