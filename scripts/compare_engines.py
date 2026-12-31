"""Compare the engines on the same planes: are the images identical, and how fast is each engine?

Usage:  python scripts/compare_engines.py [--volume scan.nrrd] [--engines cpu opencl] [--repeat 30]
                                          [--java ../OOP-Ex1-3D-Volume-Projection]

The first engine is the reference for the pixels. Only the slice computation is measured: no PNG and
no network. For a graphics card the time includes sending the plane and getting the image back.
With --java, the Ex1 engine is measured too, on the full images. It needs a JDK. Ex1 is not changed.
"""
import argparse
import math
import platform
import statistics
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from slicer.engines import create_engine        # noqa: E402
from slicer.errors import EngineError, VolumeError      # noqa: E402
from slicer.plane import parse_plane            # noqa: E402
from slicer.server import DEFAULT_VOLUME        # noqa: E402
from slicer.volume import load_volume           # noqa: E402

WARM_UP = 5
JAVA_REPEAT = 300       # Java needs a long warm-up before it is fast: 300 slices, then 300 measured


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


def measure_java(ex1, volume_path, all_planes, reference):
    """Compile the Ex1 engine into a temporary folder, and measure it on the same planes."""
    source = ex1 / "src" / "main" / "java"
    files = [*(source / "engine").glob("*.java"), *(source / "io").glob("*.java"),
             Path(__file__).with_name("JavaBenchmark.java")]
    with tempfile.TemporaryDirectory() as folder:
        table = Path(folder) / "planes.csv"
        table.write_text("".join(",".join(repr(float(n)) for point in points for n in point) + "\n"
                                 for points in all_planes.values()))
        try:
            subprocess.run(["javac", "-encoding", "UTF-8", "-d", folder, *map(str, files)], check=True)
            lines = subprocess.run(["java", "-cp", folder, "JavaBenchmark", str(volume_path), str(table),
                                    str(JAVA_REPEAT)], check=True, capture_output=True, text=True).stdout
        except (OSError, subprocess.CalledProcessError) as error:
            sys.exit(f"Java could not be measured: {error}")
    print(f"Java, {JAVA_REPEAT} repeats:")
    for (name, points), line in zip(all_planes.items(), lines.splitlines()):
        width, height, median, worst, pixels = line.split()
        same = zlib.crc32(reference.slice(parse_plane(points)).tobytes()) == int(pixels)
        print(f"{name:<12}{1:>5}{width + 'x' + height:>12}  {'java':<8}{float(median):>10.2f}{float(worst):>10.2f}"
              f"  {'all pixels are the same' if same else 'some pixels differ'}")


def main():
    parser = argparse.ArgumentParser(description="Compare the slice engines")
    parser.add_argument("--volume", type=Path, default=DEFAULT_VOLUME)
    parser.add_argument("--engines", nargs="+", default=["cpu", "opencl"])
    parser.add_argument("--repeat", type=int, default=30)
    parser.add_argument("--java", type=Path, metavar="EX1_FOLDER", help="also measure the Ex1 engine")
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
    if args.java:
        measure_java(args.java, args.volume, planes(volume.sizes), engines[0])


if __name__ == "__main__":
    main()
