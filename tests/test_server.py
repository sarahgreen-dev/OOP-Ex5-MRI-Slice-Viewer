import asyncio
import io

import numpy as np
from aiohttp.test_utils import TestClient, TestServer
from PIL import Image

from slicer.engines import CpuEngine
from slicer.server import create_app
from slicer.volume import Volume

GRAY = np.arange(120).astype(np.uint8)
VOLUME = Volume("test", (4, 5, 6), GRAY, ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def layer(z):
    return {"points": [[0, -1, z], [4, -1, z], [0, 4, z], [4, 4, z]]}


def with_client(work):
    async def run():
        async with TestClient(TestServer(create_app(VOLUME, CpuEngine(VOLUME)))) as client:
            await work(client)
    asyncio.run(run())


def test_page_and_info():
    async def work(client):
        assert (await client.get("/")).status == 200
        info = await (await client.get("/api/info")).json()
        assert info["sizes"] == [4, 5, 6] and info["memoryBytes"] == 120 and info["engine"] == "cpu"
    with_client(work)


def test_clients_at_the_same_time_get_their_own_slice():
    async def work(client):
        async def ask(z):
            response = await client.post("/api/slice", json=layer(z))
            assert response.status == 200 and response.content_type == "image/png"
            return np.array(Image.open(io.BytesIO(await response.read())))
        images = await asyncio.gather(*(ask(z) for z in range(6)))
        for z, image in enumerate(images):
            assert (image == GRAY.reshape(6, 5, 4)[z]).all()
    with_client(work)


def test_preview_is_a_small_jpeg_and_the_full_image_is_png():
    async def work(client):
        response = await client.post("/api/slice", json={**layer(2), "step": 2})
        assert response.status == 200 and response.content_type == "image/jpeg"
        assert Image.open(io.BytesIO(await response.read())).size == (2, 3)
        assert (await client.post("/api/slice", json=layer(2))).content_type == "image/png"
        for step in (0, -1, 17, 1.5, "2", True, None):
            response = await client.post("/api/slice", json={**layer(2), "step": step})
            assert response.status == 400 and (await response.json())["error"]
    with_client(work)


def test_bad_requests_get_a_reason_and_the_server_keeps_running():
    async def work(client):
        for data in (b"", b"hello", b"\xff\xfe", b"[]", b"{}", b'{"points": [[NaN,0,0],[1,0,0],[0,1,0]]}'):
            response = await client.post("/api/slice", data=data)
            assert response.status == 400
            assert (await response.json())["error"]
        assert (await client.post("/api/slice", data=b"x" * 5000)).status == 413
        assert (await client.post("/api/slice", json=layer(0))).status == 200
    with_client(work)
