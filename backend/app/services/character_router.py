import json
from app.services.groq_client import generate_structured


ROUTER_SYSTEM_PROMPT = """You determine which character(s) in a roleplay scene should respond to the user's message.

You will be given a list of characters (name and brief personality) and the user's message, plus recent context.

Rules:
- If the user is clearly addressing one specific character (by name or context), return only that character.
- If the user's message is addressed to the whole group, or naturally calls for more than one character to react, return multiple.
- If unclear, default to the character most recently active in the conversation.

Respond with ONLY a JSON object like: {"character_ids": [3]} or {"character_ids": [3, 5]}
No explanation, no markdown, just the JSON object.
"""


def route_message(characters: list, user_message: str, recent_context: str) -> list[int]:
    """
    Returns a list of character ids that should respond to this message.
    Falls back to [characters[0].id] on any failure so the chat flow never breaks.
    """
    character_list_text = "\n".join(
        f"- id {c.id}: {c.name} ({c.personality[:100]})" for c in characters
    )

    context = (
        f"Characters in this scene:\n{character_list_text}\n\n"
        f"Recent context:\n{recent_context}\n\n"
        f"User's message: {user_message}\n\n"
        f"Which character(s) should respond?"
    )

    messages = [
        {"role": "system", "content": ROUTER_SYSTEM_PROMPT},
        {"role": "user", "content": context},
    ]

    try:
        raw_output = generate_structured(messages).strip()
        if raw_output.startswith("```"):
            raw_output = raw_output.strip("`")
            if raw_output.startswith("json"):
                raw_output = raw_output[4:]
            raw_output = raw_output.strip()

        parsed = json.loads(raw_output)
        ids = parsed.get("character_ids", [])
        valid_ids = [c.id for c in characters]
        result = [i for i in ids if i in valid_ids]
        return result if result else [characters[0].id]
    except Exception as e:
        print(f"Character routing failed (non-fatal): {e}")
        return [characters[0].id]