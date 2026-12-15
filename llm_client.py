import time
from typing import Type, TypeVar
from pydantic import BaseModel
from config import settings

T = TypeVar("T", bound=BaseModel)


def generate_structured(prompt: str, response_schema: Type[T]) -> T:
    """Call the Gemini API with structured Pydantic JSON output and automatic retries."""
    if not settings.GEMINI_API_KEY:
        raise ValueError(
            "GEMINI_API_KEY is not set. Add it to .env or run with --demo for offline mode."
        )

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    delays = [3, 6, 12, 24]
    last_err = None

    for attempt in range(len(delays) + 1):
        try:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.2,
                ),
            )
            return response_schema.model_validate_json(response.text)
        except Exception as exc:
            last_err = exc
            msg = str(exc)
            if attempt < len(delays) and ("503" in msg or "429" in msg or "UNAVAILABLE" in msg):
                time.sleep(delays[attempt])
                continue
            raise

    raise last_err
