# Java engine benchmark (Ex1)

Baseline for comparing the server engines (CPU, OpenCL, CUDA).

| | |
| --- | --- |
| Date | 31 December 2026 |
| Program | `ProjectorBenchmark` from [Ex1](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection), unchanged |
| Processor | 11th Gen Intel Core i5-1135G7 @ 2.40GHz, 4 cores, 8 logical processors |
| Java | 25 (openjdk-25), amd64 |
| Threads used by the engine | 1 |
| Volume | 500×500×500 random bytes |
| Repetitions | 1000 warm-up and 1000 measured slices for each plane, one run |

| Plane | Image | Median | Median FPS | Worst 1% | Worst 1% FPS |
| --- | --- | --- | --- | --- | --- |
| Axis aligned (z=250) | 499×499 | 0.841 ms | 1189 | 0.954 ms | 1049 |
| Slowest axis (y=250) | 499×499 | 0.842 ms | 1188 | 0.974 ms | 1027 |
| Oblique, 45 degrees | 499×538 | 0.926 ms | 1080 | 3.007 ms | 333 |

**What is measured:** only the slice computation (`Projector.project`). Reading the file, gray mapping, PNG encoding and the network are not included.

**Limitations:** this is a single run on a laptop with other programs open and memory about 88% full. This may explain the slow worst 1% of the oblique plane, but we did not check it.
