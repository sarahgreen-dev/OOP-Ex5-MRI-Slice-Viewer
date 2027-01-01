# AI usage log

The course asks us to state where we used AI. We add an entry for every step.
"Approved by" names who read and approved the result; one of us is enough.
Each of us logs her own work. Nerya's entries will be merged into this file at the end.

## 1 · 31 December 2026 · SRS

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a short SRS based on our requirements: R1–R10, edge cases and what is out of scope.
- **The AI did:** read our requirements and the Ex1 code and SRS, then wrote the first draft of `docs/SRS.md` and this log. No code was written.
- **Decisions suggested by the AI, for us to approve:** the details of the "Expected behaviour" column in section 5. Mainly: no silent switch to another engine when CUDA is missing, the server refuses to start on a bad file, and the page tries to reconnect by itself.
- **Approved by:** Sarah, with the change below
- **Changed after our review:** the AI's draft stretched the scan into a 500×500×500 cube, which would change the shape of the head. Sarah rejected this, and it was removed from the SRS.

## 2 · 31 December 2026 · Large scan

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a real scan of at least 500 voxels on every axis, a script that downloads and converts it, and a check that the head is not flipped or distorted.
- **The AI did:** found the scan and checked its source and licence, wrote `scripts/get_brain_scan.py` and `scripts/preview_scan.py`, and wrote the README.
- **How it was checked:** the SHA-256 checksum matches; six voxels are equal in the original file and in the Ex1 Java reader; three slices were drawn.
- **Our decision:** Sarah chose a real scan instead of the enlarged one that the AI recommended.
- **Approved by:** Sarah

## 3 · 31 December 2026 · Server with a CPU engine

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a first server with a CPU engine, and a basic client page.
- **The AI did:** wrote the `slicer` package, the page and the tests.
- **How it was checked:** 40 automated tests pass. Slices were compared with the Ex1 Java engine: the four valid planes of `planes.csv` on `MRHead.nrrd`, and four planes on the large scan. All pixels were identical, and both programs refused the invalid fifth plane. The page was checked in a desktop browser at phone size, not yet on a real phone.
- **Changed after our review:** Sarah noticed that the page could not cut diagonally. The AI added two tilt sliders. Five tilted planes, on both scans, were checked with a separate calculation: the angles and sizes were right, and at least 99.99% of the pixels were equal.
- **Our decision:** Sarah asked for tilting by dragging with a finger or a mouse, and to keep the sliders as a second option. The AI wrote it. It was checked with a mouse and with simulated touch events.
- **Approved by:** Sarah

## 4 · 31 December 2026 · Smooth dragging

- **Tool:** Claude Code (Claude Opus 5.6)
- **The problem:** Sarah opened the page on a real phone and saw it jump between images (148 ms to compute, 307 ms in total).
- **The AI did:** suggested and wrote a small preview while the plane moves, and the full image when it stops. Sarah suggested going below half size, so the longer side of the preview is at most 300 pixels.
- **How it was checked:** 42 automated tests pass. In a browser on the server's computer, the page went from 4–8 to about 57 images per second. Sarah then checked it on her phone and was happy with it: 10 ms to compute and 28 ms in total while moving.
- **Approved by:** Sarah

## 5 · 31 December 2026 · The plane inside a cube

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a drawing that shows where the slice is inside the scan.
- **The AI did:** wrote the cube in `slicer/web/index.html`. The phone draws it; the server does no extra work.
- **How it was checked:** for 1200 random planes on both scan shapes, the corners of the drawn plane were on the plane that is sent to the server and inside the box. The page still shows about 55 images per second in a browser on the server's computer. Sarah then opened it on her phone.
- **Approved by:** Sarah

## 6 · 31 December 2026 · Design document

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** the documents we also had in earlier assignments, and an answer to "who is this for?" and "do users upload scans?".
- **The AI did:** wrote `docs/DESIGN.md`, added the milestones to the README, and suggested who the users are and why they do not upload scans (SRS).
- **How it was checked:** the text was compared with the code and with our measurements.
- **Approved by:** Sarah

## 7 · 31 December 2026 · QR code

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a QR code on the computer that opens the page on a phone, and changes when the network changes.
- **The AI did:** wrote `slicer/address.py`, `slicer/web/qr.html` and tests, and added the library `segno`, which draws the code.
- **How it was checked:** 47 automated tests pass. A separate QR reader read the right address from a picture of the screen. A change of network and a lost connection were simulated, and the page followed them. Sarah scanned the code with her phone and the page opened. Sarah later moved the computer to a phone hotspot, and the page opened there too. She also used two phones at the same time, each with its own slice.
- **Approved by:** Sarah

## 8 · 31 December 2026 · Flicker when the movement stops

- **Tool:** Claude Code (Claude Opus 5.6)
- **The problem:** Sarah saw a short flicker on her phone just before the full image appears.
- **The AI did:** changed the page to draw an image only after it is decoded, and moved the preview by about one voxel so that it lies exactly under the full image.
- **How it was checked:** in a browser, the preview and the full image now line up on three slices, straight and tilted. Sarah then checked on her phone that the flicker is gone.
- **Approved by:** Sarah

## 9 · 31 December 2026 · OpenCL engine

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** an engine that computes on the graphics card that Sarah's laptop already has.
- **The AI did:** wrote `slicer/opencl_engine.py`, its tests and `scripts/compare_engines.py`.
- **How it was checked:** 53 automated tests pass. On the large scan at least 99.92% of the pixels are equal to the CPU engine, and all of them on the valid planes of `planes.csv`. The page was checked in a browser. On Sarah's phone, computing took 1 ms while moving and 10 ms when stopped.
- **Also:** the AI rewrote the README with step-by-step instructions, as Sarah asked.
- **Approved by:** Sarah

## 10 · 31 December 2026 · Organising the documents

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** few, short and exact documents: a scope section, a test plan and a results page, with every fact in one place only. Sarah wrote the list of documents and the rules.
- **The AI did:** wrote `docs/TEST_PLAN.md` and `docs/RESULTS.md`, and moved the measurements there from the README and the design document. No code was changed.
- **How it was checked:** the numbers were compared with our earlier measurements and with Nerya's report, the links were checked, and the automated tests and the lost-connection message were run again.
- **Approved by:** Sarah

## 11 · 31 December 2026 · Java on the same computer

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** a fair comparison: the Ex1 Java engine, our CPU engine and OpenCL on one computer, with the same scan and planes.
- **The AI did:** added `scripts/JavaBenchmark.java` and the option `--java` to `scripts/compare_engines.py`. The Ex1 project was not changed.
- **How it was checked:** on all five planes the Java image and our CPU image had the same checksum. The comparison was run twice, and both results are shown.
- **Result:** Java was faster than OpenCL on this computer in most slices.
- **Approved by:** Sarah

## 12 · 1 January 2027 · Load test

- **Tool:** Claude Code (Claude Opus 5.6)
- **We asked for:** simulated clients, and a graph that shows how many clients the server supports.
- **The AI did:** wrote `scripts/load_test.py` and `scripts/plot_load_test.py`, and measured the CPU and OpenCL engines.
- **How it was checked:** the simulated slices really show the head and move, and a stopped server gives a clear message. Each engine was measured in 5 runs, and we count only what worked in all of them.
- **Problem we found:** in the first try, another program was closed in the middle and the numbers jumped. We measured again with the same rule, and we mention both tries in the results.
- **Approved by:** Sarah
