"""Runtime-editable configuration.

Env vars provide defaults. UI overrides are persisted to a JSON file.
"""

import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

logger = logging.getLogger(__name__)

# Server bind settings (not editable at runtime)
HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8000"))

# Where to persist runtime settings
DATA_DIR = Path(os.environ.get("DATA_DIR", str(Path(__file__).resolve().parent.parent / "data")))
_SETTINGS_FILE = DATA_DIR / "settings.json"

# Keys that can be edited at runtime, with env var defaults
_DEFAULTS = {
    "piper_host": os.environ.get("PIPER_HOST", ""),
    "piper_port": int(os.environ.get("PIPER_PORT", "10200")),
    "ha_url": os.environ.get("HA_URL", ""),
    "ha_token": os.environ.get("HA_TOKEN", ""),
    "ha_media_player": os.environ.get("HA_MEDIA_PLAYER", ""),
    "ha_tts_entity": os.environ.get("HA_TTS_ENTITY", "tts.piper"),
    "orchestrator_url": os.environ.get("ORCHESTRATOR_URL", ""),
}

_overrides: dict = {}


def _load_overrides() -> None:
    global _overrides
    try:
        _overrides = json.loads(_SETTINGS_FILE.read_text())
        logger.info("Loaded settings from %s", _SETTINGS_FILE)
    except (FileNotFoundError, json.JSONDecodeError):
        _overrides = {}


def _save_overrides() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _SETTINGS_FILE.write_text(json.dumps(_overrides, indent=2))


def get(key: str) -> str | int:
    """Get a setting value. Overrides take precedence over env defaults."""
    if key in _overrides:
        return _overrides[key]
    return _DEFAULTS[key]


def get_all() -> dict:
    """Return all settings (defaults merged with overrides)."""
    return {k: get(k) for k in _DEFAULTS}


def update(settings: dict) -> None:
    """Update runtime settings and persist."""
    for key, value in settings.items():
        if key not in _DEFAULTS:
            continue
        # Coerce types to match defaults
        if isinstance(_DEFAULTS[key], int):
            value = int(value)
        _overrides[key] = value
    _save_overrides()


# Load on import
_load_overrides()
