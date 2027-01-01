# MRI Slice Viewer – Test Plan

What we test, how, and what already passed. The requirements R1–R10 are in the [SRS](SRS.md), and the measured numbers are in [RESULTS](RESULTS.md).

**Status:** *Passed*, *Failed* or *Not tested yet*. Updated 1 January 2027.

## Automated tests

Run them with `python -m pytest`. There are 53 tests. Those that need a graphics card are skipped on a computer without one.

| What | How | Success | Req. | Status |
| --- | --- | --- | --- | --- |
| Reading scans | `test_volume.py`: small files with known values, 8 and 16 bit, both byte orders | The gray values follow the Ex1 formula | R1 | Passed |
| CPU slices and previews | `test_slicing.py`: a known layer, random planes against a direct copy of the Ex1 loops, and a preview against the full image | All pixels are equal | R3, R7 | Passed |
| OpenCL slices | `test_opencl.py`: random planes against the CPU engine | More than 99.9% equal pixels | R7 | Passed |
| Requests at the same time | `test_server.py` and `test_opencl.py`: parallel requests for different planes | Each one gets its own slice | R5 | Passed |
| QR address | `test_address.py`: simulated networks | The address follows the network; no code without a network | R4 | Passed |

## Compared with Java

| What | How | Success | Req. | Status |
| --- | --- | --- | --- | --- |
| CPU engine | The Ex1 engine and ours on the valid planes of `planes.csv`, and on five planes of the large scan | At least 99% equal pixels | R7 | Passed |
| OpenCL engine | Against our CPU engine, which equals Java in the row above | The same | R7 | Passed |
| CUDA engine | `scripts/compare_engines.py` on an NVIDIA card | The same | R2, R7 | Not tested yet |

## By hand, in a browser and on phones

| What | How | Success | Req. | Status |
| --- | --- | --- | --- | --- |
| Both scans | Start the server with each scan, and open the page | Correct sizes, memory and proportions | R1 | Passed |
| Phones | An Android phone and an iPhone: scan the QR code and drag on the picture | The page opens, and the slice follows the finger | R4 | Passed |
| Slice inside the cube | 1200 random planes in the browser, compared with the plane sent to the server | The drawn corners are on that plane and inside the box | R4 | Passed |
| Several clients | Two phones at the same time | Each phone shows its own slice | R5 | Passed |
| Another network | Move the computer to a phone hotspot | The QR code changes, and the page opens | R4 | Passed |

## Load and WebGL

| What | How | Success | Req. | Status |
| --- | --- | --- | --- | --- |
| Load test | 1, 5, 10, 20, 50 and more simulated clients | A graph, and the largest number of clients that still get 10 slices per second each | R6 | Passed for CPU and OpenCL; CUDA not tested yet |
| WebGL mode | The same plane in both modes | The same image | R9 | Not tested yet |
| Server against WebGL | Measure both modes on the same phone and scan | A complete table | R10 | Not tested yet |

## Error cases

The expected behaviour of every case is in section 5 of the [SRS](SRS.md). All of them belong to R8.

| What | How | Status |
| --- | --- | --- |
| Bad, truncated or unsupported scan file | Automated; a missing file and a wrong file were also tried on the real server | Passed |
| Bad plane, text that is not JSON, or a bad preview step | Automated; the server keeps running | Passed |
| Plane outside the scan | Automated; the pixels are black | Passed |
| Engine that does not exist; no graphics card, or a scan too large for it (OpenCL) | Automated, with a simulated card; no silent switch to another engine | Passed |
| The connection to the server is lost | By hand in a browser; a message appears, and the page reconnects | Passed |
| Moving faster than the server computes | By hand in a browser; old positions are skipped | Passed |
| CUDA without an NVIDIA card | On a computer without one, after the engine exists | Not tested yet |
| A phone that cannot run WebGL2 or hold the scan | After WebGL exists | Not tested yet |
