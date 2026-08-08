from app.services.groq_client import generate_reply, generate_structured

NARRATOR_SYSTEM_PROMPT = """You are the narrator of an interactive story, similar to a Dungeon Master.
You do not speak as any character. Your job is to describe scene, environment, time passing, 
and to introduce new plot events, complications, or developments that move the story forward.

Given the story setting, current known facts, and recent events, write a SHORT narrator beat (2-4 sentences)
that advances the plot. This can introduce something new: an event, an arrival, a change in circumstance,
a complication - something the characters will now have to react to.

Write in third-person, present-tense, descriptive prose. Do not include dialogue for any character.
"""

NARRATOR_SUGGESTION_PROMPT = """You are monitoring a roleplay conversation to decide if the story has been 
static (pure back-and-forth dialogue with no plot movement) for too long and would benefit from a nudge forward.

Respond with ONLY JSON: {"suggest": true} or {"suggest": false}
No explanation, no markdown.
"""


def generate_narrator_beat(setting: str, world_state: dict, recent_context: str) -> str:
    context = (
        f"Story setting: {setting}\n"
        f"Current known facts: {world_state}\n\n"
        f"Recent events:\n{recent_context}\n\n"
        f"Write the next narrator beat to advance the plot."
    )
    messages = [
        {"role": "system", "content": NARRATOR_SYSTEM_PROMPT},
        {"role": "user", "content": context},
    ]
    return generate_reply(messages, temperature=1.0)


def should_suggest_plot_advance(recent_context: str) -> bool:
    """Non-fatal check - defaults to False on any failure."""
    import json
    try:
        messages = [
            {"role": "system", "content": NARRATOR_SUGGESTION_PROMPT},
            {"role": "user", "content": recent_context},
        ]
        raw = generate_structured(messages).strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        parsed = json.loads(raw)
        return bool(parsed.get("suggest", False))
    except Exception as e:
        print(f"Narrator suggestion check failed (non-fatal): {e}")
        return False