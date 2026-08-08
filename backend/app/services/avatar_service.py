import urllib.parse


def generate_avatar_url(name: str, personality: str, backstory: str = "") -> str:
    """
    Builds a Pollinations.ai image URL from character details.
    No API key needed - Pollinations generates the image on-demand when the URL is loaded.
    """
    prompt = f"portrait of {name}, {personality}"
    if backstory:
        prompt += f", {backstory}"
    prompt += ", fantasy character portrait, detailed digital art, single character, centered"

    encoded_prompt = urllib.parse.quote(prompt)
    # fixed seed-less URL - Pollinations generates a new image per unique prompt+params combo
    return f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=512&height=512&nologo=true"