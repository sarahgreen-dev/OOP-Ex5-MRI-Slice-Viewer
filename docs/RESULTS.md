# MRI Slice Viewer – Results

Only measured results. What we did not measure says "Not measured yet". How we test is in the [test plan](TEST_PLAN.md).

**Computers.** Results from different computers are not a direct comparison.

| Name | Processor | Graphics |
| --- | --- | --- |
| Computer A | Intel Core Ultra 5 125U | Intel Graphics, built into the processor |
| Computer B | Intel Core i5-1135G7 | Not used |

**Scans:** the large scan and `MRHead.nrrd`, described in the [README](../README.md#the-scans).

## 1. Same pixels as Java

Computer A, 31 December 2026. Each plane was compared once.

| Compared | Scan | Planes | Equal pixels |
| --- | --- | --- | --- |
| CPU engine with Java | `MRHead.nrrd` | The 4 valid planes of `planes.csv` | 100% |
| CPU engine with Java | Large scan | 4 planes | 100% |
| OpenCL engine with our CPU engine | `MRHead.nrrd` | The 4 valid planes of `planes.csv` | 100% |
| OpenCL engine with our CPU engine | Large scan | 5 planes | 99.92–100% |
| CUDA engine | | | Not measured yet |

The fifth plane of `planes.csv` is invalid, and both Java and our server refuse it. The [design document](DESIGN.md) explains why OpenCL can differ in a few pixels.

## 2. Computing time

Computing only: no image file and no network.

### CPU and OpenCL

Computer A, large scan, full images, median of 20 repeats after 5 warm-up slices. To repeat: `python scripts/compare_engines.py`.

| Slice | Image | CPU | OpenCL | CUDA |
| --- | --- | --- | --- | --- |
| Straight z | 640×880 | 65.6 ms | 3.4 ms | Not measured yet |
| Straight y | 640×880 | 67.3 ms | 3.0 ms | Not measured yet |
| Straight x | 880×880 | 99.5 ms | 5.5 ms | Not measured yet |
| Tilted 30° | 880×881 | 92.4 ms | 4.4 ms | Not measured yet |
| Tilted 45° | 880×880 | 86.8 ms | 4.0 ms | Not measured yet |

OpenCL is about 20 times faster than **our** CPU engine, which is slow because it is written in Python. This does not mean that it is 20 times faster than any CPU program.

### Java

Computer B, a volume of 500×500×500 random bytes, one thread, median of 1000 repeats after 1000 warm-up slices. Measured by Nerya; the full report is `docs/JAVA_BENCHMARK.md` on the branch [`nerya-cuda`](https://github.com/sarahgreen-dev/OOP-Ex5-MRI-Slice-Viewer/blob/nerya-cuda/docs/JAVA_BENCHMARK.md).

| Slice | Image | Java |
| --- | --- | --- |
| Straight z | 499×499 | 0.84 ms |
| Straight y | 499×499 | 0.84 ms |
| Tilted 45° | 499×538 | 0.93 ms |

**Do not compare this table directly with the one above:** the computer, the volume and the image sizes are different. Java on Computer A with the large scan: Not measured yet.

## 3. On a phone

Computer A as the server, 31 December 2026, large scan, one phone over home Wi-Fi. These are readings from the page, not averages: three for a full image with the CPU engine, and one for every other cell.

| | CPU | OpenCL |
| --- | --- | --- |
| Moving (preview), computing | 10 ms | 1 ms |
| Moving (preview), total | 28 ms | 13 ms |
| Stopped (full image), computing | 127–148 ms | 10 ms |
| Stopped (full image), total | 221–307 ms | 113 ms |

With OpenCL, computing is only 10 of the 113 ms. The rest is making the image file, sending it and showing it.

**The preview** made the movement smooth. In a browser on Computer A, with the CPU engine, the page went from 4–8 to about 57 images per second. Each number comes from moving a slider for 3 to 5 seconds.

## 4. Load test

How many clients the server supports: Not measured yet. The graph will be added here.

## 5. Server compared with WebGL

Not measured yet.
