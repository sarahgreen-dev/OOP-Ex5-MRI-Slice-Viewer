import asyncio

import pytest
from aiohttp.test_utils import TestClient, TestServer
from yarl import URL

from slicer import address
from slicer.address import is_this_computer, phone_url
from slicer.errors import AddressError
from slicer.server import create_app


def test_localhost_is_replaced_by_the_network_address(monkeypatch):
    monkeypatch.setattr(address, "network_address", lambda: "192.168.1.7")
    assert phone_url(URL("http://localhost:8000/qr"), True) == "http://192.168.1.7:8000/"
    assert phone_url(URL("http://127.0.0.1:9000/qr"), True) == "http://192.168.1.7:9000/"


def test_an_address_that_already_works_for_phones_is_kept():
    assert phone_url(URL("http://192.168.1.7:8000/qr"), True) == "http://192.168.1.7:8000/"
    assert phone_url(URL("https://abc-8000.example.net/qr"), True) == "https://abc-8000.example.net/"


def test_no_code_when_phones_cannot_connect():
    with pytest.raises(AddressError) as error:
        phone_url(URL("http://localhost:8000/"), False)
    assert error.value.reason == "only-this-computer"


def test_which_hosts_are_this_computer():
    assert all(map(is_this_computer, ["localhost", "127.0.0.1", "::1"]))
    assert not any(map(is_this_computer, ["0.0.0.0", "192.168.1.7", "example.net"]))


def test_the_server_follows_the_network(monkeypatch):
    def disconnected():
        raise AddressError("no-network", "This computer is not connected to a network.")

    async def run():
        async with TestClient(TestServer(create_app(None, None, open_to_network=True))) as client:
            assert (await client.get("/qr")).status == 200
            codes = []
            for host in ("192.168.1.7", "10.0.0.5"):
                monkeypatch.setattr(address, "network_address", lambda host=host: host)
                answer = await (await client.get("/api/address")).json()
                assert answer["url"] == f"http://{host}:{client.port}/"
                assert answer["qr"].startswith("data:image/svg+xml")
                codes.append(answer["qr"])
            assert codes[0] != codes[1]
            monkeypatch.setattr(address, "network_address", disconnected)
            response = await client.get("/api/address")
            assert response.status == 503 and (await response.json())["reason"] == "no-network"
            proxied = await client.get("/api/address", headers={
                "Host": "abc-8000.example.net", "X-Forwarded-Proto": "https"})
            assert (await proxied.json())["url"] == "https://abc-8000.example.net/"
    asyncio.run(run())
