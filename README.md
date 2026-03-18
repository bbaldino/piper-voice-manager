# Piper Voice Manager

A web UI for browsing, previewing, and selecting Piper TTS voices. Designed to work with [voice-orchestrator](https://github.com/bbaldino/voice-orchestrator) to control which voice is used for speech output.

## How it works

- Queries available voices from a Piper TTS server via the Wyoming protocol
- Previews voices directly in the browser (synthesizes audio via Piper and plays it inline)
- Optionally previews on a device (e.g. a tablet via DLNA) through Home Assistant's `tts/speak` service
- Pushes the selected voice to voice-orchestrator's API, which uses it for all subsequent TTS calls
- All settings are editable from the Settings page and persisted to disk

## Setup

### Docker

```sh
docker run -p 8000:8000 -v /path/to/data:/data --env-file .env ghcr.io/bbaldino/piper-voice-manager:latest
```

### Local

```sh
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.sample .env  # edit with your values
.venv/bin/python -m app.main
```

## Configuration

Environment variables provide initial defaults. All settings (except server bind options) can be changed at runtime via the Settings page.

### Required

| Variable | Default | Description |
|----------|---------|-------------|
| `PIPER_HOST` | | Wyoming Piper server host |
| `PIPER_PORT` | `10200` | Wyoming Piper server port |
| `ORCHESTRATOR_URL` | | voice-orchestrator API URL (e.g. `http://localhost:8100`) |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server port |
| `DATA_DIR` | `/data` | Directory for persisting settings |

### Optional (device preview)

These are only needed if you want the "Device" preview button, which plays audio on a media player via Home Assistant.

| Variable | Default | Description |
|----------|---------|-------------|
| `HA_URL` | | Home Assistant URL |
| `HA_TOKEN` | | HA long-lived access token |
| `HA_MEDIA_PLAYER` | | Target media player entity |
| `HA_TTS_ENTITY` | `tts.piper` | HA TTS entity |

