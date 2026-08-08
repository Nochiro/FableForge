from fastapi.staticfiles import StaticFiles
import os

os.makedirs("static/avatars", exist_ok=True)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.services.groq_client import generate_reply
from app.models.db import engine, Base
from app.models import entities  # noqa: F401
from app.routes import characters
from app.routes import characters, sessions
from app.routes import characters, sessions, chat

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FableForge API")

app.mount("/static", StaticFiles(directory="static"), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # TODO: replace with actual Vercel URL after frontend deploys
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(characters.router)
app.include_router(characters.router)
app.include_router(sessions.router)
app.include_router(chat.router)

@app.get("/")
def root():
    return {"status": "FableForge API running"}

@app.get("/health/groq")
def test_groq():
    reply = generate_reply([
        {"role": "user", "content": "Say hello in one short sentence."}
    ])
    return {"reply": reply}