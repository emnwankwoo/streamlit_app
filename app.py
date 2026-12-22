"""
Local chat app: Streamlit + Ollama.

Run it with:
    uv sync
    uv run streamlit-app        # or: uv run streamlit run app.py

The model-calling logic lives in src/streamlit_app/core.py so that promptfoo
(see evals/) can test exactly the same code the UI uses. This file only
handles the interface.

Pull a model first: ollama pull llama3:latest   (or qwen3.8:27b)

Everything runs on your machine. No API key, nothing sent to the cloud.
"""

import ollama
import streamlit as st

from streamlit_app.core import (
    DEFAULT_MODEL,
    DEFAULT_SYSTEM_PROMPT,
    DEFAULT_TEMPERATURE,
    OLLAMA_HOST,
    SUPPORTED_MODELS,
    build_messages,
    list_local_models,
    make_client,
    stream_reply,
)


@st.cache_resource
def get_client() -> ollama.Client:
    """Create the Ollama client once and reuse it across reruns."""
    return make_client(OLLAMA_HOST)


# ---------------------------------------------------------------- page setup
st.set_page_config(page_title="Local Chat", page_icon="🦙")
st.title("🦙 Local Chat with Ollama")

client = get_client()

# ------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Settings")

    available = list_local_models(client)
    if available:
        # Exact tag first, then any supported model that's pulled, then the first one.
        preferred = [DEFAULT_MODEL] + [m for m in SUPPORTED_MODELS if m != DEFAULT_MODEL]
        default_idx = next(
            (available.index(m) for m in preferred if m in available), 0
        )
        model = st.selectbox("Model", available, index=default_idx)
    else:
        st.warning(
            f"Couldn't reach Ollama at {OLLAMA_HOST}, or no models are pulled yet."
        )
        model = st.text_input("Model", value=DEFAULT_MODEL)
        st.caption("Pull one first: `ollama pull " + " ` or `ollama pull ".join(SUPPORTED_MODELS) + "`")

    system_prompt = st.text_area(
        "System prompt",
        value=DEFAULT_SYSTEM_PROMPT,
        height=100,
    )
    temperature = st.slider("Temperature", 0.0, 1.5, DEFAULT_TEMPERATURE, 0.1)

    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

# ---------------------------------------------------------------- chat state
if "messages" not in st.session_state:
    st.session_state.messages = []

for m in st.session_state.messages:
    st.chat_message(m["role"]).write(m["content"])

# ------------------------------------------------------------------ chat loop
if prompt := st.chat_input("Ask something"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    # The system prompt goes first; the model sees the whole history every turn.
    payload = build_messages(system_prompt, st.session_state.messages)

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(stream_reply(client, model, payload, temperature))
        except ollama.ResponseError as e:
            reply = None
            if e.status_code == 404:
                st.error(f"Model '{model}' isn't installed. Run: ollama pull {model}")
            else:
                st.error(f"Ollama returned an error: {e.error}")
        except Exception as e:
            reply = None
            st.error(
                f"Couldn't connect to Ollama at {OLLAMA_HOST}. "
                f"Is it running? ({type(e).__name__})"
            )

    if reply:
        st.session_state.messages.append({"role": "assistant", "content": reply})
