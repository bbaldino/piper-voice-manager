from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

import aiohttp
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import config, ha_client, piper_client
from .models import PreviewRequest, SelectedVoice

logger = logging.getLogger(__name__)

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await ha_client.init_session()
    yield
    await ha_client.close_session()


app = FastAPI(title="Piper Voice Manager", lifespan=lifespan)

BASE_DIR = Path(__file__).parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# ── Pages ────────────────────────────────────────────────────────────────────


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/settings", response_class=HTMLResponse)
async def settings_page(request: Request):
    return templates.TemplateResponse("settings.html", {
        "request": request,
        "settings": config.get_all(),
    })


# ── API ──────────────────────────────────────────────────────────────────────


@app.get("/api/voices")
async def api_voices():
    try:
        voices = await piper_client.get_voices()
        return [v.model_dump() for v in voices]
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=502)


@app.post("/api/preview")
async def api_preview(req: PreviewRequest):
    """Preview a voice by synthesizing directly via Piper and returning WAV audio."""
    try:
        wav_bytes = await piper_client.synthesize(req.voice, req.text)
        return Response(content=wav_bytes, media_type="audio/wav")
    except Exception as e:
        logger.exception("Browser preview failed")
        return JSONResponse({"error": str(e)}, status_code=502)


@app.post("/api/preview-device")
async def api_preview_device(req: PreviewRequest):
    """Preview a voice by playing on a device via Home Assistant."""
    ha_url = config.get("ha_url")
    if not ha_url:
        return JSONResponse({"error": "Home Assistant not configured"}, status_code=400)
    status, body = await ha_client.preview_voice(req.voice, req.text)
    if status >= 400:
        return JSONResponse({"error": body}, status_code=status)
    return {"ok": True}


@app.get("/api/selected")
async def api_get_selected():
    orchestrator_url = config.get("orchestrator_url")
    if not orchestrator_url:
        return {"voice": None}
    timeout = aiohttp.ClientTimeout(total=3)
    try:
        async with ha_client.get_session().get(
            f"{orchestrator_url}/voice",
            timeout=timeout,
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {"voice": data.get("voice") or None}
    except Exception as e:
        logger.warning("Could not query orchestrator for current voice: %s", e)
    return {"voice": None}


@app.post("/api/selected")
async def api_set_selected(req: SelectedVoice):
    orchestrator_url = config.get("orchestrator_url")
    if not orchestrator_url:
        return JSONResponse(
            {"error": "Orchestrator URL not configured"}, status_code=400,
        )
    timeout = aiohttp.ClientTimeout(total=5)
    try:
        async with ha_client.get_session().post(
            f"{orchestrator_url}/voice",
            json={"voice": req.voice},
            timeout=timeout,
        ) as resp:
            if resp.status >= 400:
                body = await resp.text()
                return JSONResponse({"error": body}, status_code=resp.status)
    except Exception as e:
        logger.warning("Could not push voice to orchestrator: %s", e)
        return JSONResponse({"error": str(e)}, status_code=502)

    return {"voice": req.voice}


@app.get("/api/settings")
async def api_get_settings():
    return config.get_all()


@app.post("/api/settings")
async def api_set_settings(request: Request):
    data = await request.json()
    config.update(data)
    return config.get_all()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=config.HOST, port=config.PORT)
