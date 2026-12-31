"""Checks a plane, with the same rules as TrianglePlane and TrapezoidPlane in Ex1."""
import math
from dataclasses import dataclass

from slicer.errors import PlaneError

EPS = 0.001             # allowed difference between lengths that should be equal
TINY = 1e-9             # shorter than this counts as zero
MAX_OUTPUT = 4096       # largest image side, in pixels
MAX_STEP = 16


@dataclass(frozen=True)
class Plane:
    width: int          # image size in pixels
    height: int
    start1: tuple       # where side 1 and side 2 start
    start2: tuple
    dir1: tuple         # from one image row to the next, along each side
    dir2: tuple
    step: int = 1       # distance between pixels, in voxels. 1 is the full image, as in Ex1


def parse_plane(points, step=1):
    """Make a Plane from [a, b, c] or [a1, a2, b, c], where each point is [x, y, z].

    With step=3, only every third pixel in every third row is computed: a small, fast image.
    """
    if type(step) is not int or not 1 <= step <= MAX_STEP:
        raise PlaneError(f"The step must be a whole number from 1 to {MAX_STEP}.")
    if not isinstance(points, list) or len(points) not in (3, 4):
        raise PlaneError("A plane needs 3 or 4 points.")
    points = [_point(p) for p in points]
    if len(points) == 3:
        a, b, c = points
        return _make_plane(a, a, b, c, step)      # a triangle: both sides start at the same point
    return _make_plane(*points, step)


def _point(p):
    if not isinstance(p, list) or len(p) != 3:
        raise PlaneError("Every point needs 3 numbers: x, y, z.")
    for n in p:
        # In Python, True counts as a number, so it is refused separately.
        if isinstance(n, bool) or not isinstance(n, (int, float)):
            raise PlaneError("The coordinates must be numbers.")
    try:
        p = tuple(float(n) for n in p)
    except OverflowError:
        raise PlaneError("A coordinate is too large.") from None
    if not all(math.isfinite(n) for n in p):
        raise PlaneError("The coordinates must be finite numbers.")
    return p


def _make_plane(a1, a2, b, c, step):
    leg1, leg2 = _length(_sub(b, a1)), _length(_sub(c, a2))
    top, bottom = _length(_sub(a2, a1)), _length(_sub(c, b))
    if not (leg1 <= MAX_OUTPUT and leg2 <= MAX_OUTPUT and bottom <= MAX_OUTPUT):
        raise PlaneError(f"The image would be larger than {MAX_OUTPUT} pixels.")
    if abs(leg1 - leg2) >= EPS:
        raise PlaneError("The two sides of the plane must have the same length.")
    if top > bottom:
        raise PlaneError("The top side must not be longer than the bottom side.")
    if leg1 < TINY or leg2 < TINY or bottom < TINY:
        raise PlaneError("The plane is too small.")

    normal = _cross(_sub(b, a1), _sub(c, a1))
    if _length(normal) < TINY:
        raise PlaneError("The points are on one line.")
    if abs(_dot(_sub(a2, a1), normal)) / _length(normal) >= EPS:
        raise PlaneError("The four points are not on one plane.")

    return Plane(
        width=max(1, math.ceil(bottom / step)), height=max(1, math.ceil(leg1 / step)),
        start1=a1, start2=a2,
        dir1=tuple(n / leg1 * step for n in _sub(b, a1)),
        dir2=tuple(n / leg2 * step for n in _sub(c, a2)),
        step=step,
    )


def _sub(p, q):
    return (p[0] - q[0], p[1] - q[1], p[2] - q[2])


def _dot(p, q):
    return p[0] * q[0] + p[1] * q[1] + p[2] * q[2]


def _length(p):
    return math.sqrt(_dot(p, p))


def _cross(p, q):
    return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
