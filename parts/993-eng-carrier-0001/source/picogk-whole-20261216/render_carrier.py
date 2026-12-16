"""Render the full binary carrier STL with fixed V6f nominal dimensions.

Run with the PicoGK carrier.stl path and an output directory. Requires C++17
and Python with NumPy, SciPy, Pillow and Matplotlib. The rasterizer is built
under a temporary directory and all triangles are projected, including walls.
The labels are design inputs. The STL envelope is checked for scale and axes.
"""

import argparse
import ctypes as ct
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


class Mesh:
    def __init__(self, path, folder):
        with path.open("rb") as f:
            f.seek(80)
            self.count = struct.unpack("<I", f.read(4))[0]
        if (
            path.stat().st_size != 84 + 50 * self.count
            or not 0 < self.count < 50_000_000
        ):
            raise ValueError("Expected a binary STL carrier")
        self.data = np.memmap(path, dtype="u1", mode="r", offset=84)
        v = self.data.view("3f4,(3,3)f4,u2")["f1"]
        self.lo = v.min((0, 1)).astype(float)
        self.hi = v.max((0, 1)).astype(float)
        if (
            not np.isfinite(self.hi - self.lo).all()
            or np.abs(
                np.r_[
                    self.lo + np.array([296, 36.5, 22]),
                    self.hi - np.array([296, 36.5, 30]),
                ]
            ).max()
            > 2.0
        ):
            raise ValueError("Unexpected carrier envelope or units")
        lib = folder / "raster.so"
        subprocess.run(
            [
                "c++",
                "-O3",
                "-std=c++17",
                "-shared",
                "-fPIC",
                str(Path(__file__).with_name("raster.cpp")),
                "-o",
                str(lib),
            ],
            check=True,
        )
        fn = ct.CDLL(str(lib.resolve())).project
        fn.argtypes = [
            ct.c_void_p,
            ct.c_int,
            ct.c_void_p,
            ct.c_int,
            ct.c_int,
            ct.c_void_p,
            ct.c_void_p,
        ]
        fn.restype = ct.c_int
        self.fn = fn

    def view(self, cam, w, h, scale, center, shadow=False):
        matrix = np.eye(3)
        if shadow:
            matrix[:, 2] = [0.2, 0.12, 0.000001]
        mat = scale * cam @ matrix
        shift = np.array([w / 2, h / 2, 0]) - scale * (cam @ center)
        if shadow:
            shift += scale * (cam @ ((np.eye(3) - matrix) @ [0, 0, self.lo[2]]))
        m = np.ascontiguousarray(np.column_stack((mat, shift)), dtype=np.float64)
        d = np.full((h, w), -1.0e5, np.float32)
        n = None if shadow else np.zeros((h, w, 3), dtype=np.float32)
        if self.fn(
            self.data.ctypes.data,
            self.count,
            m.ctypes.data,
            w,
            h,
            d.ctypes.data,
            None if shadow else n.ctypes.data,
        ):
            raise ValueError("Invalid STL projection")
        return d, n


def camera(a, b):
    a, b = np.radians([a, b])
    x = np.array([np.cos(a), np.sin(a), 0])
    z = np.array([np.sin(a) * np.cos(b), -np.cos(a) * np.cos(b), np.sin(b)])
    return np.vstack([x, np.cross(x, z), z])


def studio(mesh, output, width=2400, aa=2):
    w = width * aa
    h = round(w * 0.438)
    cam = camera(17, 53)
    scale = 0.925 * w / 590
    center = [0, 0, 1]
    d, n = mesh.view(cam, w, h, scale, center)
    cast, _ = mesh.view(cam, w, h, scale, center, True)
    inside = d > -1e4
    mask = Image.fromarray((cast > -1e4).astype("uint8") * 255)
    soft = (
        np.asarray(mask.filter(ImageFilter.GaussianBlur(scale * 9)), np.float32) / 255
    )
    hard = (
        np.asarray(mask.filter(ImageFilter.GaussianBlur(scale * 3)), np.float32) / 255
    )
    yy, xx = np.where(inside)
    xyz = n[yy, xx]
    nx, ny, nz = xyz.T
    occlusion = np.zeros(len(yy), np.float32)
    for phi in np.arange(8) * np.pi / 4:
        block = np.zeros(len(yy), np.float32)
        for radius in (0.4, 1.3, 3.2, 7, 14):
            dx, dy = np.rint(
                radius * scale * np.array([np.cos(phi), np.sin(phi)])
            ).astype(int)
            dz = d[np.clip(yy + dy, 0, h - 1), np.clip(xx + dx, 0, w - 1)] - d[yy, xx]
            r = np.sqrt(dz * dz + dx * dx + dy * dy)
            slope = (dz * nz + nx * dx + ny * dy) / np.maximum(r, 0.1)
            block = np.maximum(
                block, np.clip(slope - 0.045, 0, 1) * np.exp(-r / (scale * 13))
            )
        occlusion += block / 8
    ax = xx / w
    diff = np.maximum(0.0, -0.58 * nx - 0.57 * ny + 0.55 * nz)
    spec = np.exp(-12 * (ny + 0.56) ** 2) * np.exp(-1.8 * (nx + 0.2) ** 2)
    rim = np.maximum(0.0, -ny) ** 3 + 0.4 * (1.0 - nz) ** 2
    x_window = (
        1.0
        + 0.40 * np.exp(-(((ax - 0.215) / 0.107) ** 2))
        - 0.22 * np.exp(-(((ax - 0.355) / 0.10) ** 2))
        + 0.42 * np.exp(-(((ax - 0.74) / 0.18) ** 2))
        - 0.12 * np.exp(-(((ax - 0.9) / 0.06) ** 2))
    )
    local_y = yy / h - (xx / w - 0.5) * 0.51
    tint2 = 0.10 * np.exp(-(((local_y - 0.33) / 0.21) ** 2)) + 0.045 * np.exp(
        -(((local_y - 0.71) / 0.085) ** 2)
    )
    fill = (
        0.055
        + 0.15 * np.exp(-(((ax - 0.87) / 0.12) ** 2))
        + 0.145 * np.exp(-(((ax - 0.20) / 0.11) ** 2))
    )
    value = (
        0.145 + fill + 0.285 * diff + 0.203 * spec * x_window + 0.115 * rim + tint2
    ) * (1 - 1.15 * occlusion)
    ground = 1 - 0.18 * soft - 0.24 * hard
    image = np.empty((h, w, 3), "uint8")
    for k, (tint, bg) in enumerate(zip([232, 244, 255], [246, 248, 249])):
        plane = image[:, :, k]
        plane[:] = (ground * bg).astype("uint8")
        plane[yy, xx] = np.clip(tint * value, 0, 255)
    photo = Image.fromarray(image).resize(
        (width, round(h / aa)), Image.Resampling.LANCZOS
    )
    photo.save(output / "carrier-studio.png", optimize=True)


def profile(mesh, angle):
    """Use visibility and depth changes for a shaded orthographic view."""
    from scipy.ndimage import maximum_filter, minimum_filter

    scale = 7
    depth, normals = mesh.view(
        camera(0, angle), 600 * scale, 88 * scale, scale, [0, 0, 0]
    )
    surface = depth > -1e4
    edges = maximum_filter(depth, 3) - minimum_filter(depth, 3) > 1.1 * scale
    fill = np.array([210, 226, 229], np.float32)
    ink = np.array([28, 60, 76], np.float32)
    tone = np.clip(
        (34 - depth / scale) * 0.006 + (0.7 - normals[:, :, 2]) * 0.17, 0, 0.52
    )
    tone[edges] = 1
    image = fill + (ink - fill) * tone[:, :, None]
    image[~(surface | edges)] = 255
    return image.astype("uint8")


def drawing(mesh, output):
    """Draw nominal design callouts over two views of the actual mesh."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig = plt.figure(figsize=(16, 10), dpi=160)
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set(xlim=(-360, 360), ylim=(0, 450))
    ax.axis("off")
    navy, accent, muted = "#102b3b", "#006c74", "#446574"
    orange = "#b84515"

    def label(x, y, t, size=11, c=navy, ha="left", **kw):
        ax.text(x, y, t, color=c, ha=ha, va="center", fontsize=size, **kw)

    def line(x, y, endx, endy, c=accent, lw=0.8):
        ax.plot((x, endx), (y, endy), color=c, lw=lw)

    def horizontal(x, foot, level, caption):
        direction = 1 if level > foot else -1
        for a in (-x, x):
            line(a, foot + direction * 2, a, level + direction * 4, lw=0.6)
            line(a - 2, level - 2, a + 2, level + 2, lw=1.6)
        line(-x, level, x, level)
        label(
            0,
            level,
            caption,
            13,
            accent,
            "center",
            weight="bold",
            bbox={"fc": "white", "ec": "none", "pad": 4},
        )

    def vertical(x, lo, hi, caption):
        for start, level in (lo, hi):
            line(start + 2, level, x + 4, level, lw=0.6)
            line(x - 2, level - 2, x + 2, level + 2, lw=1.6)
        line(x, lo[1], x, hi[1])
        label(x + 8, (hi[1] + lo[1]) / 2, caption, 13, accent, weight="bold")

    def mark(x, y, r):
        line(x - r, y, x + r, y, orange)
        line(x, y - r, x, y + r, orange)

    def leader(x, y, elbow, level, caption):
        sign = 1 if elbow > x else -1
        line(x, y, elbow, level)
        line(elbow, level, elbow + sign * 9, level)
        ax.plot(x, y, "o", color=accent, ms=3.3)
        label(
            elbow + sign * 13,
            level,
            caption,
            12,
            accent,
            "left" if sign > 0 else "right",
            weight="bold",
        )

    label(-331, 420, "993 Turbo    /    Engine carrier", 23, weight="bold")
    label(331, 425, "PicoGK     /     DESIGN STUDY", 12, accent, "right", weight="bold")
    label(331, 411, "993 115 021 53     •     Dimensions in mm", 11, muted, "right")
    line(-331, 396, 331, 396, navy, 1.1)

    top, front = 310, 136
    for level, angle in ((top, 90), (front, 0)):
        ax.imshow(
            profile(mesh, angle),
            extent=(-300, 300, level - 44, level + 44),
            interpolation="lanczos",
            origin="upper",
        )

    label(-331, 373, "01", 12, accent, weight="bold")
    label(-331, 358, "PLAN", 11, muted, weight="bold")
    horizontal(296, top + 23, 373, "592")
    vertical(314, (76, top - 36.5), (76, top + 36.5), "73")
    for x, y in [(-180, -23), (-160, -26)]:
        mark(x, top + y, 3.8)
    for x in (-50, 50):
        for y in (-20, 20):
            mark(x, top + y, 8)
    for x in (-20, 20):
        mark(x, top, 15)
    leader(-180, top - 25, -212, 245, "2 × Ø4")
    leader(-50, top - 25.5, -84, 245, "4 × Ø11")
    leader(20, top - 12.5, 68, 245, "2 × Ø25")

    line(-331, 219, 331, 219, "#bdcdd0")
    label(-331, 196, "02", 12, accent, weight="bold")
    label(-331, 181, "FRONT", 11, muted, weight="bold")
    horizontal(280, front - 19, 74, "560   eye centres")
    vertical(314, (240, front - 22), (65, front + 30), "52")
    for x in (-280, 280):
        mark(x, front, 19)
    leader(-280, front + 6.75, -230, 193, "2 × Ø13.5")
    line(-331, 47, 331, 47, navy, 1.1)
    label(-331, 24, "NOMINAL GEOMETRY", 11, accent, weight="bold")
    label(
        -205, 24, "Project dimensions only    /    No production tolerances", 11, muted
    )
    label(331, 24, f"{mesh.count:,} STL triangles", 11, muted, "right")

    fig.savefig(output / "carrier-drawing.png", pil_kwargs={"optimize": True})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        mesh = Mesh(args.source, Path(tmp))
        print(mesh.count, mesh.lo, mesh.hi)
        studio(mesh, args.output)
        drawing(mesh, args.output)
