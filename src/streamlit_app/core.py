"""
Chat logic with no Streamlit in it.

Both the Streamlit UI (app.py) and the promptfoo provider
(evals/provider.py) import from here, so the code you test is the code
that runs in the app.
"""

from __future__ import annotations

import os
from collections.abc import Iterator

import ollama

# Where Ollama is listening. Override with an env var if it runs elsewhere,
# e.g. OLLAMA_HOST=http://192.168.1.50:11434 uv run streamlit-app
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# Model the app selects first. Supported out of the box:
#   llama3:latest  - 8B, fast, ~4.7 GB
#   qwen3.8:27b    - 27B, stronger but slower, ~18 GB
# Pick one without editing code: OLLAMA_MODEL=qwen3.8:27b uv run streamlit-app
SUPPORTED_MODELS = ["llama3:latest", "qwen3.8:27b"]
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", SUPPORTED_MODELS[0])
DEFAULT_SYSTEM_PROMPT = "You are a helpful assistant. Keep answers short and clear."
DEFAULT_TEMPERATURE = 0.7

Message = dict[str, str]


def make_client(host: str = OLLAMA_HOST) -> ollama.Client:
    """Create an Ollama client for the given host."""
    return ollama.Client(host=host)


def list_local_models(client: ollama.Client) -> list[str]:
    """Return the names of models already pulled to this machine."""
    try:
        resp = client.list()
        models = getattr(resp, "models", None) or resp.get("models", [])
        names = []
        for m in models:
            name = getattr(m, "model", None) or (m.get("model") or m.get("name"))
            if name:
                names.append(name)
        return sorted(names)
    except Exception:
        return []


def build_messages(system_prompt: str, history: list[Message]) -> list[Message]:
    """System prompt first, then the whole conversation so far."""
    return [{"role": "system", "content": system_prompt}, *history]


def stream_reply(
    client: ollama.Client,
    model: str,
    messages: list[Message],
    temperature: float = DEFAULT_TEMPERATURE,
    usage: dict[str, int] | None = None,
) -> Iterator[str]:
    """Yield the reply piece by piece as the local model generates it.

    Pass a dict as `usage` to have it filled with token counts once the
    stream finishes: {"prompt": ..., "completion": ..., "total": ...}.
    """
    stream = client.chat(
        model=model,
        messages=messages,
        stream=True,
        options={"temperature": temperature},
    )
    for chunk in stream:
        if usage is not None and _field(chunk, "done"):
            usage.update(token_usage(chunk))
        yield chunk["message"]["content"]


def _field(chunk, name: str):
    """Read a field from an ollama response object or a plain dict."""
    value = getattr(chunk, name, None)
    if value is None and isinstance(chunk, dict):
        value = chunk.get(name)
    return value


def token_usage(final_chunk) -> dict[str, int]:
    """Token counts from Ollama's last streamed chunk.

    Ollama reports them only on the chunk where done=True. `prompt_eval_count`
    can be missing or small when Ollama reuses a cached prompt prefix, so the
    prompt figure is "tokens Ollama actually processed", not the full context.
    """
    prompt = _field(final_chunk, "prompt_eval_count") or 0
    completion = _field(final_chunk, "eval_count") or 0
    return {"prompt": prompt, "completion": completion, "total": prompt + completion}


def get_reply(
    client: ollama.Client,
    model: str,
    messages: list[Message],
    temperature: float = DEFAULT_TEMPERATURE,
    usage: dict[str, int] | None = None,
) -> str:
    """Same call as the app makes, joined into one string (handy for evals)."""
    return "".join(stream_reply(client, model, messages, temperature, usage))
