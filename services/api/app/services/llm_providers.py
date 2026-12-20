from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings


class LLMProviderError(RuntimeError):
    pass


def generate_text_with_provider(prompt: str, *, system_instruction: str = "") -> tuple[str, str]:
    """
    Configurable LLM provider abstraction supporting:
    - mock (default, zero external data egress)
    - gemini (Google Generative Language REST API)
    - openai (OpenAI Chat Completions REST API)
    - local (Ollama local model endpoint)

    SAFETY GATE: External providers (gemini, openai) are strictly blocked unless
    ALLOW_EXTERNAL_AI_FOR_PHI=true is explicitly set in environment configuration.
    """
    settings = get_settings()
    provider = (settings.AI_PROVIDER or "mock").lower()

    if provider == "mock":
        return "", "mock"

    if provider in ("gemini", "openai") and not settings.ALLOW_EXTERNAL_AI_FOR_PHI:
        # Fail closed to mock so PHI is never sent externally without authorization
        return "", "mock_phi_gate_blocked"

    if provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise LLMProviderError("GEMINI_API_KEY is not configured.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
        body: dict[str, Any] = {
            "contents": [{"parts": [{"text": prompt}]}],
        }
        if system_instruction:
            body["systemInstruction"] = {"parts": [{"text": system_instruction}]}
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, params={"key": settings.GEMINI_API_KEY}, json=body)
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return text, f"gemini:{settings.GEMINI_MODEL}"

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise LLMProviderError("OPENAI_API_KEY is not configured.")
        url = "https://api.openai.com/v1/chat/completions"
        messages = []
        if system_instruction:
            messages.append({"role": "system", "content": system_instruction})
        messages.append({"role": "user", "content": prompt})
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                url,
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={"model": settings.OPENAI_MODEL, "messages": messages, "temperature": 0.1},
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"], f"openai:{settings.OPENAI_MODEL}"

    if provider == "local":
        url = f"{settings.LOCAL_LLM_BASE_URL.rstrip('/')}/api/generate"
        full_prompt = f"{system_instruction}\n\n{prompt}" if system_instruction else prompt
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, json={"model": settings.LOCAL_LLM_MODEL, "prompt": full_prompt, "stream": False})
            resp.raise_for_status()
            return resp.json().get("response", ""), f"local:{settings.LOCAL_LLM_MODEL}"

    return "", "mock"
