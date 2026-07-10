from groq import Groq
from app.config import settings

client = Groq(api_key=settings.GROQ_API_KEY)

def generate_reply(messages: list[dict], model: str = None, temperature: float = 0.9) -> str:
    """
    messages: list of {"role": "system"|"user"|"assistant", "content": str}
    """
    response = client.chat.completions.create(
        model=model or settings.MODEL_NAME,
        messages=messages,
        temperature=temperature,
        max_tokens=1024,
    )
    return response.choices[0].message.content


def generate_structured(messages: list[dict], model: str = None) -> str:
    """
    Used for utility tasks like world-state extraction and summarization.
    Uses the faster/cheaper model and low temperature for consistency.
    """
    response = client.chat.completions.create(
        model=model or settings.FAST_MODEL_NAME,
        messages=messages,
        temperature=0.2,
        max_tokens=512,
    )
    return response.choices[0].message.content