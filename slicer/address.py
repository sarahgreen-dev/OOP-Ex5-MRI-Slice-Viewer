"""Finds the address that a phone should open, and draws it as a QR code."""
import ipaddress
import socket

import segno

from slicer.errors import AddressError


def network_address():
    """The address of this computer on its current network. It changes with the network."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            # This sends nothing. It only asks the system which address it would use.
            s.connect(("192.0.2.1", 9))
            address = s.getsockname()[0]
        except OSError:
            raise AddressError("no-network", "This computer is not connected to a network.") from None
    if ipaddress.ip_address(address).is_loopback:
        raise AddressError("no-network", "This computer is not connected to a network.")
    return address


def is_this_computer(host):
    """True for localhost and 127.x.x.x: names that only work on the computer itself."""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False        # a name, such as the address of a cloud server


def phone_url(url, open_to_network):
    """The address for phones, when the QR page itself was opened at url (a yarl.URL)."""
    if not is_this_computer(url.host or ""):
        return str(url.origin()) + "/"      # it already works from another device
    if not open_to_network:
        raise AddressError("only-this-computer",
                           "The server accepts only this computer. Start it with --host 0.0.0.0")
    return f"http://{network_address()}:{url.port}/"


def qr_image(text):
    """A QR code as an SVG picture that can be put directly in an <img>."""
    return segno.make(text, error="m", micro=False).svg_data_uri(border=4, dark="#000", light="#fff")
