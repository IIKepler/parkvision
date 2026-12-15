"""Run with uvicorn inference_service.api:app (one worker per model)."""

import asyncio
import os
import secrets
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from .detector import Detector
from .protocol import MAX_JPEG


@asynccontextmanager
async def lifespan(app):
    token = os.environ.get("PARKVISION_ONNX_TOKEN", "")
    if not token or not token.isascii() or not token.isprintable() or token != token.strip():
        raise RuntimeError("Configura PARKVISION_ONNX_TOKEN con un secreto ASCII.")
    app.state.authorization = ("Bearer " + token).encode("ascii")
    app.state.detector = Detector(
        os.environ["PARKVISION_ONNX_MODEL"], os.getenv("PARKVISION_ONNX_PROVIDER", "CPUExecutionProvider")
    )
    app.state.lock = asyncio.Lock()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/health")
async def health():
    return {"ready": True, "provider": app.state.detector.session.get_providers()[0]}


@app.post("/detect")
async def detect(request: Request):
    auth = request.headers.get("authorization", "").encode("latin-1")
    if not secrets.compare_digest(auth, app.state.authorization):
        raise HTTPException(401, "Autenticación requerida.")
    if request.headers.get("content-type") != "image/jpeg":
        raise HTTPException(415, "Se requiere image/jpeg.")
    try:
        sequence = int(request.headers["x-frame-id"])
        size = int(request.headers["x-image-size"])
        if sequence < 0 or size not in (640, 960, 1280):
            raise ValueError
    except (KeyError, ValueError):
        raise HTTPException(400, "Fotograma o tamaño inválidos.") from None
    if app.state.lock.locked():
        raise HTTPException(503, "Detector ocupado.")
    async with app.state.lock:
        body = bytearray()
        try:
            async with asyncio.timeout(5):
                async for chunk in request.stream():
                    if len(body) + len(chunk) > MAX_JPEG:
                        raise HTTPException(413, "JPEG demasiado grande.")
                    body.extend(chunk)
        except TimeoutError:
            raise HTTPException(408, "La imagen no llegó a tiempo.") from None
        try:
            boxes = await asyncio.to_thread(app.state.detector.detect, bytes(body), size)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
    return {"sequence": sequence, "boxes": boxes}
