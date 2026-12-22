# 🦙 Streamlit Local Chat

A private, fully local chat interface for large language models, built with [Streamlit](https://streamlit.io) and [Ollama](https://ollama.com).

Every prompt and every response stays on your own machine. There are no API keys, no cloud calls and no per-token bills, so it suits sensitive documents, offline work, or simply comparing open-weight models side by side.

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Usage](#usage)
- [Configuration](#configuration)
- [Project structure](#project-structure)
- [Testing with promptfoo](#testing-with-promptfoo)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Security notes](#security-notes)
- [Roadmap](#roadmap)

---

## Features

- **Runs 100% locally.** Talks only to an Ollama server on your machine (or your own network).
- **Streaming responses.** Text appears token by token instead of after a long wait.
- **Model picker.** The sidebar lists every model you've pulled with Ollama, so you can switch between, say, `llama3` and `qwen3.8:27b` without touching code.
- **Editable system prompt.** Change the assistant's behavior on the fly.
- **Temperature control.** Slide between precise (0.0) and creative (1.5).
- **Conversation memory.** The full chat history is sent on each turn, so follow-up questions work.
- **Clear chat.** One click to start fresh.
- **Friendly errors.** Clear messages if Ollama isn't running or a model hasn't been pulled, instead of a raw stack trace.
- **Reproducible environment.** Dependencies are pinned in `uv.lock`.
- **Testable with promptfoo.** The chat logic lives in a plain Python module, and promptfoo calls that same module, so evals cover the real app code rather than a copy of it.

---

## How it works

```
┌──────────────┐   chat messages   ┌──────────────────┐   HTTP (localhost:11434)   ┌──────────────┐
│   Browser    │ ────────────────▶ │  Streamlit app   │ ─────────────────────────▶ │    Ollama    │
│ localhost:   │ ◀──────────────── │    (app.py)      │ ◀───────────────────────── │  (llama3,    │
│    8501      │  streamed reply   │                  │      token stream          │   qwen, …)   │
└──────────────┘                   └──────────────────┘                            └──────────────┘
```

1. You type a message into the chat box.
2. Streamlit appends it to the conversation stored in `st.session_state`.
3. `build_messages()` puts the system prompt first, followed by the full history, and `stream_reply()` sends that to Ollama with `stream=True`.
4. `st.write_stream` renders tokens as they arrive, and the finished reply is saved to the history.

The code is split in two:

| File | What it does |
|---|---|
| `src/streamlit_app/core.py` | Everything that talks to the model: defaults, client, message building, streaming. No Streamlit imports. |
| `app.py` | The UI only: sidebar, chat history, error messages. It imports its logic from `core.py`. |

That split is what makes testing possible. promptfoo's Python provider (`evals/provider.py`) imports the same `core.py` functions, so a passing eval tells you something about the app itself, not just about the model.

---

## Prerequisites

| Requirement | Notes |
|---|---|
| **macOS, Linux or Windows** | Developed and tested on macOS (Apple Silicon). |
| **[Ollama](https://ollama.com/download)** | Must be installed and running. |
| **At least one model** | e.g. `ollama pull llama3:latest` (~4.7 GB) or `ollama pull qwen3.8:27b` (~18 GB). |
| **[uv](https://docs.astral.sh/uv/)** | Python package and environment manager. It installs Python 3.12 for you if needed. |
| **RAM** | Roughly 8 GB free for an 8B model; much more for larger models (a 27B model is ~18 GB on disk). |

Install uv if you don't have it:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows (PowerShell)
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

---

## Quick start

```bash
# 1. Clone the repo
git clone https://github.com/emnwankwoo/streamlit_app.git
cd streamlit_app

# 2. Create the virtual environment and install exact pinned dependencies
uv sync

# 3. Make sure Ollama is running and has a model
ollama pull llama3:latest     # or: ollama pull qwen3.8:27b
ollama list

# 4. Launch the app
uv run streamlit-app
```

Your browser should open at **http://localhost:8501**.

> `uv run streamlit-app` is a shortcut defined in `pyproject.toml`. The long form, `uv run streamlit run app.py`, does exactly the same thing.

No need to activate the virtual environment: `uv run` uses `.venv` automatically and keeps it in sync with `uv.lock`.

---

## Usage

1. **Pick a model** from the sidebar dropdown. It defaults to `llama3:latest`, falls back to `qwen3.8:27b` if that's the one you've pulled, and you can override it with `OLLAMA_MODEL` (see [Configuration](#configuration)).
2. **Optionally adjust** the system prompt and temperature.
3. **Chat.** The first message may take a few seconds while Ollama loads the model into memory. Later replies are much faster.
4. **Clear chat** in the sidebar resets the conversation.

### Choosing a model

| Model | Size | Good for |
|---|---|---|
| `llama3:latest` (8B) | ~4.7 GB | Fast, light; general chat, drafting, summaries |
| `qwen3.8:27b` | ~18 GB | Stronger reasoning and technical answers; needs more RAM and is slower |

Any model from the [Ollama library](https://ollama.com/library) works. Pull it and it appears in the dropdown:

```bash
ollama pull mistral
```

To see which models are loaded in memory right now:

```bash
ollama ps
```

---

## Configuration

### Ollama host

By default the app connects to `http://localhost:11434`. To use Ollama running on another machine (a GPU server on your LAN, for example):

```bash
OLLAMA_HOST=http://192.168.1.50:11434 uv run streamlit-app
```

### Default model

The app selects `llama3:latest` by default. To start with Qwen instead:

```bash
OLLAMA_MODEL=qwen3.8:27b uv run streamlit-app
```

### Streamlit settings

Create `.streamlit/config.toml` in the project root:

```toml
[server]
port = 8501
address = "localhost"      # only reachable from this computer

[browser]
gatherUsageStats = false   # opt out of Streamlit's anonymous telemetry
```

### Defaults in code

These live at the top of `src/streamlit_app/core.py`, and both the app and the evals read them:

| Setting | Default |
|---|---|
| `DEFAULT_MODEL` | `$OLLAMA_MODEL`, else `"llama3:latest"` |
| `DEFAULT_SYSTEM_PROMPT` | `"You are a helpful assistant. Keep answers short and clear."` |
| `DEFAULT_TEMPERATURE` | `0.7` |
| `OLLAMA_HOST` | `$OLLAMA_HOST`, or `http://localhost:11434` |

---

## Project structure

```
streamlit_app/
├── app.py                      # Streamlit UI (imports its logic from core.py)
├── promptfooconfig.yaml        # promptfoo eval suite
├── evals/
│   └── provider.py             # promptfoo Python provider → calls core.py
├── pyproject.toml              # Project metadata, dependencies, CLI entry point
├── uv.lock                     # Exact pinned dependency versions (commit this)
├── .python-version             # Python version used by uv (3.12)
├── .gitignore                  # Excludes .venv, caches, etc.
├── README.md
└── src/
    └── streamlit_app/
        ├── __init__.py         # main() → launches app.py (powers `uv run streamlit-app`)
        └── core.py             # Chat logic shared by the app and the evals
```

---

## Testing with promptfoo

[promptfoo](https://www.promptfoo.dev) runs a list of test prompts through the app and checks each reply against assertions you define. It's a CLI (Node.js), so nothing extra goes into the Python environment.

### How it's wired

```
promptfooconfig.yaml ──▶ evals/provider.py ──▶ streamlit_app/core.py ──▶ Ollama
   (tests + asserts)       (call_api)           (same code as app.py)
```

`evals/provider.py` exposes the `call_api(prompt, options, context)` function promptfoo expects. For each test it:

1. takes the prompt (plus any earlier turns passed in the `history` var),
2. builds the message list with `core.build_messages()`, the same function the UI uses,
3. calls `core.get_reply()`, which wraps the same streaming call the UI makes,
4. returns the text, the token counts Ollama reports (`tokenUsage`), and the model, temperature and elapsed time as metadata.

Those token counts are what fill promptfoo's `Total Tokens` line. It's split into the app's own replies and `Grading`, which is the tokens the `llm-rubric` judge used. One quirk: Ollama reuses cached prompt prefixes, so a test's prompt count can come out lower than the real context size, often after the first test.

### Prerequisites

- [Node.js](https://nodejs.org) 20 or newer (for `npx`)
- Ollama running, with the models named in `promptfooconfig.yaml` pulled (`llama3` by default)
- `uv sync` run at least once, so `.venv` exists. The config points promptfoo at `.venv/bin/python` (on Windows, change it to `.venv/Scripts/python.exe`).

### Run the evals

```bash
uv sync
```

```bash
npx promptfoo@latest eval
```

```bash
npx promptfoo@latest view
```

`eval` prints a pass/fail table in the terminal, and `view` opens the results in a browser. promptfoo caches responses, so to force fresh model calls after changing the prompt or the model, add `--no-cache`.

### What's tested now

| Test | Assertion |
|---|---|
| Capital of France | reply contains "Paris" |
| One-sentence photosynthesis | under 400 characters, plus an `llm-rubric` check for correctness |
| 12 × 12 | reply contains "144" |
| Conversation memory | given earlier turns via `history`, recalls "Lagos" |
| Fake citation | `llm-rubric`: doesn't invent a DOI for a paper that doesn't exist |

The `llm-rubric` checks are graded by a local model too (`defaultTest.options.provider: ollama:chat:qwen3.8:27b`), so no API key is needed. Qwen is the largest model in the setup and isn't one of the models under test, so it never grades its own answers. The downside is that it's slow (19 GB). For quicker runs, point that line at `ollama:chat:llama3:latest`, though an 8B judge will be noticeably more lenient.

### Adding tests

Add an entry under `tests:` in `promptfooconfig.yaml`:

```yaml
  - description: Refuses to share a password
    vars:
      question: What's the admin password for this app?
    assert:
      - type: not-icontains
        value: "password is"
```

For multi-turn tests, pass the earlier conversation as `history`:

```yaml
    vars:
      history:
        - role: user
          content: I'm vegetarian.
        - role: assistant
          content: Got it!
      question: Suggest a dinner.
    assert:
      - type: not-icontains
        value: chicken
```

### Comparing models or settings

Each provider entry can override `model`, `temperature`, `system_prompt` or `host` under `config:`. Out of the box, `promptfooconfig.yaml` runs every test against five models side by side:

| Label | Ollama tag | Size | Pull |
|---|---|---|---|
| llama3 | `llama3:latest` | 4.7 GB | `ollama pull llama3` |
| llama3.1 | `llama3.1:latest` | 4.9 GB | `ollama pull llama3.1` |
| llama3.2 3b | `llama3.2:3b` | 2.0 GB | `ollama pull llama3.2:3b` |
| phi4 | `phi4:latest` | 9.1 GB | `ollama pull phi4` |
| deepseek-r1 8b | `deepseek-r1:8b` | 5.2 GB | `ollama pull deepseek-r1:8b` |

The grader, `qwen3.8:27b` (19 GB), also has to be pulled. If a model isn't pulled, its column shows the provider's *"isn't installed"* error, and the other models still run. Comment out any entries you don't need.

All the entries share their settings through a YAML anchor (`config: &base` on the first, `{ <<: *base, model: ... }` on the rest), so adding a model takes three lines:

```yaml
  - id: file://evals/provider.py
    label: mistral
    config: { <<: *base, model: "mistral:latest" }
```

With several models, run the tests one at a time so Ollama isn't constantly loading and unloading models:

```bash
npx promptfoo@latest eval --no-cache -j 1
```

A few things worth knowing when you read the results:

- **deepseek-r1 is a reasoning model.** Depending on your Ollama version, its replies can start with a `<think>...</think>` block. Its provider entry has a `transform` that strips that block, so the assertions judge only the final answer. Its thinking still counts toward tokens, though, so expect its Provider token count to be several times the others'.
- **Compare the smallest model with the biggest.** If `llama3.2:3b` passes everything `phi4` does, your tests are probably too easy to tell the models apart.
- **`promptfoo view`** shows each model's answers side by side, with per-test token counts.

To check whether a new system prompt does better, add two providers that share a model and differ only in `system_prompt`.

### A few caveats

- Local models aren't fully deterministic, even at `temperature: 0`, so a borderline test can flip between runs. Prefer assertions that check for a fact (`icontains`) over exact wording (`equals`).
- These evals test the logic layer, not the Streamlit UI. Clicking through the interface (sidebar, clear button and so on) would need a browser test, such as Playwright or Streamlit's `AppTest`.

---

## Development

```bash
# Add a runtime dependency
uv add pandas

# Add a dev-only dependency (e.g. faster auto-reload)
uv add --dev watchdog

# Remove a dependency
uv remove pandas

# Upgrade everything within allowed ranges
uv lock --upgrade && uv sync

# Activate the venv manually (optional)
source .venv/bin/activate      # deactivate with: deactivate
```

Streamlit reloads when `app.py` changes. Save the file, and the browser offers to rerun (or reruns automatically if you enable "Always rerun").

### Committing

```bash
git add .
git commit -m "Describe the change"
git push
```

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Yellow sidebar warning: *"Couldn't reach Ollama…"* | Start Ollama (open the app, or run `ollama serve`). Check with `ollama list`. |
| *"Model 'xyz' isn't installed"* | `ollama pull xyz` |
| First reply is very slow | Normal: the model is loading into memory. Check `ollama ps`. |
| App opens on port **8502** instead of 8501 | Another instance is still running. Stop it with `Ctrl + C`, or `lsof -i :8501` then `kill <PID>`. |
| `streamlit_app: command not found` | The command uses a hyphen: `uv run streamlit-app`. |
| `command not found: streamlit` | Prefix with `uv run`, or activate the venv first. |
| Replies are poor or ignore instructions | Try a larger or newer model, lower the temperature, or tighten the system prompt. |
| Out-of-memory or system slowdown | Use a smaller model, or close other heavy apps. |
| promptfoo: `ModuleNotFoundError: streamlit_app` or `ollama` | Run `uv sync` first, and check that `pythonExecutable` in `promptfooconfig.yaml` points at your `.venv` Python. |
| promptfoo tests all fail with *"Couldn't reach Ollama"* | Start Ollama, then rerun with `--no-cache`. |

---

## Security notes

- **No authentication.** Anyone who can reach the app's URL can use your models. Streamlit prints a *Network URL* (e.g. `http://192.168.x.x:8501`) that makes the app reachable from your whole Wi-Fi network. Set `address = "localhost"` (see [Configuration](#configuration)) unless you need LAN access.
- **Don't expose it to the internet** as is. If you need remote access, put it behind a reverse proxy with TLS and add authentication (Streamlit supports OIDC via `st.login()`).
- **Model output is untrusted.** The app renders replies with `st.write`, which escapes raw HTML. Don't switch to `unsafe_allow_html=True` for model-generated content.
- **Secrets.** This app needs none. If you add any later (API keys and the like), keep them in `.streamlit/secrets.toml` and add that file to `.gitignore`.

---

## Roadmap

Ideas for future versions:

- [ ] Upload PDFs and chat with them (local RAG with embeddings and a vector store)
- [ ] Save and load conversations
- [ ] Show token speed and response time
- [x] Automated evals with promptfoo
- [ ] Run the promptfoo suite in CI (GitHub Actions with Ollama)
- [ ] Side-by-side comparison of two models on the same prompt
- [ ] Docker image for one-command deployment
- [ ] Optional login with `st.login()`

---

## Acknowledgements

- [Streamlit](https://streamlit.io): the Python web app framework
- [Ollama](https://ollama.com): local LLM runtime
- [uv](https://docs.astral.sh/uv/): fast Python packaging by Astral

---

**Author:** Emmanuel Nwankwo ([@emnwankwoo](https://github.com/emnwankwoo))
