from app.models.entities import StorySession, Message


def build_character_system_prompt(character, setting: str, world_state: dict, relevant_memories: list[str]) -> str:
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

    if relevant_memories:
        prompt += f"\nRelevant memories from earlier in this story (may be from a while ago):\n"
        for mem in relevant_memories:
            prompt += f"- {mem}\n"

    prompt += (
        "\nStay fully in character. Respond naturally as this character would, "
        "reacting to the user's messages and the ongoing story. "
        "Keep replies conversational, not overly long."
    )
    return prompt


def build_messages_for_groq(session: StorySession, character, world_state: dict, recent_messages: list[Message], relevant_memories: list[str] = None) -> list[dict]:
    system_prompt = build_character_system_prompt(character, session.setting, world_state, relevant_memories or [])
    messages = [{"role": "system", "content": system_prompt}]

    for msg in recent_messages:
        if msg.speaker_type == "user":
            messages.append({"role": "user", "content": msg.content})
        elif msg.speaker_type == "narrator":
            messages.append({"role": "user", "content": f"[Narrator]: {msg.content}"})
        else:
            if msg.character_id == character.id:
                messages.append({"role": "assistant", "content": msg.content})
            else:
                other_name = next((c.name for c in session.characters if c.id == msg.character_id), "Someone")
                messages.append({"role": "user", "content": f"[{other_name} said]: {msg.content}"})

    return messages