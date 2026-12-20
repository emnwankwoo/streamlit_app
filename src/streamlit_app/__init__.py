import sys
from pathlib import Path


def main() -> None:
    # Imported here so `import streamlit_app.core` (used by the promptfoo
    # provider) doesn't pull in Streamlit's CLI machinery.
    from streamlit.web import cli as stcli

    app = Path(__file__).resolve().parents[2] / "app.py"
    sys.argv = ["streamlit", "run", str(app)]
    sys.exit(stcli.main())
