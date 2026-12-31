# MRI Slice Viewer – SRS

Version 0.1 · 31 December 2026 · Status: draft; the [README](../README.md#milestones) says what already works

This project extends [Ex1](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection), a Java program that cuts a 2D slice out of a 3D MRI scan.
Here a server does the cutting, and several phones use it at the same time.

**\[L\]** = asked for by the lecturer. **\[D\]** = our own design decision.

## Who it is for \[D\]

- **Students and teachers** who want to look inside a head from any angle, on their own phone, without installing a program or downloading a large scan.
- **In the course demo:** the lecturer and the class. They join with a QR code, and each one cuts the same scan with their own plane.

It is not for doctors or patients, and not for medical decisions.

**The scans are chosen by us; users do not upload their own.** A person's MRI is private medical information, and our server has no accounts and no protection for it. A large scan also takes hundreds of MB to send and to keep in memory.

## 1. Terms

| Term | Meaning |
| --- | --- |
| Voxel | A pixel in 3D: one number inside the scan |
| Volume | The whole 3D block of voxels, `sx*sy*sz` |
| Plane | The flat surface we cut along, given by 3 or 4 points in voxel coordinates, as in Ex1 |
| Slice | The 2D image we get on that plane |
| Engine | The part that computes a slice: CPU, OpenCL or CUDA |
| Client | The web page, on a phone or a computer |

## 2. How it works

1. The server reads an NRRD file once, converts it to gray values 0–255, and keeps it in memory.
2. The client sends only a plane, which is 9 or 12 numbers, and the image step: 1 for a full image, more for a small preview while the plane moves.
3. The selected engine computes the slice.
4. The server sends back only the slice image, never the volume. \[L\]

In WebGL mode (R9) the client downloads the volume once and computes the slice itself.

## 3. Requirements

R1–R8 are the core. R9–R10 start only after R1–R7 work.

| ID | Requirement | Done when |
| --- | --- | --- |
| R1 | Load a volume of at least 500×500×500 voxels \[L\], and also the small `MRHead.nrrd` | The server reports the sizes and the memory used |
| R2 | A CUDA engine that keeps the volume in GPU memory \[L\] | It gets a plane and returns only an image, on a real NVIDIA card |
| R3 | A CPU engine in the same server, for comparison and backup \[D\] | One setting selects the engine |
| R4 | A client page opened with a QR code: drag the plane, see the slice, see the plane inside the cube \[D\] | Works on Android and iPhone |
| R5 | Several clients at once, each with its own plane \[L\] | Two phones get different slices at the same time |
| R6 | A load test with a growing number of clients \[L\] | A graph, and one sentence: how many clients the server supports |
| R7 | The slices match the Ex1 Java engine on the planes in `planes.csv` \[D\] | The percentage of identical pixels, and an explanation of the rest |
| R8 | Clear error messages \[D\] | No blank screen in any case of section 5 |
| R9 | A WebGL2 mode in the same page, at least for `MRHead.nrrd` \[D\] | The same plane gives the same image in both modes |
| R10 | A server / WebGL comparison \[D\] | A table: time to first slice, response time, data downloaded, memory |

An extra, after R1–R7: choosing in the page between our two scans, `MRHead.nrrd` and the large scan. \[D\]

## 4. Rules for computing a slice

All engines follow the same rules, so their images can be compared.

- **Geometry:** the plane checks, the image size and the row loop are those of the [Ex1 SRS](https://github.com/sarahgreen-dev/OOP-Ex1-3D-Volume-Projection/blob/main/docs/SRS.md), sections 2.3–2.4 and Appendix A.
- **Nearest voxel:** `i = floor(px + 0.5)`, and the same for `j` and `k`. No interpolation.
- **Outside the volume:** the pixel is 0 (black).
- **Gray values:** the same formula as `GrayscaleMapper` in Ex1, using the minimum and maximum of the whole volume.
- **Precision:** Java computes in `double`. A GPU engine may use `float`, so points that fall exactly between two voxels can differ. We count these pixels and report them (R7).

## 5. Edge cases

The [test plan](TEST_PLAN.md) says which of them were tested.

| Case | Expected behaviour |
| --- | --- |
| Not an NRRD file, a truncated file, or an unsupported type | The server does not start, and says what is wrong with the file |
| Signed data with a negative voxel | Rejected, as in Ex1 |
| Plane with a wrong number of values, text, NaN or infinity | The request is rejected with a reason; the server keeps running |
| Invalid plane, such as legs of different lengths or points on one line | The same |
| Output image larger than 4096 on a side | The same |
| Plane partly or fully outside the volume | Valid: the outside pixels are black |
| CUDA selected, but there is no NVIDIA card | A clear message that names the available engines; no silent switch to another engine |
| The volume does not fit in GPU memory | A clear message with the needed and the available memory |
| The server stops while a client is connected | The page says the connection was lost and tries to reconnect |
| A client sends planes faster than they are computed | Only its latest plane is computed |
| The device cannot run WebGL2 or cannot hold the volume | A message, and the page stays in server mode |

## 6. Performance targets

These are our own targets, not course requirements. \[D\]

- At least 99% identical pixels compared with Java (R7).
- Under 100 ms from drag to displayed image, for most requests.
- Supported clients = the largest number that still gets 10 slices per second each. Tested with 1, 5, 10, 20, 50 and more simulated clients.

Every result states the machine, the CPU or GPU name, the volume size and the number of repetitions.
CUDA results are published only if they were measured on a real NVIDIA card.

## 7. Test data

- `MRHead.nrrd` from Ex1, for the comparison with Java.
- `brain_250um.nrrd`, the large scan, for the size and speed tests. Sizes and sources of both are in the [README](../README.md#the-scans).
- Tiny artificial volumes with known values, so the expected slice can be worked out by hand.

The large scan is not stored in Git, only the script that downloads and converts it.

**Proportions:** we do not stretch `MRHead.nrrd` into a 500×500×500 cube, because that would change the shape of the head. \[D\]

## 8. Out of scope

- Medical use. The page says: "For demonstration only, not for medical use".
- A permanent cloud service, user accounts and a database. The [design document](DESIGN.md) describes the options.
- Interpolation and 3D surface reconstruction.
- Uploading scans by users.

## 9. Open questions

1. Which NVIDIA machine will run the CUDA engine?
2. What are the terms of use of `MRHead.nrrd`, and how should it be credited?
