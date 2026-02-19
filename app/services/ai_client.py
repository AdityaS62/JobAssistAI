"""Centralized AI client — connects to Google Gemini via OpenAI-compatible API."""

import json
import re
from openai import AsyncOpenAI
from app.config import settings


def get_ai_client() -> AsyncOpenAI:
    """
    Return an AsyncOpenAI client configured for the Gemini API.
    Uses the OpenAI-compatible endpoint so all existing code works unchanged.
    """
    return AsyncOpenAI(
        api_key=settings.GEMINI_API_KEY,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )


# Default model names for Gemini
CHAT_MODEL = "gemini-2.0-flash"
EMBEDDING_MODEL = "text-embedding-004"


def extract_json(text: str) -> dict:
    """
    Extract JSON from an AI response that may be wrapped in markdown code fences.
    Handles: ```json {...} ```, ``` {...} ```, or raw JSON.
    """
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*\n?", "", text.strip(), flags=re.IGNORECASE)
    cleaned = re.sub(r"\n?```\s*$", "", cleaned.strip())
    return json.loads(cleaned)
