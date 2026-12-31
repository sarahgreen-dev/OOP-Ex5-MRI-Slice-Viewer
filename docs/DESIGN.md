# MRI Slice Viewer – Design Document

Companion to the [SRS](SRS.md) · Version 0.1 · 31 December 2026

It describes what is built today: the server, the CPU engine and the client page. The GPU engines will be added here when they work.

## 1. Design goals

- **Correct:** the same slices as the Ex1 Java engine.
- **Smooth on a phone:** the picture follows the finger.
- **Easy to extend:** a new engine is one new class. The server and the page do not change.
- **Easy to test:** every part can be tested alone, without a browser or a graphics card.

## 2. How the data flows

```
Server, once:      NRRD file --load_volume--> Volume --create_engine--> SliceEngine

Every slice:       page: sliders or drag --> 4 corners of the plane
                     --POST /api/slice-->
                   server: parse_plane --> Plane --SliceEngine.slice--> gray image --> PNG or JPEG
                     --only the image-->
                   page: shows the slice, and draws it inside the cube
```

## 3. Parts

| File | Job | Main members |
| --- | --- | --- |
| `slicer/volume.py` | Reads the scan and converts it to gray values 0–255 | `load_volume(path)`, `Volume` |
| `slicer/plane.py` | Checks a plane with the rules of Ex1. A `Plane` that exists is valid | `parse_plane(points, step)`, `Plane` |
| `slicer/engines.py` | The engine interface and the CPU engine | `SliceEngine`, `CpuEngine`, `create_engine` |
| `slicer/server.py` | The web server and its command-line options | `create_app`, `main` |
| `slicer/address.py` | Finds the address that phones should open, and draws it as a QR code | `phone_url`, `network_address`, `qr_image` |
| `slicer/errors.py` | The errors we expect: bad file, bad plane, missing engine, no address for phones | `VolumeError`, `PlaneError`, `EngineError`, `AddressError` |
| `slicer/web/index.html` | The client page: controls, dragging, the picture and the cube | |
| `slicer/web/qr.html` | The QR code, for the computer's screen | |

## 4. The requests

| Request | Answer |
| --- | --- |
| `GET /` | The page |
| `GET /qr` | The page with the QR code |
| `GET /api/address` | The address for phones, and its QR code as an SVG picture |
| `GET /api/info` | Name, sizes, directions and memory of the scan, and the engine name |
| `POST /api/slice` with `{"points": [...], "step": 1}` | The slice. The header `X-Compute-Ms` holds the computing time |

`points` are 3 or 4 points in voxels, as in Ex1. A bad request gets an error message with the reason, and the server keeps running.

## 5. Why it is built this way

All of these are our own decisions, unless marked as the lecturer's.

- **The scan stays on the server** (asked for by the lecturer). It takes 496 MB, and one slice is far smaller.
- **Engines behind one interface.** `SliceEngine` has one main method, `slice(plane)`. We can compare engines fairly and work on them at the same time.
- **No silent switch to another engine.** If CUDA is missing, the server says so and stops. Otherwise we could show a CPU result and call it CUDA.
- **Python, although Java is faster on a CPU.** Python connects easily to CUDA, and there the heavy work runs on the graphics card, not in Python. The price is a slow CPU engine: NumPy builds large temporary tables (about 34 MB for one 640×880 slice), while the Java loop works pixel by pixel and allocates nothing. So we always show Java next to our own engines.
- **Work runs in a separate thread.** The server can answer other clients while a slice is computed.
- **Only the newest position is requested.** The page runs one request at a time, so old positions do not wait in a queue.
- **A small preview while moving.** See section 6.
- **The page computes the corners of the plane.** The server treats straight and tilted planes the same way.
- **The QR code follows the network.** The computer's address changes when it moves to another Wi-Fi or a hotspot. The QR page asks for the address every 3 seconds, and hides the code when there is no network, so nobody scans an old one.
- **The phone draws the cube.** It already has the plane and the picture, so the server does no extra work.

## 6. Preview while moving

**Problem.** On a real phone every image took 307 ms, and the picture jumped.

**Decision.** While the plane moves, the page asks for a smaller image: the longer side is at most about 300 pixels. For a straight slice of the large scan this is every third pixel in every third row, a ninth of the pixels. After 150 ms without movement it asks for the full image.

- The preview is a JPEG: small, but not exact.
- A new image is drawn only after it is fully decoded, and the preview is placed exactly where the full image will be. This avoids a flicker or a jump when the full image arrives.
- The full image is a PNG, which keeps every pixel. Only full images are compared with Java.

| Measured on 31 December 2026, CPU engine, large scan | Full image | Preview |
| --- | --- | --- |
| Phone over home Wi-Fi, computing | 127–148 ms | 10 ms |
| Phone over home Wi-Fi, total | 221–307 ms | 28 ms |
| Images per second, in a browser on the server's computer | 4–8 | about 57 |

The server ran on an Intel Core Ultra 5 125U. The phone numbers are single readings from the page, not averages.

**Price.** The picture is less sharp while it moves.

## 7. Where errors are caught

| Situation | Caught in | Result |
| --- | --- | --- |
| Bad, truncated or unsupported scan file | `volume.py` | The server does not start, and says why |
| Engine that does not exist | `engines.py` | The server does not start, and lists the available engines |
| Bad plane or bad `step` | `plane.py` | Status 400 with the reason |
| No network, or a server that accepts only its own computer | `address.py` | The QR page explains the problem instead of showing a code |
| Text that is not JSON | `server.py` | Status 400 with the reason |
| Request larger than 4096 bytes | `server.py` | Status 413 |
| The server does not answer | the page | A message, and a new attempt every 2 seconds |

## 8. Tests

Run them with `python -m pytest`.

| File | What it checks |
| --- | --- |
| `tests/test_volume.py` | Reading files, and refusing bad ones |
| `tests/test_slicing.py` | Known slices, random planes against a direct copy of the Ex1 loops, previews, and bad planes |
| `tests/test_address.py` | The address for phones, and following a change of network |
| `tests/test_server.py` | Clients at the same time, image types, and bad requests |

The pages have no automated tests. The client page was checked in a browser and on a phone; the [AI usage log](AI_LOG.md) says how for every step.

## 9. Known limits

- The CPU engine is slow for full images of the large scan.
- The connection has no password. Anyone on the same network can open the page while `--host 0.0.0.0` is used.
- Without a cloud server, the phones must be on the same network as the computer.
- The server holds one scan at a time.
