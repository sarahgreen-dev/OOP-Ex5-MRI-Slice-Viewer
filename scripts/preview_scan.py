"""Save one picture with three middle slices of an 8-bit NRRD scan, to check its orientation.

Usage:  python scripts/preview_scan.py scan.nrrd preview.png
Needs Pillow:  python -m pip install -r requirements.txt

It expects what get_brain_scan.py writes: raw uint8 voxels, where x grows to the
person's right, y to the front and z to the top. Any other file is refused.
"""
import mmap
import sys

from PIL import Image, ImageDraw

HEIGHT = 440    # all three pictures use the same scale: millimetres per pixel


def read_header(data):
    end = data.find(b"\n\n")
    lines = data[:end].decode("ascii").splitlines()
    fields = dict(line.split(": ", 1) for line in lines if ": " in line and line[0] != "#")
    return fields, end + 2


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        fields, start = read_header(data)
        sx, sy, sz = map(int, fields["sizes"].split())
        steps = [tuple(map(float, v.strip("()").split(","))) for v in fields["space directions"].split()]
        dx, dy, dz = (steps[axis][axis] for axis in range(3))
        straight = steps == [(dx, 0, 0), (0, dy, 0), (0, 0, dz)] and min(dx, dy, dz) > 0
        if (fields["type"], fields["encoding"], fields["space"]) != \
                ("uint8", "raw", "right-anterior-superior") or not straight:
            sys.exit("This preview supports only the output of get_brain_scan.py.")

        layer = sx * sy
        z = start + (sz // 2) * layer
        axial = data[z:z + layer]
        y = sy // 2 * sx
        coronal = b"".join(data[start + k * layer + y:start + k * layer + y + sx] for k in range(sz))
        sagittal = b"".join(data[start + k * layer + sx // 2:start + (k + 1) * layer:sx] for k in range(sz))

    # name, voxels, size in voxels, size in mm, labels: left, right, top, bottom
    # All are mirrored sideways: doctors view the person's right side on the left.
    slices = [
        ("Axial (from below)", axial, (sx, sy), (sx * dx, sy * dy), "RLAP"),
        ("Coronal (from the front)", coronal, (sx, sz), (sx * dx, sz * dz), "RLSI"),
        ("Sagittal (from the side)", sagittal, (sy, sz), (sy * dy, sz * dz), "APSI"),
    ]
    scale = HEIGHT / max(mm[1] for _, _, _, mm, _ in slices)
    pictures = []
    for name, voxels, size, mm, labels in slices:
        image = Image.frombytes("L", size, voxels).transpose(Image.Transpose.ROTATE_180)
        pictures.append((name, image.resize((round(mm[0] * scale), round(mm[1] * scale))), labels))

    sheet = Image.new("L", (sum(p.width + 20 for _, p, _ in pictures) + 20, HEIGHT + 50), 40)
    draw = ImageDraw.Draw(sheet)
    left = 20
    for name, picture, (l, r, t, b) in pictures:
        sheet.paste(picture, (left, 35))
        draw.text((left, 10), name, fill=255)
        w, h = picture.size
        for text, x, y in ((l, 5, h // 2), (r, w - 12, h // 2), (t, w // 2, 4), (b, w // 2, h - 16)):
            draw.text((left + x, 35 + y), text, fill=255)
        left += w + 20
    sheet.save(sys.argv[2])
    print("Saved:", sys.argv[2])


if __name__ == "__main__":
    main()
