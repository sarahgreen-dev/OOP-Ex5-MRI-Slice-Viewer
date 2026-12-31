"""The errors we expect, each with a message that can be shown to the user."""


class VolumeError(Exception):
    """The scan file is missing, damaged or not supported."""


class PlaneError(Exception):
    """The requested plane is not valid."""


class EngineError(Exception):
    """The requested engine is not available."""
