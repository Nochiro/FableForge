import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./fableforge.db")
    MODEL_NAME: str = "llama-3.3-70b-versatile"
    FAST_MODEL_NAME: str = "llama-3.1-8b-instant"

settings = Settings()