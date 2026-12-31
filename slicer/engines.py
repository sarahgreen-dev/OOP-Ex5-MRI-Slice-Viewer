"""The engines that compute a slice. All of them have the same slice() method."""
from abc import ABC, abstractmethod

import numpy as np

from slicer.errors import EngineError
from slicer.plane import TINY


class SliceEngine(ABC):
    name = ""
    device = ""         # the graphics card, if the engine uses one

    @abstractmethod
    def __init__(self, volume):
        """Prepare the volume. A GPU engine copies it to the graphics card here, once."""

    @abstractmethod
    def slice(self, plane):
        """Return the slice as a uint8 array of plane.height rows and plane.width columns."""


class CpuEngine(SliceEngine):
    """The Projector algorithm of Ex1, written with NumPy arrays instead of loops."""
    name = "cpu"

    def __init__(self, volume):
        self._gray = volume.gray
        self._sizes = volume.sizes

    def slice(self, plane):
        w, h = plane.width, plane.height

        # Left and right end of every image row. As in Ex1, we step before we sample.
        left = _walk(plane.start1, plane.dir1, h)
        right = _walk(plane.start2, plane.dir2, h)
        across = right - left
        length = np.sqrt((across * across).sum(axis=0)) / plane.step    # in pixels
        step = np.divide(across, length, out=np.zeros_like(across), where=length >= TINY)

        first_column = np.floor(w / 2.0 - length / 2.0 + 0.5).astype(np.int64)
        last_step = np.floor(length).astype(np.int64)

        # Which image column does each step of each row belong to, and is it inside the image?
        steps = np.arange(last_step.max() + 1)
        columns = first_column[:, None] + steps
        visible = (steps <= last_step[:, None]) & (columns >= 0) & (columns < w)

        # Nearest voxel on each axis, and its position in the flat array.
        index = np.zeros(columns.shape, np.int64)
        stride = 1
        for axis, size in enumerate(self._sizes):
            position = np.empty(columns.shape)
            position[:, 0] = left[axis]
            position[:, 1:] = step[axis][:, None]
            np.add.accumulate(position, axis=1, out=position)   # add step by step, like Java
            nearest = np.floor(position + 0.5)
            inside = (nearest >= 0) & (nearest < size)
            visible &= inside
            index += np.where(inside, nearest, 0).astype(np.int64) * stride
            stride *= size

        image = np.zeros((h, w), np.uint8)      # black outside the volume
        rows = np.nonzero(visible)[0]
        image[rows, columns[visible]] = self._gray[index[visible]]
        return image


def _walk(start, direction, count):
    """The points start+direction, start+2*direction, ... as an array of 3 rows (x, y, z)."""
    points = np.empty((3, count + 1))
    points[:, 0] = start
    points[:, 1:] = np.array(direction)[:, None]
    return np.add.accumulate(points, axis=1)[:, 1:]


def _opencl(volume):
    from slicer.opencl_engine import OpenClEngine       # loaded only when it is chosen
    return OpenClEngine(volume)


ENGINES = {"cpu": CpuEngine, "opencl": _opencl}         # CUDA will be added here


def create_engine(name, volume):
    if name not in ENGINES:
        raise EngineError(f"The engine '{name}' is not available. Available: {', '.join(ENGINES)}.")
    return ENGINES[name](volume)
