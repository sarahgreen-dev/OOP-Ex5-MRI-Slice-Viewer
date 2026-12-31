"""Reads an NRRD scan and keeps it in memory as gray values from 0 to 255."""
import gzip
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from slicer.errors import VolumeError

MAX_SIZE = 1023         # as in Ex1
CHUNK = 1 << 24         # convert 16 MB at a time

TYPES = {
    "uint8": "u1", "uchar": "u1", "unsigned char": "u1",
    "uint16": "u2", "ushort": "u2", "unsigned short": "u2",
    "int16": "i2", "short": "i2", "signed short": "i2",
}


@dataclass(frozen=True)
class Volume:
    name: str
    sizes: tuple            # (sx, sy, sz)
    gray: np.ndarray        # one flat array; voxel (x, y, z) is at x + sx * (y + sy * z)
    directions: tuple       # for each axis: one step in mm, as (right, anterior, superior)


def load_volume(path):
    path = Path(path)
    try:
        with open(path, "rb") as f:
            fields = _read_header(f)
            sizes = _sizes(fields)
            dtype = _dtype(fields)
            data = _read_data(f, fields, sizes, dtype)
    except OSError as error:
        raise VolumeError(f"Cannot read the scan {path}: {error}") from error
    return Volume(path.name, sizes, _to_gray(data), _directions(fields))


def _read_header(f):
    if not f.readline(100).startswith(b"NRRD000"):
        raise VolumeError("This is not an NRRD file.")
    fields = {}
    while True:
        raw = f.readline(1 << 16)
        if not raw:
            raise VolumeError("The file ends inside its header.")
        line = raw.decode("latin-1").strip()
        if not line:
            return fields
        if not line.startswith("#") and ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip().lower()] = value.strip()


def _sizes(fields):
    try:
        sizes = tuple(int(n) for n in fields["sizes"].split())
    except (KeyError, ValueError):
        raise VolumeError("The header has no valid 'sizes'.") from None
    if fields.get("dimension") != "3" or len(sizes) != 3:
        raise VolumeError("Only 3D scans are supported.")
    if not all(1 <= n <= MAX_SIZE for n in sizes):
        raise VolumeError(f"Every size must be from 1 to {MAX_SIZE}, but the file has {sizes}.")
    return sizes


def _dtype(fields):
    name = fields.get("type", "").lower()
    if name not in TYPES:
        raise VolumeError(f"Unsupported voxel type: '{name}'.")
    dtype = np.dtype(TYPES[name])
    if dtype.itemsize == 1:
        return dtype
    order = {"little": "<", "big": ">"}.get(fields.get("endian", "").lower())
    if order is None:
        raise VolumeError("The header must say if 'endian' is little or big.")
    return dtype.newbyteorder(order)


def _read_data(f, fields, sizes, dtype):
    if "data file" in fields or "datafile" in fields:
        raise VolumeError("Scans with a separate data file are not supported.")
    encoding = fields.get("encoding", "").lower()
    if encoding not in ("raw", "gzip", "gz"):
        raise VolumeError(f"Unsupported encoding: '{encoding}'.")
    expected = sizes[0] * sizes[1] * sizes[2] * dtype.itemsize
    source = f if encoding == "raw" else gzip.GzipFile(fileobj=f)
    try:
        data = source.read(expected + 1)    # one extra byte, to notice a file that is too long
    except (EOFError, gzip.BadGzipFile, zlib.error) as error:
        raise VolumeError(f"The compressed data is damaged: {error}") from error
    if len(data) != expected:
        raise VolumeError(f"The file does not match its sizes: expected {expected:,} bytes of voxels.")
    return np.frombuffer(data, dtype)


def _to_gray(data):
    """The same formula as GrayscaleMapper in Ex1."""
    low, high = int(data.min()), int(data.max())
    if low < 0:
        raise VolumeError("The scan has negative voxels, which are not supported.")
    if data.dtype.itemsize == 1 and (low, high) == (0, 255):
        return data         # already 0..255: the formula would change nothing
    # Work out the gray value of every possible voxel value once, then look it up.
    span = high - low
    values = np.arange(high + 1, dtype=np.int64)
    table = (255 * (values - low) + span // 2) // span if span else np.zeros_like(values)
    table = np.clip(table, 0, 255).astype(np.uint8)
    gray = np.empty(data.size, np.uint8)
    for start in range(0, data.size, CHUNK):
        gray[start:start + CHUNK] = table[data[start:start + CHUNK]]
    return gray


def _directions(fields):
    """Which way each axis goes in the body. Falls back to x=right, y=front, z=up, 1 mm."""
    default = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    # NRRD files may count towards the left and the back; we always use right and front.
    signs = {"right-anterior-superior": (1, 1, 1),
             "left-posterior-superior": (-1, -1, 1)}.get(fields.get("space", "").lower())
    if signs is None or "space directions" not in fields:
        return default
    try:
        vectors = fields["space directions"].replace(" ", "").strip("()").split(")(")
        result = tuple(tuple(s * float(n) + 0.0 for s, n in zip(signs, v.split(","), strict=True))
                       for v in vectors)
    except ValueError:
        raise VolumeError("The header has invalid 'space directions'.") from None
    if len(result) != 3:
        raise VolumeError("The header has invalid 'space directions'.")
    return result
