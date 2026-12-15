"""Short private HTTP streams for ASGI and the local WSGI server."""

import asyncio
import json
import time

from asgiref.sync import sync_to_async
from django.http import HttpResponse, StreamingHttpResponse

DURATION = 12
CONTENT_TYPE = "application/x-parkvision"


def stream(request, sample):
    # Re-enter Django authentication on every renewal. Never queue old images.
    start = time.monotonic()

    def packet():
        offset = int((time.monotonic() - start) * 1000)
        response, interval = sample()
        if response is None:
            return b"", interval
        header = [offset, response.status_code, dict(response.items()), len(response.content)]
        return json.dumps(header, separators=(",", ":")).encode() + b"\n" + response.content, interval

    def sync_chunks():
        while time.monotonic() - start < DURATION:
            before = time.monotonic()
            chunk, interval = packet()
            if chunk:
                yield chunk
            time.sleep(max(0, interval - (time.monotonic() - before)))

    async def async_chunks():
        get_packet = sync_to_async(packet)
        while time.monotonic() - start < DURATION:
            before = time.monotonic()
            chunk, interval = await get_packet()
            if chunk:
                yield chunk
            await asyncio.sleep(max(0, interval - (time.monotonic() - before)))

    if request.GET.get("stream") == "once":
        return HttpResponse(packet()[0], content_type=CONTENT_TYPE)
    return StreamingHttpResponse(
        async_chunks() if hasattr(request, "scope") else sync_chunks(),
        content_type=CONTENT_TYPE,
        headers={"X-Accel-Buffering": "no", "Cache-Control": "private, no-store"},
    )
