"""The OpenCL engine against the CPU engine. Skipped on a computer without an OpenCL graphics card."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from slicer import opencl_engine
from slicer.engines import CpuEngine, create_engine
from slicer.errors import EngineError, PlaneError
from slicer.plane import parse_plane
from slicer.volume import Volume

SIZES = (60, 50, 40)


@pytest.fixture(scope="module")
def volume():
    gray = np.random.default_rng(1).integers(1, 256, SIZES[0] * SIZES[1] * SIZES[2], np.uint8)
    return Volume("test", SIZES, gray, ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


@pytest.fixture(scope="module")
def engine(volume):
    try:
        return create_engine("opencl", volume)
    except EngineError as error:
        pytest.skip(str(error))


def random_planes(count, step):
    random = np.random.default_rng(2)
    planes = []
    while len(planes) < count:
        middle, u, v = random.uniform(-5, 60, 3), random.normal(size=3), random.normal(size=3)
        u /= np.linalg.norm(u)
        v -= u * (u @ v)
        v /= np.linalg.norm(v)
        bottom, height = random.uniform(2, 90), random.uniform(1, 90)
        top = bottom * random.choice([0, 0.4, 0.999])       # triangle, trapezoid, almost a rectangle
        corners = [middle - u * top / 2, middle + u * top / 2,
                   middle + v * height - u * bottom / 2, middle + v * height + u * bottom / 2]
        try:
            planes.append(parse_plane([c.tolist() for c in corners], step))
        except PlaneError:
            pass
    return planes


@pytest.mark.parametrize("step", [1, 3])
def test_random_planes_match_the_cpu(volume, engine, step):
    cpu, same, total = CpuEngine(volume), 0, 0
    for plane in random_planes(60, step):
        expected, image = cpu.slice(plane), engine.slice(plane)
        assert image.shape == expected.shape and image.dtype == np.uint8
        same += (image == expected).sum()
        total += image.size
    assert same / total > 0.999


def test_straight_and_outside_planes(volume, engine):
    layer = engine.slice(parse_plane([[0, -1, 7], [60, -1, 7], [0, 49, 7], [60, 49, 7]]))
    assert (layer == volume.gray.reshape(40, 50, 60)[7]).all()
    assert not engine.slice(parse_plane([[1e15, 0, 0], [1e15, 4, 0], [1e15, 0, 4], [1e15, 4, 4]])).any()


def test_clients_at_the_same_time_get_their_own_slice(engine):
    planes = random_planes(40, 1)
    alone = [engine.slice(plane) for plane in planes]
    with ThreadPoolExecutor(8) as pool:
        together = list(pool.map(engine.slice, planes * 5))
    assert all((image == alone[i % 40]).all() for i, image in enumerate(together))


def test_missing_library_is_explained(volume, monkeypatch):
    monkeypatch.setattr(opencl_engine, "cl", None)
    with pytest.raises(EngineError, match="pip install pyopencl"):
        create_engine("opencl", volume)


def test_no_graphics_card_and_scan_too_large(volume, engine, monkeypatch):
    class Card:
        name, max_mem_alloc_size = "Small card", 1000
    monkeypatch.setattr(opencl_engine, "_find_graphics_card", Card)
    with pytest.raises(EngineError, match="Small card"):
        create_engine("opencl", volume)
    monkeypatch.undo()
    monkeypatch.setattr(opencl_engine.cl, "get_platforms", lambda: [])
    with pytest.raises(EngineError, match="no graphics card"):
        create_engine("opencl", volume)
