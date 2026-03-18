"""Home Assistant TTS preview via aiohttp."""

import logging

import aiohttp

from . import config

logger = logging.getLogger(__name__)

_session: aiohttp.ClientSession | None = None


async def init_session() -> None:
    global _session
    _session = aiohttp.ClientSession()


def get_session() -> aiohttp.ClientSession:
    assert _session is not None, "Call init_session() first"
    return _session


async def close_session() -> None:
    global _session
    if _session:
        await _session.close()
        _session = None


async def preview_voice(voice: str, text: str) -> tuple[int, str]:
    """Call HA tts/speak with the given voice and return (status, body)."""
    assert _session is not None, "Call init_session() first"

    ha_url = config.get("ha_url")
    ha_token = config.get("ha_token")
    ha_tts_entity = config.get("ha_tts_entity")
    ha_media_player = config.get("ha_media_player")

    url = f"{ha_url}/api/services/tts/speak"
    headers = {
        "Authorization": f"Bearer {ha_token}",
        "Content-Type": "application/json",
    }
    payload = {
        "entity_id": ha_tts_entity,
        "media_player_entity_id": ha_media_player,
        "message": text,
        "options": {"voice": voice},
    }
    logger.info("TTS preview: voice=%s text=%s", voice, text[:80])
    async with _session.post(url, json=payload, headers=headers) as resp:
        body = await resp.text()
        logger.info("HA response: %s %s", resp.status, body[:200])
        return resp.status, body
