"""
Local chat app: Streamlit + Ollama.

Setup:
    1. Install Ollama from https://ollama.com and start it (the desktop app,
       or `ollama serve` in a terminal).
    2. Pull a model:            ollama pull llama3:latest   (or qwen3.8:27b)
    3. Install Python packages: pip install streamlit ollama
    4. Run the app:             streamlit run app.py

Everything runs on your machine. No API key, nothing sent to the cloud.
"""

import os

import ollama
import streamlit as st

# Where Ollama is listening. Override with an env var if it runs elsewhere,
# e.g. OLLAMA_HOST=http://192.168.1.50:11434 streamlit run app.py
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# Model the sidebar selects first. Supported out of the box:
#   llama3:latest  - 8B, fast, ~4.7 GB
#   qwen3.8:27b    - 27B, stronger but slower, ~18 GB
# Pick one without editing code: OLLAMA_MODEL=qwen3.8:27b streamlit run app.py
SUPPORTED_MODELS = ["llama3:latest", "qwen3.8:27b"]
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", SUPPORTED_MODELS[0])


@st.cache_resource
def get_client() -> ollama.Client:
    """Create the Ollama client once and reuse it across reruns."""
    return ollama.Client(host=OLLAMA_HOST)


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


def stream_llm(client, model, messages, temperature):
    """Yield the reply piece by piece as the local model generates it."""
    stream = client.chat(
        model=model,
        messages=messages,
        stream=True,
        options={"temperature": temperature},
    )
    for chunk in stream:
        yield chunk["message"]["content"]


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
        value="You are a helpful assistant. Keep answers short and clear.",
        height=100,
    )
    temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.1)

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
    payload = [{"role": "system", "content": system_prompt}] + st.session_state.messages

    with st.chat_message("assistant"):
        try:
            reply = st.write_stream(
                stream_llm(client, model, payload, temperature)
            )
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
