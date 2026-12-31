"""Compare the engines on the same planes: are the images identical, and how fast is each engine?

Usage:  python scripts/compare_engines.py [--volume scan.nrrd] [--engines cpu opencl] [--repeat 30]

The first engine is the reference for the pixels. Only the slice computation is measured: no PNG and
no network. For a graphics card the time includes sending the plane and getting the image back.
"""
import argparse
import math
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from slicer.engines import create_engine        # noqa: E402
from slicer.errors import EngineError, VolumeError      # noqa: E402
from slicer.plane import parse_plane            # noqa: E402
from slicer.server import DEFAULT_VOLUME        # noqa: E402
from slicer.volume import load_volume           # noqa: E402

WARM_UP = 5


def tilted(sizes, angle):
    """A square plane through the middle of the scan, turned around the x axis."""
    side = max(sizes)
    middle = [(n - 1) / 2 for n in sizes]
    down = (0, math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    corner = lambda x, y: [middle[i] + (x if i == 0 else 0) + down[i] * y for i in range(3)]
    half = side / 2
    return [corner(-half + 1e-6, -half), corner(half - 1e-6, -half), corner(-half, half), corner(half, half)]


def planes(sizes):
    x, y, z = sizes
    return {
        "straight z": [[0, -1, z // 2], [x, -1, z // 2], [0, y - 1, z // 2], [x, y - 1, z // 2]],
        "straight y": [[0, y // 2, -1], [x, y // 2, -1], [0, y // 2, z - 1], [x, y // 2, z - 1]],
        "straight x": [[x // 2, 0, -1], [x // 2, y, -1], [x // 2, 0, z - 1], [x // 2, y, z - 1]],
        "tilted 30": tilted(sizes, 30),
        "tilted 45": tilted(sizes, 45),
    }


def main():
    parser = argparse.ArgumentParser(description="Compare the slice engines")
    parser.add_argument("--volume", type=Path, default=DEFAULT_VOLUME)
    parser.add_argument("--engines", nargs="+", default=["cpu", "opencl"])
    parser.add_argument("--repeat", type=int, default=30)
    args = parser.parse_args()
    try:
        volume = load_volume(args.volume)
        engines = [create_engine(name, volume) for name in args.engines]
    except (VolumeError, EngineError) as error:
        sys.exit(str(error))

    print("Processor:", platform.processor())
    for engine in engines:
        print("Engine:", engine.name, engine.device)
    print("Scan:", volume.name, "x".join(map(str, volume.sizes)), "| repeats:", args.repeat)
    print(f"{'plane':<12}{'step':>5}{'image':>12}  {'engine':<8}{'median ms':>10}{'worst ms':>10}{'same pixels':>13}")
    for name, points in planes(volume.sizes).items():
        for step in (1, 3):
            plane = parse_plane(points, step)
            reference = engines[0].slice(plane)
            for engine in engines:
                for _ in range(WARM_UP):
                    image = engine.slice(plane)
                times = []
                for _ in range(args.repeat):
                    start = time.perf_counter()
                    image = engine.slice(plane)
                    times.append((time.perf_counter() - start) * 1000)
                same = (image == reference).mean() * 100
                size = f"{plane.width}x{plane.height}"
                print(f"{name:<12}{step:>5}{size:>12}  {engine.name:<8}"
                      f"{statistics.median(times):>10.2f}{max(times):>10.2f}{same:>12.4f}%")


if __name__ == "__main__":
    main()
