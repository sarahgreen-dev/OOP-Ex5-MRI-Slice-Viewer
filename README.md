# MRI Slice Viewer

A server that cuts 2D slices out of a large 3D MRI scan, for several phones at the same time.
It extends our [Ex1 project](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection).

**Status:** in progress. The server works with the CPU engine and a basic page. OpenCL, CUDA and the load test come next.

- [Requirements (SRS)](docs/SRS.md)
- [Design document](docs/DESIGN.md)
- [AI usage log](docs/AI_LOG.md)

**Who it is for:** students and teachers who want to look inside a head from any angle, on their own phone, without downloading the scan.

## Milestones

- [x] Requirements (SRS)
- [x] A real scan larger than 500×500×500
- [x] A server with a CPU engine, compared with the Ex1 Java engine
- [x] A client page: position, tilt by dragging, and the slice inside a cube
- [x] QR code that opens the page on a phone
- [x] Two phones at the same time, each with its own slice
- [ ] OpenCL and CUDA engines
- [ ] Load test: how many clients the server supports
- [ ] WebGL mode, and a comparison with the server

For demonstration only, not for medical use.

## Get the scan

The scan is too large for GitHub, so a script downloads and converts it. It needs Python 3.11 or newer, and about 800 MB of free disk space:

```
python scripts/get_brain_scan.py
```

The files are saved in a folder named `data`, next to the repository. The script checks the file's SHA-256 checksum and then writes `brain_250um.nrrd`.

| | |
| --- | --- |
| Size | 640 × 880 × 880 voxels |
| Voxel | 0.25 mm on every axis |
| Data type | uint8, 1 byte per voxel |
| In memory | 496 MB |

To see three slices and check the orientation:

```
python -m pip install -r requirements.txt
python scripts/preview_scan.py ../data/brain_250um.nrrd ../data/preview.png
```

## Run the server

```
python -m pip install -r requirements.txt
python -m slicer.server
```

Then open http://localhost:8000 on the same computer. The page shows one slice; choose a direction, move the slider to go through the whole head, and drag on the picture (or use the tilt sliders) for a diagonal slice, up to 45° each way. While the plane moves the server sends a small preview; the full image comes when it stops. A small cube shows where the slice is inside the scan.

To open the page on phones, start the server with `python -m slicer.server --host 0.0.0.0`, open http://localhost:8000/qr on the computer, and scan the code. The phones must be on the same network. If the computer moves to another network, the code changes by itself within a few seconds.

| Option | Meaning |
| --- | --- |
| `--volume scan.nrrd` | Another scan, such as `MRHead.nrrd` from Ex1 |
| `--engine cpu` | The engine; only `cpu` exists so far |
| `--host 0.0.0.0` | Also accept phones on the same network |
| `--port 8000` | The port |

## How the code is organised

| File | What it does |
| --- | --- |
| `slicer/volume.py` | Reads the scan and converts it to gray values 0–255 |
| `slicer/plane.py` | Checks the plane, with the rules of Ex1 |
| `slicer/engines.py` | The engine interface, and the CPU engine |
| `slicer/address.py` | Finds the address for phones, and makes the QR code |
| `slicer/server.py` | The web server |
| `slicer/web/index.html` | The client page |
| `slicer/web/qr.html` | The page with the QR code |

Run the tests with `python -m pytest`.

## Data credit

Lüsebrink, F., Sciarra, A., Mattern, H., Yakupov, R. & Speck, O. T1-weighted in vivo human whole brain MRI dataset with an ultrahigh isotropic resolution of 250 μm. *Scientific Data* 4, 170032 (2017). [doi:10.1038/sdata.2017.32](https://doi.org/10.1038/sdata.2017.32)

- **Original data:** [Dryad, doi:10.5061/dryad.38s74](https://doi.org/10.5061/dryad.38s74), released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- **The file we download:** an 8-bit version from the public OSF project [Human Brain 250µm](https://osf.io/2c2fx/). That project says its data came from Dryad, but does not state a licence of its own.
- **Our change:** we converted the file from NIfTI to NRRD. The voxel values are unchanged.
