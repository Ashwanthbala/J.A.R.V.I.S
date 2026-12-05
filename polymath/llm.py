import json
import requests
from .config import OLLAMA_BASE_URL, OLLAMA_MODEL, REQUEST_TIMEOUT

SYSTEM_PROMPT = """You are Jarvis, a careful personal learning tutor. Analyze only the supplied article metadata and excerpt. Do not invent facts or imply you read the full linked article. If the excerpt is insufficient, say so. Separate reported facts from interpretation. Explain foundational concepts in accessible language. Return valid JSON only."""

SCHEMA = {
    "type": "object",
    "properties": {
        "headline_summary": {"type": "string"},
        "what_happened": {"type": "string"},
        "why_it_matters": {"type": "string"},
        "categories": {"type": "array", "items": {"type": "string"}},
        "static_connections": {"type": "array", "items": {"type": "string"}},
        "key_concepts": {"type": "array", "items": {"type": "string"}},
        "questions": {"type": "array", "items": {"type": "string"}},
        "confidence_note": {"type": "string"}
    },
    "required": ["headline_summary", "what_happened", "why_it_matters", "categories", "static_connections", "key_concepts", "questions", "confidence_note"]
}


def check_ollama():
    response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=10)
    response.raise_for_status()
    models = [m.get("name", "") for m in response.json().get("models", [])]
    if not any(name == OLLAMA_MODEL or name.startswith(OLLAMA_MODEL + ":") for name in models):
        raise RuntimeError(f"Model '{OLLAMA_MODEL}' is not installed. Available models: {models or 'none'}")
    return models


def analyze(article):
    prompt = f"""Analyze this news item for a balanced polymath learner.

Title: {article['title']}
Source: {article['source']}
Published: {article['published'] or 'Not supplied'}
URL: {article['url']}
Feed excerpt (may be incomplete): {article['summary'][:3500]}

Instructions:
- Use 2-4 relevant categories from: science_technology, geography_environment, history_civilization, economics_finance, politics_geopolitics, engineering_industry.
- Connect the event to 2-4 foundational/static concepts. Explain the connection, not just list subjects.
- Give 2 useful questions for active recall.
- Never fabricate missing details. Mention limitations in confidence_note.
- Return JSON matching the requested schema."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        "format": SCHEMA,
        "stream": False,
        "options": {"temperature": 0.2}
    }
    response = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=REQUEST_TIMEOUT)
    response.raise_for_status()
    content = response.json().get("message", {}).get("content", "")
    return json.loads(content)
