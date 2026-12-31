import math

import numpy as np
import pytest

from slicer.engines import CpuEngine, create_engine
from slicer.errors import EngineError, PlaneError
from slicer.plane import parse_plane
from slicer.volume import Volume

SIZES = (4, 5, 6)


def make_volume(sizes=SIZES):
    """A volume where every voxel has a known, different value: 1, 2, 3, ..."""
    count = sizes[0] * sizes[1] * sizes[2]
    return Volume("test", sizes, np.arange(1, count + 1).astype(np.uint8), ((1, 0, 0), (0, 1, 0), (0, 0, 1)))


def cut(points, volume=None):
    return CpuEngine(volume or make_volume()).slice(parse_plane(points))


def slow_slice(volume, plane):
    """The loops of Projector.java, written one to one."""
    sx, sy, sz = volume.sizes
    image = np.zeros((plane.height, plane.width), np.uint8)
    a1, a2 = list(plane.start1), list(plane.start2)
    for y in range(plane.height):
        for i in range(3):
            a1[i] += plane.dir1[i]
            a2[i] += plane.dir2[i]
        e = [a2[i] - a1[i] for i in range(3)]
        d12 = math.sqrt(e[0] * e[0] + e[1] * e[1] + e[2] * e[2])
        dp = [n / d12 for n in e] if d12 >= 1e-9 else [0, 0, 0]
        x0 = math.floor(plane.width / 2 - d12 / 2 + 0.5)
        p = list(a1)
        for x1 in range(math.floor(d12) + 1):
            if 0 <= x0 + x1 < plane.width:
                i, j, k = (math.floor(n + 0.5) for n in p)
                if 0 <= i < sx and 0 <= j < sy and 0 <= k < sz:
                    image[y, x0 + x1] = volume.gray[i + sx * (j + sy * k)]
            p = [p[i] + dp[i] for i in range(3)]
    return image


def test_straight_slice_is_a_layer_of_the_volume():
    image = cut([[0, -1, 2], [4, -1, 2], [0, 4, 2], [4, 4, 2]])
    layer = make_volume().gray.reshape(6, 5, 4)[2]
    assert image.tolist() == layer.tolist()


def test_step_keeps_every_third_pixel_of_the_full_image():
    volume = make_volume((30, 25, 20))
    points = [[0, -1, 3], [30, -1, 3], [0, 23, 10], [30, 23, 10]]      # a tilted plane
    full = CpuEngine(volume).slice(parse_plane(points))
    small = CpuEngine(volume).slice(parse_plane(points, step=3))
    same = full[2::3, ::3]     # the small image may have one more row, past the edge
    assert same.any() and small[:len(same)].tolist() == same.tolist() and len(small) - len(same) <= 1


def test_plane_outside_the_volume_is_black():
    assert not cut([[0, -1, 50], [4, -1, 50], [0, 4, 50], [4, 4, 50]]).any()


def test_very_far_plane_is_black():
    assert not cut([[1e15, 0, 0], [1e15, 4, 0], [1e15, 0, 4], [1e15, 4, 4]]).any()


def test_random_planes_match_the_slow_version():
    random = np.random.default_rng(1)
    volume = make_volume((30, 25, 20))
    for _ in range(150):
        middle, u, v = random.uniform(-3, 28, 3), random.normal(size=3), random.normal(size=3)
        u /= np.linalg.norm(u)
        v -= u * (u @ v)
        v /= np.linalg.norm(v)
        bottom, height = random.uniform(2, 45), random.uniform(1, 45)
        top = bottom * random.choice([0, 0.4, 1])       # triangle, trapezoid, rectangle
        corners = [middle - u * top / 2, middle + u * top / 2,
                   middle + v * height - u * bottom / 2, middle + v * height + u * bottom / 2]
        try:
            plane = parse_plane([c.tolist() for c in corners])
        except PlaneError:
            continue        # rounding can make the top a hair longer than the bottom
        assert (CpuEngine(volume).slice(plane) == slow_slice(volume, plane)).all()


@pytest.mark.parametrize("points", [
    None, [], "abc", [[0, 0, 0]] * 2, [[0, 0], [1, 0], [0, 1]],
    [["0", 0, 0], [1, 0, 0], [0, 1, 0]],
    [[True, 0, 0], [1, 0, 0], [0, 1, 0]],
    [[math.nan, 0, 0], [1, 0, 0], [0, 1, 0]],
    [[math.inf, 0, 0], [1, 0, 0], [0, 1, 0]],
    [[10 ** 400, 0, 0], [1, 0, 0], [0, 1, 0]],
    [[0, 0, 0], [0, 0, 0], [0, 0, 0]],                      # one point
    [[0, 0, 0], [5, 0, 0], [-5, 0, 0]],                     # on one line
    [[0, 0, 0], [0, 10, 0], [6, 9, 0]],                     # the wrong plane of planes.csv
    [[0, 0, 0], [9, 0, 0], [0, 5, 0], [4, 5, 0]],           # top longer than bottom
    [[0, 0, 0], [4, 0, 1], [0, 5, 0], [4, 5, 0]],           # not on one plane
    [[0, 0, 0], [5000, 0, 0], [0, 5, 0], [5000, 5, 0]],     # too large
    [[0, 0, 0], [1e200, 0, 0], [0, 1e200, 0]],
])
def test_bad_planes_are_refused(points):
    with pytest.raises(PlaneError):
        parse_plane(points)


def test_missing_engine_is_not_replaced():
    with pytest.raises(EngineError, match="cuda.*Available: cpu"):
        create_engine("cuda", make_volume())
