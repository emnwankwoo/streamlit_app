import sys
from pathlib import Path


def main() -> None:
    # Imported here so `import streamlit_app.core` (used by the promptfoo
    # provider) doesn't pull in Streamlit's CLI machinery.
    from streamlit.web import cli as stcli

    app = Path(__file__).resolve().parents[2] / "app.py"
    # Pass extra flags through, e.g. uv run streamlit-app --server.port 8502
    sys.argv = ["streamlit", "run", str(app), *sys.argv[1:]]
    sys.exit(stcli.main())
