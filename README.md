# MRI Slice Viewer

A server that cuts 2D slices out of a large 3D MRI scan, for several phones at the same time.
It extends our [Ex1 project](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection).

**Status:** in progress. The server works with a CPU engine and an OpenCL engine. CUDA comes next.

- [Requirements (SRS)](docs/SRS.md)
- [Design document](docs/DESIGN.md)
- [Test plan](docs/TEST_PLAN.md)
- [Results](docs/RESULTS.md)
- [AI usage log](docs/AI_LOG.md)

**Who it is for:** students and teachers who want to look inside a head from any angle, on their own phone, without downloading the scan.

## Scope

**In scope:**

- Two scans: the large brain scan, and the small `MRHead.nrrd` from Ex1
- A server with CPU, OpenCL and CUDA engines
- Several clients at the same time, who join with a QR code
- A load test, and a comparison with WebGL

The milestones below show which parts already work.

**Out of scope:** medical use, a permanent cloud service and more; see [section 8 of the SRS](docs/SRS.md#8-out-of-scope).

## Milestones

- [x] Requirements (SRS)
- [x] A real scan larger than 500×500×500
- [x] A server with a CPU engine, compared with the Ex1 Java engine
- [x] A client page: position, tilt by dragging, and the slice inside a cube
- [x] QR code that opens the page on a phone
- [x] Two phones at the same time, each with its own slice
- [x] OpenCL engine
- [ ] CUDA engine
- [x] Load test with the CPU and OpenCL engines
- [ ] Load test with the CUDA engine
- [ ] WebGL mode, and a comparison with the server

For demonstration only, not for medical use.

## How to use

Only one computer needs the code and the scan. Everyone else just opens the page in a browser.

### On the computer that runs the server

You need Python 3.11 or newer, Git, and about 800 MB of free disk space.

1. Download the code and the libraries:

   ```
   git clone https://github.com/sarahgreen-dev/OOP-Ex5-MRI-Slice-Viewer.git
   cd OOP-Ex5-MRI-Slice-Viewer
   python -m pip install -r requirements.txt
   ```

2. Download the scan, once (287 MB):

   ```
   python scripts/get_brain_scan.py
   ```

3. Start the server, and leave the window open:

   ```
   python -m slicer.server --host 0.0.0.0
   ```

   With a graphics card it is much faster. Install `pyopencl` once, and add the engine:

   ```
   python -m pip install pyopencl
   python -m slicer.server --host 0.0.0.0 --engine opencl
   ```

4. Open http://localhost:8000/qr on the same computer. A QR code appears.

`--host 0.0.0.0` lets every device on the network open the page. Without it, only this computer can. Press Ctrl+C to stop the server.

### On a phone

1. Connect to the same Wi-Fi or hotspot as the computer.
2. Scan the QR code with the camera, and open the link.
3. Choose a direction: from below, from the front or from the side.
4. Move the top slider to go through the head.
5. Drag on the picture to tilt the slice, up to 45° each way. The two lower sliders do the same.
6. Look at the small cube to see where the slice is. The button under it makes the slice straight again.

While you move, the picture is less sharp. The full image comes when you stop.

### If it does not work

| Problem | What to do |
| --- | --- |
| The phone cannot open the page | Check that it is on the same network, and that the address starts with `http`, not `https`. Some public networks block it; use a phone hotspot |
| It worked, and stopped after changing networks | Scan the code again. It changes by itself within a few seconds |
| Windows asks about network access | Allow Python on the network you are using |
| The server does not start | Read the last line in the window; it says why |

## The scans

**`MRHead.nrrd`** is the small scan from [Ex1](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection/tree/main/data): 256 × 256 × 130 voxels, 9 MB in memory. Use it with `--volume`.

**The large scan** is a real MRI of a human head. It is too large for GitHub, so `scripts/get_brain_scan.py` downloads and converts it. The files are saved in a folder named `data`, next to the repository. The script checks the file's SHA-256 checksum and then writes `brain_250um.nrrd`.

| | |
| --- | --- |
| Size | 640 × 880 × 880 voxels |
| Voxel | 0.25 mm on every axis |
| Data type | uint8, 1 byte per voxel |
| In memory | 496 MB |

To see three slices and check the orientation:

```
python scripts/preview_scan.py ../data/brain_250um.nrrd ../data/preview.png
```

## Server options

| Option | Meaning |
| --- | --- |
| `--volume scan.nrrd` | Which scan to load: the large one (the default) or `MRHead.nrrd` |
| `--engine opencl` | Compute on a graphics card (Intel, AMD or NVIDIA). Needs `python -m pip install pyopencl`. The default is `cpu` |
| `--host 0.0.0.0` | Also accept phones on the same network |
| `--port 8000` | The port |

## For developers

The [design document](docs/DESIGN.md) explains how the code is organised. Run the tests with `python -m pytest`.

## Data credit

**Large scan:** Lüsebrink, F., Sciarra, A., Mattern, H., Yakupov, R. & Speck, O. T1-weighted in vivo human whole brain MRI dataset with an ultrahigh isotropic resolution of 250 μm. *Scientific Data* 4, 170032 (2017). [doi:10.1038/sdata.2017.32](https://doi.org/10.1038/sdata.2017.32)

- **Original data:** [Dryad, doi:10.5061/dryad.38s74](https://doi.org/10.5061/dryad.38s74), released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- **The file we download:** an 8-bit version from the public OSF project [Human Brain 250µm](https://osf.io/2c2fx/). That project says its data came from Dryad, but does not state a licence of its own.
- **Our change:** we converted the file from NIfTI to NRRD. The voxel values are unchanged.

**Small scan:** `MRHead.nrrd` is a sample data set of [3D Slicer](https://www.slicer.org/). According to its [SampleData module](https://github.com/Slicer/Slicer/blob/main/Modules/Scripted/SampleData/SampleData.py), it was donated by the person in the scan, to be used without any restrictions. We use the copy we received with the Ex1 assignment. Its checksum is different from the one listed in that module.
