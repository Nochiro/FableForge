[README (1).md](https://github.com/user-attachments/files/30857588/README.1.md)
# FableForge

**An AI-powered interactive roleplay and storytelling platform with long-term memory.**

FableForge lets you create original characters and drop them into collaborative stories with an AI that actually remembers what happened — not just the last few messages, but facts, relationships, and events from arbitrarily far back in the conversation.

---

## Why this exists

Most AI roleplay platforms (FableVerse, Character.AI-style tools, etc.) hit the same wall: once a conversation gets long, the model starts forgetting earlier details because it can only "see" a limited window of recent messages. Summarization helps a little, but it's lossy — names, promises, and small but important details quietly disappear.

FableForge was built to solve that specific problem with a three-layer memory architecture, plus a dynamic narrator system that gives stories actual forward momentum instead of static back-and-forth dialogue.

---

## Core Features

- **Custom characters** with personality, speaking style, and backstory — each gets an AI-generated portrait (or a user-uploaded one)
- **Multi-character sessions** with automatic routing — the system decides which character(s) should respond based on who the user is addressing, rather than requiring manual selection every turn
- **Three-layer memory system:**
  1. **Recent buffer** — the last ~20 raw messages, always in context
  2. **Structured world-state** — hard facts (relationships, items, locations, plot flags) extracted after every exchange and stored as persistent structured data, immune to context-window truncation
  3. **Semantic vector memory** — every exchange is embedded and stored; when generating a reply, the system retrieves the most *relevant* past memories via cosine similarity, regardless of how long ago they occurred
- **Dynamic narrator** — can be triggered manually ("advance the plot") or suggested automatically when a scene has been static dialogue for too long, introducing new events, complications, and scene description like a tabletop game master
- **Real authentication** — Supabase-backed accounts, with every character, story, and message scoped and access-controlled per verified user via JWT validation
- **Storybook-style UI** — narrator prose rendered as italicized story text, character dialogue shown with portraits, built entirely in vanilla HTML/CSS/JS

---

## Architecture

```
┌─────────────┐      ┌──────────────────┐      ┌─────────────────┐
│  Frontend   │─────▶│   FastAPI Backend │─────▶│   Groq API       │
│ HTML/CSS/JS │      │                   │      │ (Llama 3.3 70B / │
└─────────────┘      │                   │      │  3.1 8B)         │
                      │                   │      └─────────────────┘
                      │  ┌─────────────┐  │
                      │  │  Routing    │  │      ┌─────────────────┐
                      │  │  Engine     │  │─────▶│ Embedding API    │
                      │  └─────────────┘  │      │ (semantic recall)│
                      │  ┌─────────────┐  │      └─────────────────┘
                      │  │  Narrator   │  │
                      │  │  System     │  │      ┌─────────────────┐
                      │  └─────────────┘  │─────▶│    Supabase      │
                      │  ┌─────────────┐  │      │ (Postgres + Auth)│
                      │  │ World-State │  │      └─────────────────┘
                      │  │ Extractor   │  │
                      │  └─────────────┘  │
                      └──────────────────┘
```

### How a single message flows through the system

1. User sends a message (optionally targeting a specific character, or letting the router decide)
2. The **character router** (a lightweight LLM call) determines which character(s) should respond, based on the message content and recent context
3. For each responding character:
   - **Semantic memory retrieval** embeds the current message and pulls the top-K most relevant past memories via cosine similarity
   - A full prompt is assembled: character personality + current world-state facts + relevant long-term memories + recent raw conversation history
   - The reply is generated via Groq
   - A second, cheap LLM call **extracts new/updated facts** from the exchange and merges them into the session's structured world-state
   - The exchange is embedded and saved as a new long-term memory entry
4. If plot advancement was requested (manually or via the narrator's own suggestion check), a **narrator beat** is generated first, describing scene progression, and characters react to it
5. Everything is persisted, and the world-state / memory continue to compound across the entire life of the story — not just the last N messages

---

## Tech Stack

| Layer | Technology | Notes |
|---|---|---|
| Backend framework | FastAPI | Python, async-ready, auto-generated API docs |
| LLM inference | Groq API | Llama 3.3 70B (character dialogue), Llama 3.1 8B (routing, extraction, narrator checks — cheaper/faster for utility tasks) |
| Database | PostgreSQL (Supabase) | Characters, sessions, messages, world-state, memory entries |
| ORM | SQLAlchemy | Swappable database backend (built and tested on both SQLite locally and Postgres in production with zero query changes) |
| Auth | Supabase Auth | Email/password, JWT verification via JWKS (asymmetric signing, no shared secrets) |
| Semantic memory | Hugging Face Inference API | `sentence-transformers/all-MiniLM-L6-v2` embeddings, cosine similarity computed in-process via NumPy |
| Avatar generation | Pollinations.ai | Free, no-API-key image generation from character description |
| Frontend | Vanilla HTML/CSS/JS | No framework — direct fetch calls to the backend, Supabase JS client for auth |

---

## Key Design Decisions

**Why structured world-state *and* semantic memory, not just one?**
Hard facts (a name, an item exchanged, a relationship status) need to be retrieved *exactly*, not approximately — vector search alone can miss or blur these under paraphrasing. Narrative texture (the *way* something happened, atmosphere, side details) doesn't fit neatly into key-value facts. Using both means precise facts never degrade, while richer narrative context is still recoverable long after it scrolls out of the raw message buffer.

**Why Groq, and why two different models?**
Groq offers free-tier access to strong open-weight models with very low latency (LPU inference), which matters for a conversational product. Character dialogue uses the larger 70B model for quality; routing decisions, fact extraction, and narrator-suggestion checks use the smaller, faster 8B model, since those are simpler classification-style tasks that don't need the larger model's capacity — this also meaningfully reduces token usage against the free tier's daily limits.

**Why brute-force cosine similarity instead of a vector database (e.g. ChromaDB)?**
At this project's scale (one session's memory — realistically hundreds of entries, not millions), a dedicated vector database is unnecessary overhead — and in practice, introduces real friction (ChromaDB's `hnswlib` dependency requires compiling C++ code, which fails without Visual Studio Build Tools on Windows). Storing embeddings as JSON in Postgres and scoring them with NumPy is simpler, dependency-light, and fast enough at this scale. A real vector database would be the right next step if this scaled to many concurrent users with large memory stores.

**Why move embeddings to a hosted API instead of running the model locally?**
Running `sentence-transformers` locally works fine on a development machine but is too memory-heavy for free-tier cloud hosting (512MB RAM limits). Moving embedding generation to a hosted inference API keeps the deployed backend lightweight without changing the underlying model or embedding quality.

---

## Project Structure

```
FableForge/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app entrypoint
│   │   ├── config.py                # Environment/settings
│   │   ├── models/
│   │   │   ├── db.py                # SQLAlchemy engine/session setup
│   │   │   ├── entities.py          # Database table definitions
│   │   │   └── schemas.py           # Pydantic request/response schemas
│   │   ├── routes/
│   │   │   ├── characters.py
│   │   │   ├── sessions.py
│   │   │   └── chat.py
│   │   └── services/
│   │       ├── groq_client.py       # LLM API wrapper
│   │       ├── prompt_builder.py    # Assembles context into prompts
│   │       ├── character_router.py  # Decides who responds to a message
│   │       ├── world_state_extractor.py
│   │       ├── narrator.py          # Plot advancement logic
│   │       ├── memory_service.py    # Semantic memory storage/retrieval
│   │       ├── embedding_service.py
│   │       ├── avatar_service.py
│   │       └── auth.py              # JWT verification
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── style.css
    └── app.js
```

---

## Running Locally

**Backend:**
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
# create a .env file with GROQ_API_KEY, DATABASE_URL, SUPABASE_URL,
# SUPABASE_ANON_KEY, and HF_API_TOKEN
uvicorn app.main:app --reload
```

**Frontend:**
Open `frontend/index.html` directly in a browser (backend must be running).

---

## Status

Fully functional end-to-end: authentication, character creation with generated/uploaded portraits, multi-character sessions, structured and semantic long-term memory, narrator-driven plot progression, and a complete storybook-style UI. Backend and database are cloud-hosted (Supabase Postgres); web deployment is a planned next step.

---

*Built by Nochiro as an AI/ML engineering portfolio project.*
