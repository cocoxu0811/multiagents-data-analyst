"""Shared LLM instance factory."""

from __future__ import annotations

from functools import lru_cache

from langchain_openai import ChatOpenAI

from app.config import get_settings


@lru_cache
def get_llm(temperature: float = 0.0) -> ChatOpenAI:
    settings = get_settings()
    return ChatOpenAI(
        model=settings.minimax_model,
        base_url=settings.minimax_base_url,
        api_key=settings.minimax_api_key,
        temperature=temperature,
        max_tokens=4096,
        timeout=60,
        max_retries=1,
    )
