import json
from app.services.groq_client import generate_structured


EXTRACTION_SYSTEM_PROMPT = """You are a story-tracking assistant. You will be shown a recent exchange from a roleplay story, along with the current known facts about the story so far.

Your job: extract any NEW or CHANGED facts from this exchange. Facts include things like:
- relationship status/level between characters
- items given, received, or lost
- locations characters are in or moved to
- important promises, secrets, or plot events
- character emotional states if significant to the plot

Respond with ONLY a JSON object of updated/new facts as key-value pairs. Use short, clear keys.
If nothing new or notable happened, respond with an empty JSON object: {}
Do not include any explanation, markdown formatting, or text outside the JSON object.
"""


def extract_world_state_update(current_state: dict, user_message: str, character_name: str, character_reply: str) -> dict:
    """
    Calls the fast model to extract structured facts from the latest exchange.
    Returns a dict of new/updated facts to merge into world state.
    On any failure (bad JSON, API error), returns {} so the chat flow never breaks.
    """
    context = (
        f"Current known facts: {json.dumps(current_state)}\n\n"
        f"User said: {user_message}\n"
        f"{character_name} replied: {character_reply}\n\n"
        f"Extract any new or updated facts as JSON."
    )

    messages = [
        {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
        {"role": "user", "content": context},
    ]

    try:
        raw_output = generate_structured(messages)
        raw_output = raw_output.strip()
        # models sometimes wrap JSON in markdown fences despite instructions - strip if present
        if raw_output.startswith("```"):
            raw_output = raw_output.strip("`")
            if raw_output.startswith("json"):
                raw_output = raw_output[4:]
            raw_output = raw_output.strip()

        updates = json.loads(raw_output)
        if not isinstance(updates, dict):
            return {}
        return updates
    except Exception as e:
        print(f"World-state extraction failed (non-fatal): {e}")
        return {}