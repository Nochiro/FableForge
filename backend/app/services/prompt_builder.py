from app.models.entities import StorySession, Message


def build_character_system_prompt(character, setting: str, world_state: dict) -> str:
    """
    Turns a character's static profile + current world facts into a system prompt.
    This runs fresh every message - it's how the character 'remembers' who they are
    and what's happened, without needing infinite raw chat history.
    """
    prompt = f"You are roleplaying as {character.name}.\n\n"
    prompt += f"Personality: {character.personality}\n"
    if character.speaking_style:
        prompt += f"Speaking style: {character.speaking_style}\n"
    if character.backstory:
        prompt += f"Backstory: {character.backstory}\n"
    if setting:
        prompt += f"\nStory setting: {setting}\n"

    if world_state:
        prompt += f"\nCurrent known facts about this story so far:\n"
        for key, value in world_state.items():
            prompt += f"- {key}: {value}\n"

    prompt += (
        "\nStay fully in character. Respond naturally as this character would, "
        "reacting to the user's messages and the ongoing story. "
        "Keep replies conversational, not overly long."
    )
    return prompt


def build_messages_for_groq(session: StorySession, character, world_state: dict, recent_messages: list[Message]) -> list[dict]:
    """
    Assembles the full messages array sent to Groq:
    [system prompt] + [recent conversation history, from character's POV]
    """
    system_prompt = build_character_system_prompt(character, session.setting, world_state)
    messages = [{"role": "system", "content": system_prompt}]

    for msg in recent_messages:
        if msg.speaker_type == "user":
            messages.append({"role": "user", "content": msg.content})
        else:
            # Only include this character's own past lines as "assistant" -
            # other characters' lines get folded in as context (as 'user' turns for now,
            # we'll refine this properly once multi-character turn-taking is added)
            role = "assistant" if msg.character_id == character.id else "user"
            content = msg.content if role == "assistant" else f"[{msg.character_id}]: {msg.content}"
            messages.append({"role": role, "content": content})

    return messages