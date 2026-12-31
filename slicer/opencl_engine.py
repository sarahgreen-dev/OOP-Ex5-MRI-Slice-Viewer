"""An engine that computes the slice on a graphics card, with OpenCL. Works on Intel, AMD and NVIDIA."""
import threading

import numpy as np

from slicer.engines import SliceEngine
from slicer.errors import EngineError
from slicer.plane import TINY

try:
    import pyopencl as cl
except ImportError:
    cl = None

# This code runs on the graphics card, once for every pixel, many pixels at the same time.
# It follows the Projector algorithm of Ex1, but goes straight to its pixel instead of walking.
KERNEL = """
#ifdef USE_DOUBLE
typedef double real;
typedef double3 real3;
#else
typedef float real;
typedef float3 real3;
#endif

__kernel void slice(__global const uchar *gray, int sx, int sy, int sz,
                    __constant real *plane, int width, __global uchar *image)
{
    int column = get_global_id(0), row = get_global_id(1);
    real3 start1 = vload3(0, plane), start2 = vload3(1, plane);
    real3 dir1 = vload3(2, plane), dir2 = vload3(3, plane);
    real step = plane[12], tiny = plane[13];

    /* Left and right end of this image row. As in Ex1, we step before we sample. */
    real3 left = start1 + dir1 * (real)(row + 1);
    real3 across = start2 + dir2 * (real)(row + 1) - left;
    real length = sqrt(dot(across, across)) / step;             /* in pixels */

    int first_column = (int)floor(width / (real)2 - length / 2 + (real)0.5);
    int n = column - first_column;
    uchar color = 0;                                            /* black outside the volume */
    if (n >= 0 && n <= (int)floor(length)) {
        real3 position = left;
        if (length >= tiny) position += across / length * (real)n;
        real3 nearest = floor(position + (real)0.5);
        if (nearest.x >= 0 && nearest.x < sx && nearest.y >= 0 && nearest.y < sy &&
            nearest.z >= 0 && nearest.z < sz)
            color = gray[(ulong)nearest.x + sx * ((ulong)nearest.y + sy * (ulong)nearest.z)];
    }
    image[(size_t)row * width + column] = color;
}
"""


class OpenClEngine(SliceEngine):
    name = "opencl"

    def __init__(self, volume):
        if cl is None:
            raise EngineError("The engine 'opencl' needs one more library: python -m pip install pyopencl")
        device = _find_graphics_card()
        self.device = device.name.strip()
        needed, largest = volume.gray.nbytes, device.max_mem_alloc_size
        if needed > largest:
            raise EngineError(f"The scan needs {needed / 1e6:.0f} MB, but {self.device} "
                              f"accepts at most {largest / 1e6:.0f} MB.")
        try:
            self._context = cl.Context([device])
            self._queue = cl.CommandQueue(self._context)
            self._real = np.float64 if device.double_fp_config else np.float32
            options = ["-DUSE_DOUBLE"] if device.double_fp_config else []
            self._kernel = cl.Kernel(cl.Program(self._context, KERNEL).build(options), "slice")
            flags = cl.mem_flags.READ_ONLY | cl.mem_flags.COPY_HOST_PTR
            self._gray = cl.Buffer(self._context, flags, hostbuf=volume.gray)      # copied once
            self._sizes = [np.int32(n) for n in volume.sizes]
            self._queue.finish()
        except cl.Error as error:
            raise EngineError(f"OpenCL failed on {self.device}: {error}") from error
        self._lock = threading.Lock()

    def slice(self, plane):
        numbers = [*plane.start1, *plane.start2, *plane.dir1, *plane.dir2, plane.step, TINY]
        flags = cl.mem_flags
        plane_buffer = cl.Buffer(self._context, flags.READ_ONLY | flags.COPY_HOST_PTR,
                                 hostbuf=np.array(numbers, self._real))
        image_buffer = cl.Buffer(self._context, flags.WRITE_ONLY, plane.width * plane.height)
        with self._lock:        # clients share one kernel, so its arguments are set by one at a time
            done = self._kernel(self._queue, (plane.width, plane.height), None, self._gray, *self._sizes,
                                plane_buffer, np.int32(plane.width), image_buffer)
        image = np.empty((plane.height, plane.width), np.uint8)
        cl.enqueue_copy(self._queue, image, image_buffer, wait_for=[done])     # waits for the result
        return image


def _find_graphics_card():
    try:
        platforms = cl.get_platforms()
    except cl.Error:
        platforms = []
    cards = [d for p in platforms for d in p.get_devices() if d.type & cl.device_type.GPU]
    if not cards:
        raise EngineError("OpenCL found no graphics card on this computer.")
    # A separate card is usually faster than one that is part of the processor.
    return min(cards, key=lambda d: bool(d.host_unified_memory))
