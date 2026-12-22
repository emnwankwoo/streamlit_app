"""
promptfoo custom provider for the local chat app.

promptfoo calls `call_api` once per test case. It runs the same functions
the Streamlit UI runs (src/streamlit_app/core.py): same system prompt, same
message layout, same Ollama call. It also passes Ollama's token counts
back to promptfoo, so `Total Tokens` covers the replies, not just grading.
If you change the app's logic, the evals follow automatically.

Provider config (set under `config:` in promptfooconfig.yaml), all optional:
    model          Ollama model name          (default: core.DEFAULT_MODEL)
    temperature    float                      (default: core.DEFAULT_TEMPERATURE)
    system_prompt  str                        (default: core.DEFAULT_SYSTEM_PROMPT)
    host           Ollama URL                 (default: OLLAMA_HOST env / localhost)

Test vars it understands:
    history        earlier turns, as a list of {"role", "content"} dicts
                   (or a JSON string of the same), to test follow-up questions
"""

from __future__ import annotations

import json
import time
from typing import Any

import ollama

from streamlit_app import core


def _history(vars_: dict[str, Any]) -> list[core.Message]:
    raw = vars_.get("history") or []
    if isinstance(raw, str):
        raw = json.loads(raw)
    return list(raw)


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict:
    cfg = options.get("config") or {}
    vars_ = (context or {}).get("vars") or {}

    model = cfg.get("model", core.DEFAULT_MODEL)
    temperature = float(cfg.get("temperature", core.DEFAULT_TEMPERATURE))
    system_prompt = cfg.get("system_prompt", core.DEFAULT_SYSTEM_PROMPT)
    client = core.make_client(cfg.get("host", core.OLLAMA_HOST))

    history = _history(vars_) + [{"role": "user", "content": prompt}]
    messages = core.build_messages(system_prompt, history)

    usage: dict[str, int] = {}
    started = time.perf_counter()
    try:
        output = core.get_reply(client, model, messages, temperature, usage)
    except ollama.ResponseError as e:
        if e.status_code == 404:
            return {"error": f"Model '{model}' isn't installed. Run: ollama pull {model}"}
        return {"error": f"Ollama returned an error: {e.error}"}
    except Exception as e:  # connection refused, timeouts, etc.
        return {"error": f"Couldn't reach Ollama ({type(e).__name__}: {e})"}

    return {
        "output": output,
        # promptfoo adds these up into the "Total Tokens" line and shows them
        # per test in `promptfoo view`.
        "tokenUsage": usage or {"prompt": 0, "completion": 0, "total": 0},
        "metadata": {
            "model": model,
            "temperature": temperature,
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
        },
    }
