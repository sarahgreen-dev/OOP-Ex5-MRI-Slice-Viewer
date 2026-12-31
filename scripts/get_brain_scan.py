"""Download the large brain MRI, check it, and convert it from NIfTI to NRRD.

Usage:  python scripts/get_brain_scan.py [folder]
The default folder is "data", next to the repository. Needs only Python 3.

Scan:   Luesebrink et al., 2017, Scientific Data, doi 10.1038/sdata.2017.32
Data:   https://doi.org/10.5061/dryad.38s74 (CC0)
Copy:   https://osf.io/2c2fx/ ("Human Brain 250um"), the 8-bit version used here
"""
import gzip
import hashlib
import struct
import sys
import time
import urllib.request
from pathlib import Path

URL = "https://osf.io/download/59msz/"
NIFTI_NAME = "sub-01_avg-04_T1w_uchar.nii.gz"
NRRD_NAME = "brain_250um.nrrd"
FILE_SIZE = 286_889_658
SHA256 = "692fc02a892456222dcda518ea21d71935c327842d8727ee9a34099bab8f3a9f"

MIN_SIZE = 500          # the course asks for at least 500 voxels on every axis
CHUNK = 1 << 20         # work on 1 MB at a time, so memory use stays small
ATTEMPTS = 5            # the OSF server sometimes fails for a moment


def is_complete(path):
    """True if the file has the published size and SHA-256 checksum."""
    if not path.exists() or path.stat().st_size != FILE_SIZE:
        return False
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == SHA256


def download(target):
    if is_complete(target):
        print("Already downloaded:", target)
        return
    part = target.with_name(target.name + ".part")
    for attempt in range(1, ATTEMPTS + 1):
        try:
            print(f"Downloading {FILE_SIZE / 1e6:.0f} MB (attempt {attempt})...", flush=True)
            request = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=60) as source, open(part, "wb") as out:
                while chunk := source.read(CHUNK):
                    out.write(chunk)
            if is_complete(part):
                part.replace(target)    # only a checked file gets the final name
                return
            print("The file arrived incomplete or changed.")
        except OSError as error:        # includes network and HTTP errors
            print("Download failed:", error)
        if attempt < ATTEMPTS:
            time.sleep(5)
    sys.exit("Could not download the scan. Try again later.")


def read_nifti_header(stream):
    """Read the NIfTI header and leave the stream at the first voxel."""
    header = stream.read(348)
    if len(header) != 348 or struct.unpack("<i", header[:4])[0] != 348 or header[344:348] != b"n+1\0":
        sys.exit("This is not a little-endian NIfTI-1 file.")
    dim = struct.unpack("<8h", header[40:56])
    datatype = struct.unpack("<h", header[70:72])[0]
    voxels_start = int(struct.unpack("<f", header[108:112])[0])
    sform_code = struct.unpack("<h", header[254:256])[0]
    # Three rows that turn a voxel index (i, j, k) into millimetres: right, anterior, superior.
    rows = [struct.unpack("<4f", header[start:start + 16]) for start in (280, 296, 312)]

    if dim[0] != 3 or datatype != 2:
        sys.exit("Expected a 3D volume of unsigned 8-bit voxels.")
    if sform_code <= 0:
        sys.exit("The file does not say how the scan is oriented.")
    stream.read(voxels_start - 348)
    return dim[1:4], rows


def nrrd_header(sizes, rows):
    """NIfTI and NRRD both store x first, so only the header changes, not the voxels."""
    columns = [tuple(row[axis] + 0.0 for row in rows) for axis in range(4)]
    vector = lambda v: "(" + ",".join(f"{number:.10g}" for number in v) + ")"
    return "\n".join([
        "NRRD0004",
        "# Source: Luesebrink et al., 2017, doi 10.1038/sdata.2017.32",
        "type: uint8",
        "dimension: 3",
        "space: right-anterior-superior",
        "sizes: " + " ".join(map(str, sizes)),
        "space directions: " + " ".join(vector(c) for c in columns[:3]),
        "kinds: domain domain domain",
        "encoding: raw",
        "space origin: " + vector(columns[3]),
        "", "",
    ]).encode("ascii")


def convert(source, target):
    part = target.with_name(target.name + ".part")
    with gzip.open(source, "rb") as nifti, open(part, "wb") as out:
        sizes, rows = read_nifti_header(nifti)
        if min(sizes) < MIN_SIZE:
            sys.exit(f"The scan is too small: {sizes}")
        out.write(nrrd_header(sizes, rows))
        expected = sizes[0] * sizes[1] * sizes[2]
        written, values = 0, set()
        while chunk := nifti.read(CHUNK):
            out.write(chunk)
            written += len(chunk)
            values.update(chunk)
    if written != expected:
        sys.exit(f"Expected {expected} voxels but found {written}.")
    part.replace(target)

    print("Sizes:       ", " x ".join(map(str, sizes)))
    print("Data type:    uint8 (1 byte per voxel)")
    print(f"In memory:    {expected:,} bytes = {expected / 1e6:.0f} MB")
    print("Voxel values:", min(values), "to", max(values))
    print("Saved:       ", target)


def main():
    default = Path(__file__).resolve().parents[2] / "data"
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else default
    folder.mkdir(parents=True, exist_ok=True)
    download(folder / NIFTI_NAME)
    convert(folder / NIFTI_NAME, folder / NRRD_NAME)


if __name__ == "__main__":
    main()
