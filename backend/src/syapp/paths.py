from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent

SRC_DIR = PACKAGE_DIR.parent

BACKEND_DIR = SRC_DIR.parent

ROOT_DIR = BACKEND_DIR.parent

STATIC_DIR = PACKAGE_DIR / "static"
TEMPLATES_DIR = PACKAGE_DIR / "templates"

EVENTS_DIR = ROOT_DIR / "events"
ENV_FILE = ROOT_DIR / ".env"