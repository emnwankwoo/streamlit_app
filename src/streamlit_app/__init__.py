import sys
from pathlib import Path

from streamlit.web import cli as stcli


def main() -> None:
    app = Path(__file__).resolve().parents[2] / "app.py"
    # Pass extra flags through, e.g. uv run streamlit-app --server.port 8502
    sys.argv = ["streamlit", "run", str(app), *sys.argv[1:]]
    sys.exit(stcli.main())
