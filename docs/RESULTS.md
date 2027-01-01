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
| CPU engine with Java | Large scan | The 5 planes of section 2 | 100% |
| OpenCL engine with our CPU engine | `MRHead.nrrd` | The 4 valid planes of `planes.csv` | 100% |
| OpenCL engine with our CPU engine | Large scan | The 5 planes of section 2 | 99.92–100% |
| CUDA engine | | | Not measured yet |

The fifth plane of `planes.csv` is invalid, and both Java and our server refuse it. The [design document](DESIGN.md) explains why OpenCL can differ in a few pixels.

## 2. Computing time

Computing only: no image file and no network.

### Java, CPU and OpenCL on the same computer

Computer A, 31 December 2026, large scan, full images. We ran the comparison twice, and the table shows the median of each run.

- Our engines: 20 repeats after 5 warm-up slices.
- Java, the Ex1 engine with one thread: 300 repeats after 300 warm-up slices.
- To repeat: `python scripts/compare_engines.py --repeat 20 --java ../OOP-Ex1-3D-Volume-Projection`

| Slice | Image | Java | Our CPU engine | OpenCL | CUDA |
| --- | --- | --- | --- | --- | --- |
| Straight z | 640×880 | 2.6 / 2.0 ms | 66 / 75 ms | 4.6 / 4.3 ms | Not measured yet |
| Straight y | 640×880 | 3.5 / 1.9 ms | 58 / 82 ms | 3.0 / 4.2 ms | Not measured yet |
| Straight x | 880×880 | 16.1 / 15.9 ms | 77 / 95 ms | 4.9 / 6.7 ms | Not measured yet |
| Tilted 30° | 880×881 | 2.3 / 2.1 ms | 70 / 80 ms | 4.6 / 4.5 ms | Not measured yet |
| Tilted 45° | 880×880 | 2.5 / 2.3 ms | 67 / 76 ms | 4.0 / 3.6 ms | Not measured yet |

**What we see:**

- OpenCL is about 14 to 21 times faster than **our** CPU engine, which is slow because it is written in Python.
- Java is faster than OpenCL on this built-in graphics card in most of these slices. OpenCL is faster on straight x.
- The OpenCL time includes sending the plane to the card and getting the image back.
- The runs differ, so small differences between engines are not important.

### Java on another computer

Computer B, a volume of 500×500×500 random bytes, one thread, median of 1000 repeats after 1000 warm-up slices. Measured by Nerya; the full report is `docs/JAVA_BENCHMARK.md` on the branch [`nerya-cuda`](https://github.com/sarahgreen-dev/OOP-Ex5-MRI-Slice-Viewer/blob/nerya-cuda/docs/JAVA_BENCHMARK.md).

| Slice | Image | Java |
| --- | --- | --- |
| Straight z | 499×499 | 0.84 ms |
| Straight y | 499×499 | 0.84 ms |
| Tilted 45° | 499×538 | 0.93 ms |

**Do not compare this table directly with the one above:** the computer, the volume and the image sizes are different.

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

**On Computer A, while the plane moves, the server supports 20 clients with the CPU engine and 50 with OpenCL.**

"Supported" means that in every run, even the slowest client got at least 10 images per second. We tried only the numbers in the table, so the exact limit is between 20 and 50 for the CPU engine, and between 50 and 80 for OpenCL.

![Load test graph: images per second for the slowest client, from 1 to 100 clients](load_test.svg)

Images per second for the slowest client, median of 5 runs, and the lowest run in brackets:

| Clients | CPU | OpenCL | CUDA |
| --- | --- | --- | --- |
| 1 | 233 (129) | 387 (299) | Not measured yet |
| 5 | 60 (47) | 125 (107) | Not measured yet |
| 10 | 27 (23) | 55 (35) | Not measured yet |
| 15 | 18 (17) | 38 (28) | Not measured yet |
| 20 | 12.8 (11.6) | 30 (26) | Not measured yet |
| 50 | 5.6 (4.4) | 12.4 (11.4) | Not measured yet |
| 80 | 3.2 (2.6) | 7.8 (7.6) | Not measured yet |
| 100 | 2.8 (1.6) | 7.4 (5.8) | Not measured yet |

**How:** 1 January 2027, large scan, previews of a tilted plane, 5 seconds for each number of clients, connected to power. To repeat, start the server and run `python scripts/load_test.py --clients 1 5 10 15 20 50 80 100 --repeat 5`.

**Limits:**

- The simulated clients ran on the same computer as the server. They did not use Wi-Fi, and they also used some of its processor.
- The first OpenCL run was faster than the other four: it still gave 11.2 images per second with 100 clients. We did not check why.
- We started again after a first try, because another program was closed in the middle of it. In that try, the CPU engine supported only 10 clients.
- Full images are slower. In a short try, one client with the CPU engine got about 7 full images per second.

## 5. Server compared with WebGL

Not measured yet.
