"""The web server. It holds the scan and sends every client only the slice it asked for.

Usage:  python -m slicer.server [--volume scan.nrrd] [--engine cpu] [--host 127.0.0.1] [--port 8000]
"""
import argparse
import asyncio
import io
import json
import sys
import time
from pathlib import Path

from aiohttp import web
from PIL import Image

from slicer.address import is_this_computer, phone_url, qr_image
from slicer.engines import create_engine
from slicer.errors import AddressError, EngineError, PlaneError, VolumeError
from slicer.plane import parse_plane
from slicer.volume import load_volume

REPOSITORY = Path(__file__).resolve().parents[1]
WEB_FOLDER = REPOSITORY / "slicer" / "web"
DEFAULT_VOLUME = REPOSITORY.parent / "data" / "brain_250um.nrrd"


def create_app(volume, engine, open_to_network=False):
    async def page(request):
        return web.FileResponse(WEB_FOLDER / "index.html", headers={"Cache-Control": "no-cache"})

    async def qr_page(request):
        return web.FileResponse(WEB_FOLDER / "qr.html", headers={"Cache-Control": "no-cache"})

    async def address(request):
        """The address for phones and its QR code. The QR page asks again every few seconds."""
        url = request.url
        if request.headers.get("X-Forwarded-Proto") == "https":     # behind a cloud proxy
            url = url.with_scheme("https")
        try:
            url = phone_url(url, open_to_network)
        except AddressError as error:
            return web.json_response({"error": str(error), "reason": error.reason}, status=503)
        return web.json_response({"url": url, "qr": qr_image(url)}, headers={"Cache-Control": "no-store"})

    async def info(request):
        return web.json_response({
            "name": volume.name,
            "sizes": volume.sizes,
            "directions": volume.directions,
            "memoryBytes": volume.gray.nbytes,
            "engine": engine.name,
            "device": engine.device,
        })

    async def slice_image(request):
        try:
            body = await request.json()
            if not isinstance(body, dict):
                body = {}
            plane = parse_plane(body.get("points"), body.get("step", 1))
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            return web.json_response({"error": "The request is not valid JSON."}, status=400)
        except PlaneError as error:
            return web.json_response({"error": str(error)}, status=400)
        # The work runs in another thread, so the server can keep answering other clients.
        data, content_type, compute_ms = await asyncio.to_thread(make_image, engine, plane)
        return web.Response(body=data, content_type=content_type, headers={
            "X-Compute-Ms": f"{compute_ms:.2f}", "Cache-Control": "no-store"})

    app = web.Application(client_max_size=4096)     # a plane is only a few numbers
    app.router.add_get("/", page)
    app.router.add_get("/qr", qr_page)
    app.router.add_get("/api/info", info)
    app.router.add_get("/api/address", address)
    app.router.add_post("/api/slice", slice_image)
    return app


def make_image(engine, plane):
    start = time.perf_counter()
    image = engine.slice(plane)
    compute_ms = (time.perf_counter() - start) * 1000
    out = io.BytesIO()
    if plane.step == 1:
        Image.fromarray(image).save(out, "PNG", compress_level=1)   # PNG keeps the exact pixels
        return out.getvalue(), "image/png", compute_ms
    Image.fromarray(image).save(out, "JPEG", quality=75)    # a preview: small matters more
    return out.getvalue(), "image/jpeg", compute_ms


def main():
    parser = argparse.ArgumentParser(description="MRI slice server")
    parser.add_argument("--volume", type=Path, default=DEFAULT_VOLUME)
    parser.add_argument("--engine", default="cpu")
    parser.add_argument("--host", default="127.0.0.1", help="0.0.0.0 also lets phones connect")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    try:
        print("Loading", args.volume, flush=True)
        volume = load_volume(args.volume)
        engine = create_engine(args.engine, volume)
    except (VolumeError, EngineError) as error:
        sys.exit(f"The server did not start. {error}")
    print("Sizes:", " x ".join(map(str, volume.sizes)))
    print(f"Memory: {volume.gray.nbytes / 1e6:.0f} MB")
    print("Engine:", engine.name, engine.device, flush=True)
    print(f"QR code for phones: http://localhost:{args.port}/qr", flush=True)
    open_to_network = not is_this_computer(args.host)
    web.run_app(create_app(volume, engine, open_to_network), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
