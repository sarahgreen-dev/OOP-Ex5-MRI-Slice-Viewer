import gzip

import numpy as np
import pytest

from slicer.errors import VolumeError
from slicer.volume import load_volume


def write(path, voxels, kind="uint8", encoding="raw", sizes="2 2 2", extra=""):
    header = f"NRRD0004\ntype: {kind}\ndimension: 3\nsizes: {sizes}\nencoding: {encoding}\n{extra}\n"
    path.write_bytes(header.encode() + (gzip.compress(voxels) if encoding == "gzip" else voxels))
    return path


def test_gray_values_use_the_ex1_formula(tmp_path):
    volume = load_volume(write(tmp_path / "a.nrrd", bytes([10, 20, 30, 40, 50, 60, 70, 110])))
    assert volume.sizes == (2, 2, 2)
    # 255 * (v - 10) / 100, rounded
    assert volume.gray.tolist() == [0, 26, 51, 77, 102, 128, 153, 255]


@pytest.mark.parametrize("order, name", [("<", "little"), (">", "big")])
def test_16_bit_gzip_in_both_byte_orders(tmp_path, order, name):
    voxels = np.array([0, 1, 2, 3, 4, 5, 6, 1000], order + "i2").tobytes()
    volume = load_volume(write(tmp_path / "a.nrrd", voxels, "short", "gzip", extra=f"endian: {name}\n"))
    assert volume.gray.tolist() == [0, 0, 1, 1, 1, 1, 2, 255]


def test_constant_volume_is_black(tmp_path):
    assert set(load_volume(write(tmp_path / "a.nrrd", bytes([7] * 8))).gray) == {0}


def test_left_posterior_space_is_turned_to_right_anterior(tmp_path):
    extra = "space: left-posterior-superior\nspace directions: (0,1,0) (0,0,-1) (-1.3,0,0)\n"
    volume = load_volume(write(tmp_path / "a.nrrd", bytes(range(8)), extra=extra))
    assert volume.directions == ((0, -1, 0), (0, 0, -1), (1.3, 0, 0))


@pytest.mark.parametrize("change", [
    dict(voxels=bytes(7)),                                      # too short
    dict(voxels=bytes(9)),                                      # too long
    dict(voxels=bytes(8), kind="float"),
    dict(voxels=bytes(8), encoding="bzip2"),
    dict(voxels=bytes(8), sizes="2 2"),
    dict(voxels=b"", sizes="0 2 2"),
    dict(voxels=b"", sizes="1024 2 2"),
    dict(voxels=bytes(16), kind="short"),                       # endian is missing
    dict(voxels=b"\xff" * 16, kind="short", extra="endian: little\n"),  # negative
])
def test_bad_files_are_refused(tmp_path, change):
    with pytest.raises(VolumeError):
        load_volume(write(tmp_path / "a.nrrd", **change))


def test_other_bad_files(tmp_path):
    path = write(tmp_path / "a.nrrd", bytes(range(200)) * 5, encoding="gzip", sizes="10 10 10")
    path.write_bytes(path.read_bytes()[:-20])                   # damaged gzip
    with pytest.raises(VolumeError):
        load_volume(path)
    path.write_bytes(b"hello")
    with pytest.raises(VolumeError, match="not an NRRD"):
        load_volume(path)
    with pytest.raises(VolumeError):
        load_volume(tmp_path / "missing.nrrd")
