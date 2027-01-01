"""How many clients can the server support? Simulated clients ask for slices at the same time.

Usage:  python scripts/load_test.py [--url http://localhost:8000] [--clients 1 5 10] [--seconds 5]
                                    [--repeat 3] [--full] [--save results.csv]

Start the server first. Every client works like the page while the user drags: it asks for a small
preview, waits for it, and then asks for the next position. --full asks for full images instead. --save adds the results to a CSV file, for plot_load_test.py.
"""
import argparse
import asyncio
import csv
import math
import statistics
import sys
import time
from pathlib import Path

import aiohttp

WARM_UP = 1             # seconds before the measurement starts
TARGET = 10             # images per second that every client should get (SRS, section 6)
PREVIEW_PIXELS = 300    # the longer side of a preview, as in the page
ANGLE = math.radians(30)
COLUMNS = ["engine", "device", "image", "run", "clients", "images_per_second", "slowest_client", "wait_ms", "worst_wait_ms"]


def moving_plane(sizes, position):
    """A plane tilted by 30 degrees. position (any whole number) moves it up and down in the scan."""
    side = max(sizes)
    travel = sizes[2] // 2
    middle = [sizes[0] / 2, sizes[1] / 2, sizes[2] / 4 + abs(position % (2 * travel) - travel)]
    down = (0, math.cos(ANGLE), math.sin(ANGLE))
    corners = [(-side / 2, -side / 2), (side / 2, -side / 2), (-side / 2, side / 2), (side / 2, side / 2)]
    return [[middle[0] + x, middle[1] + down[1] * y, middle[2] + down[2] * y] for x, y in corners]


async def client(session, sizes, step, position, start, end):
    """One simulated phone. Returns how long it waited for each image, in milliseconds."""
    waits = []
    while time.perf_counter() < end:
        asked = time.perf_counter()
        async with session.post("/api/slice", json={"points": moving_plane(sizes, position), "step": step}) as answer:
            answer.raise_for_status()
            await answer.read()
        arrived = time.perf_counter()
        if start <= arrived <= end:
            waits.append((arrived - asked) * 1000)
        position += 1
    return waits


async def measure(session, sizes, step, count, seconds):
    start = time.perf_counter() + WARM_UP
    end = start + seconds
    clients = [client(session, sizes, step, 37 * i, start, end) for i in range(count)]      # each starts elsewhere
    return await asyncio.gather(*clients)


async def main():
    parser = argparse.ArgumentParser(description="Load test for the slice server")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--clients", type=int, nargs="+", default=[1, 5, 10, 20, 50, 100])
    parser.add_argument("--seconds", type=float, default=5)
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--save", type=Path, metavar="CSV")
    parser.add_argument("--full", action="store_true", help="full images instead of previews")
    args = parser.parse_args()

    connector = aiohttp.TCPConnector(limit=0)       # the default allows only 100 connections
    async with aiohttp.ClientSession(args.url, connector=connector) as session:
        async with session.get("/api/info") as answer:
            info = await answer.json()
        step = 1 if args.full else math.ceil(max(info["sizes"]) / PREVIEW_PIXELS)
        print("Engine:", info["engine"], info["device"])
        print("Scan:", info["name"], "x".join(map(str, info["sizes"])), "| image:", "full" if args.full else "preview",
              f"| {args.seconds:g} seconds for each row")
        rows = []
        print("run  clients  images/s, all  images/s, slowest client  wait, median ms  wait, worst 5% ms  supported")
        for run in range(1, args.repeat + 1):       # all the counts, and then all of them again
            for count in args.clients:
                results = await measure(session, info["sizes"], step, count, args.seconds)
                waits = sorted(wait for waits in results for wait in waits) or [math.inf]
                total = sum(map(len, results)) / args.seconds
                slowest = min(map(len, results)) / args.seconds
                median, worst = statistics.median(waits), waits[int(len(waits) * 0.95)]
                print(f"{run:>3}{count:>9}{total:>15.1f}{slowest:>26.1f}{median:>17.0f}{worst:>19.0f}"
                      f"  {'yes' if slowest >= TARGET else 'no'}", flush=True)
                rows.append([info["engine"], info["device"], "full" if args.full else "preview", run, count,
                             round(total, 1), round(slowest, 1), round(median, 1), round(worst, 1)])
    print(conclusion(rows))
    if args.save:
        new = not args.save.exists()
        with args.save.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if new:
                writer.writerow(COLUMNS)
            writer.writerows(rows)


def conclusion(rows):
    """Supported = in every run, every client got the target. We stop at the first count that failed."""
    supported = 0
    counts = sorted({row[4] for row in rows})
    for count in counts:
        if min(row[6] for row in rows if row[4] == count) < TARGET:
            return f"Supported clients: {supported} (with {count}, some got fewer than {TARGET} images per second)"
        supported = count
    return f"Supported clients: at least {supported}, the largest number we tried"


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except aiohttp.ClientError as error:
        sys.exit(f"The load test stopped: {error}. Is the server running?")
