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
                    self.lo + np.array([393, 56, 22]),
                    self.hi - np.array([393, 56, 38]),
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
            shift += scale * (cam @ ((np.eye(3) - matrix) @ [0, 0, self.hi[2]]))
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


def studio(mesh, output, width=2100, aa=2):
    w = width * aa
    h = round(w * 0.405)
    cam = camera(16, 57) @ np.diag([1, -1, -1])
    scale = 0.925 * w / 790
    center = [0, 0, 6]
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
    photo.save(output, optimize=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Render the nominal stock from its open side."
    )
    parser.add_argument("stl", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        studio(Mesh(args.stl, Path(temp)), args.output)
