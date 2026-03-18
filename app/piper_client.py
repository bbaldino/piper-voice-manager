"""Query available voices from a Wyoming Piper TTS server with caching."""

import io
import logging
import time
import wave

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.info import Describe, Info
from wyoming.tts import Synthesize, SynthesizeVoice

from . import config
from .models import Voice

logger = logging.getLogger(__name__)

_cache: list[Voice] | None = None
_cache_time: float = 0
_CACHE_TTL = 300  # 5 minutes


async def get_voices(force_refresh: bool = False) -> list[Voice]:
    """Return all available Piper voices, cached for 5 minutes."""
    global _cache, _cache_time

    now = time.monotonic()
    if not force_refresh and _cache is not None and (now - _cache_time) < _CACHE_TTL:
        return _cache

    host = config.get("piper_host")
    port = config.get("piper_port")

    voices: list[Voice] = []
    async with AsyncTcpClient(host, port) as client:
        await client.write_event(Describe().event())
        while True:
            event = await client.read_event()
            if event is None:
                break
            if Info.is_type(event.type):
                info = Info.from_event(event)
                for tts in info.tts:
                    for voice in tts.voices:
                        voices.append(Voice(
                            name=voice.name,
                            languages=list(voice.languages),
                            speakers=[s.name for s in voice.speakers]
                                     if voice.speakers else [],
                        ))
                break

    voices.sort(key=lambda v: v.name)
    _cache = voices
    _cache_time = time.monotonic()
    logger.info("Cached %d voices from Piper", len(voices))
    return voices


async def synthesize(voice_name: str, text: str) -> bytes:
    """Synthesize text with the given voice and return WAV bytes."""
    host = config.get("piper_host")
    port = config.get("piper_port")

    buf = io.BytesIO()
    wav_file = wave.open(buf, "wb")

    async with AsyncTcpClient(host, port) as client:
        voice = SynthesizeVoice(name=voice_name)
        await client.write_event(Synthesize(text=text, voice=voice).event())

        while True:
            event = await client.read_event()
            if event is None:
                break
            if AudioStart.is_type(event.type):
                audio_start = AudioStart.from_event(event)
                wav_file.setframerate(audio_start.rate)
                wav_file.setsampwidth(audio_start.width)
                wav_file.setnchannels(audio_start.channels)
            elif AudioChunk.is_type(event.type):
                chunk = AudioChunk.from_event(event)
                wav_file.writeframes(chunk.audio)
            elif AudioStop.is_type(event.type):
                break

    wav_file.close()
    return buf.getvalue()
