"""The errors we expect, each with a message that can be shown to the user."""


class VolumeError(Exception):
    """The scan file is missing, damaged or not supported."""


class PlaneError(Exception):
    """The requested plane is not valid."""


class EngineError(Exception):
    """The requested engine is not available."""


class AddressError(Exception):
    """There is no address that a phone can open. The reason is a short code for the QR page."""

    def __init__(self, reason, message):
        super().__init__(message)
        self.reason = reason
