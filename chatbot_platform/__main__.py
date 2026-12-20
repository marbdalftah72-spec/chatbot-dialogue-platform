"""Allow `python -m chatbot_platform ...`."""
from .cli import main
if __name__ == "__main__":
    raise SystemExit(main())
