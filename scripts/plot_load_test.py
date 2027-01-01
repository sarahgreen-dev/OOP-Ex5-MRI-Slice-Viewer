"""Draw the load test graph from the CSV file of load_test.py, as an SVG image.

Usage:  python scripts/plot_load_test.py results.csv graph.svg "Title of the graph"

One line for each engine: the images per second of the slowest client, the median of all the runs.
Use one CSV file for each computer, because results of different computers are not comparable.
"""
import csv
import math
import statistics
import sys
from html import escape

TARGET = 10
WIDTH, HEIGHT = 760, 440
LEFT, RIGHT, TOP, BOTTOM = 70, 640, 70, 380
COLORS = {"cpu": "#257de0", "opencl": "#f47230", "cuda": "#00b894"}    # an engine always keeps its color
NAMES = {"cpu": "CPU", "opencl": "OpenCL", "cuda": "CUDA"}
Y_TICKS = [1, 10, 100, 1000]


def read(path):
    """{engine: {clients: median images per second of the slowest client}}"""
    runs = {}
    with open(path, encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            if row["image"] == "preview":
                runs.setdefault(row["engine"], {}).setdefault(int(row["clients"]), []).append(
                    float(row["slowest_client"]))
    return {engine: {n: statistics.median(values) for n, values in sorted(counts.items())}
            for engine, counts in runs.items()}


def draw(lines, title):
    most = max(n for counts in lines.values() for n in counts)
    # Both axes are logarithmic: every step multiplies, so 1 and 1000 fit in one picture.
    x = lambda n: LEFT + (RIGHT - LEFT) * math.log(n) / math.log(most)
    y = lambda v: BOTTOM - (BOTTOM - TOP) * math.log10(max(v, 1)) / 3
    text = lambda px, py, words, more="": f'<text x="{px:.1f}" y="{py:.1f}" {more}>{escape(words)}</text>'

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" '
             'font-family="Segoe UI, Arial, sans-serif" font-size="13" fill="#666666">',
             f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>',
             text(LEFT, 26, title, 'font-size="16" font-weight="600" fill="#191919"'),
             text(LEFT, 48, "Images per second for the slowest client (both axes are logarithmic)")]
    for value in Y_TICKS:
        parts.append(f'<line x1="{LEFT}" x2="{RIGHT}" y1="{y(value):.1f}" y2="{y(value):.1f}" stroke="#e7e7e7"/>')
        parts.append(text(LEFT - 10, y(value) + 4, str(value), 'text-anchor="end"'))
    for n in sorted({n for counts in lines.values() for n in counts}):
        parts.append(text(x(n), BOTTOM + 20, str(n), 'text-anchor="middle"'))
    parts.append(text((LEFT + RIGHT) / 2, BOTTOM + 44, "Clients at the same time", 'text-anchor="middle"'))
    parts.append(f'<line x1="{LEFT}" x2="{RIGHT}" y1="{y(TARGET):.1f}" y2="{y(TARGET):.1f}" '
                 'stroke="#666666" stroke-width="1.5" stroke-dasharray="6 4"/>')
    parts.append(text(LEFT + 6, y(TARGET) + 17, f"Target: {TARGET} images per second"))
    for engine, counts in lines.items():
        points = " ".join(f"{x(n):.1f},{y(v):.1f}" for n, v in counts.items())
        color = COLORS[engine]
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2" '
                     'stroke-linejoin="round" stroke-linecap="round"/>')
        parts += [f'<circle cx="{x(n):.1f}" cy="{y(v):.1f}" r="4" fill="{color}" stroke="#ffffff" stroke-width="2"/>'
                  for n, v in counts.items()]
        last, value = list(counts.items())[-1]
        parts.append(text(x(last) + 12, y(value) + 4, f"{NAMES[engine]}: {value:.1f}", 'fill="#191919"'))
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as file:
        file.write(draw(read(sys.argv[1]), sys.argv[3]))
    print("Saved", sys.argv[2])
