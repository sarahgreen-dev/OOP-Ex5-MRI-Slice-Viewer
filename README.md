# MRI Slice Viewer

A server that cuts 2D slices out of a large 3D MRI scan, for several phones at the same time.
It extends our [Ex1 project](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection).

**Status:** in progress. The requirements and the scan are ready; the server is next.

- [Requirements (SRS)](docs/SRS.md)
- [AI usage log](docs/AI_LOG.md)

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
python -m pip install pillow
python scripts/preview_scan.py ../data/brain_250um.nrrd ../data/preview.png
```

## Data credit

Lüsebrink, F., Sciarra, A., Mattern, H., Yakupov, R. & Speck, O. T1-weighted in vivo human whole brain MRI dataset with an ultrahigh isotropic resolution of 250 μm. *Scientific Data* 4, 170032 (2017). [doi:10.1038/sdata.2017.32](https://doi.org/10.1038/sdata.2017.32)

- **Original data:** [Dryad, doi:10.5061/dryad.38s74](https://doi.org/10.5061/dryad.38s74), released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- **The file we download:** an 8-bit version from the public OSF project [Human Brain 250µm](https://osf.io/2c2fx/). That project says its data came from Dryad, but does not state a licence of its own.
- **Our change:** we converted the file from NIfTI to NRRD. The voxel values are unchanged.
