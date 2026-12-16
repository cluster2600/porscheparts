"""Use native PicoGK to pick interior samples, then test them on two patch plans."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from cavity_boundary import boundary
from condition_bound import cross, diff, dot, integer_points
from lattice_bound import altitude
from verify_plan import checked, decimals, quality, require, sha

CAVITIES = "31240b0f8fc70ba96fafe283dff0db704792d91233473966c37242c63b24ea1f"
H11 = "53921bd69d71fbf5326b1a0b723e68dd811a8e1ff455c969acc2e24d71ed4924"
PATCHES = {
    "H14": "ff4012afd3db3120a7652e1d2175a6a5a2d43801edee5546d1059f752a9eb7ba",
    "H11": "06667377533027fea29ff6bd04db399c63fe82b1cdeea491af16a808827baa8d",
}


def det(tet):
    a, b, c, d = tet
    return dot(diff(b, a), cross(diff(c, a), diff(d, a)))


def allocation(tet):
    """A valid four-way split requires all four barycentric lower bounds."""
    scale = 10**10
    front, back = [1] * 3, [1] * 3
    altitude(tet.tolist(), scale, front)
    altitude(tet[::-1].tolist(), scale, back)
    # altitude rounds *up*. Subtract one unit for a conservative real bound.
    lower = [k - 1 for k in front + [back[0]]]
    return {
        "denominator": scale,
        "lower_numerators": lower,
        "lower_sum": sum(lower) / scale,
        "excluded": sum(lower) > scale,
    }


def split(tets, point):
    """Test strict inclusion and partition in one shared dyadic unit."""
    require(np.isfinite(point).all(), "Non-finite point")
    coords = integer_points(np.vstack([tets.reshape(-1, 3), point]))
    p = coords.pop()
    hits = []
    for i in range(len(tets)):
        t = coords[4 * i : 4 * i + 4]
        total = det(t)
        require(total > 0, "Nonpositive source")
        parts = [det(t[:j] + [p] + t[j + 1 :]) for j in range(4)]
        require(sum(parts) == total, "Volume identity failed")
        if min(parts) > 0:
            hits.append((i, min(parts) / total))
    require(len(hits) == 1, "Sample is not strictly inside one cell")
    i, smallest = hits[0]
    children = np.tile(np.arange(4), (4, 1))
    np.fill_diagonal(children, 4)
    require(
        boundary(children.tolist()) == boundary([[0, 1, 2, 3]]), "Split broke boundary"
    )
    return {
        "index": i,
        "minimum_barycentric_coordinate": smallest,
        "max_decimal_width": decimals(point),
        "children": quality(tets[i], point[None, :], children),
        "positive_exact_partition": True,
    }


def samples(a, name, xyz, faces, step):
    origin = np.rint((xyz.min(0) + xyz.max(0)) * 8) / 16
    local = xyz - origin
    half = int(np.ceil(abs(local).max() / step)) + 4
    src = a.out / (name + ".json")
    out = a.out / name
    with src.open("x") as stream:
        json.dump(
            dict(
                vertices=local.tolist(), triangles=faces.tolist(), half=half, step=step
            ),
            stream,
        )
    subprocess.run([a.dotnet, a.probe, src, out], check=True)
    meta = json.loads((out / "native.json").read_text())
    grid = np.fromfile(out / "inside.bin", dtype=np.uint8).reshape((2 * half + 1,) * 3)
    require(
        grid.max() == 1
        and grid.sum() == meta["occupied"]
        and not any(grid.take([0, -1], axis=i).any() for i in range(3)),
        "Invalid occupancy or insufficient exterior margin",
    )
    dist = distance_transform_edt(grid)
    idx = np.unravel_index(dist.argmax(), grid.shape)
    point = origin + (np.array(idx) - half) * step
    raw = np.fromfile(out / "surface.bin", dtype="<f4").reshape(-1, 3, 3).astype(float)
    require(
        len(raw) == meta["extracted_faces"] > 0
        and meta["source_faces"] == len(faces)
        and np.isfinite(raw).all()
        and meta["native_volume_mm3"] > 0,
        "Incomplete native result",
    )

    # Compare all six possible orderings by sorting. No distance tolerance.
    def key(tri):
        return tuple(sorted(map(tuple, tri)))

    expected = {key(t) for t in xyz[faces]}
    found = len(expected.intersection(key(t) for t in raw + origin))
    require(len(expected) == len(faces), "Repeated input face")
    record = {
        **meta,
        "pitch_mm": step,
        "sample_mm": point.tolist(),
        "grid_distance_to_empty_mm": float(dist[idx]) * step,
        "exact_face_matches_ignoring_orientation": found,
        "exact_face_set_match": len(raw) == found == len(expected),
        "occupancy_sha256": sha(out / "inside.bin"),
        "extraction_sha256": sha(out / "surface.bin"),
    }
    return point, record


def audit(a, level, assembly_sha, groups, picks):
    geo = a.work / ("geo14" if level == "H14" else "geo1")
    patch = a.work / ("direct/final.npz" if level == "H14" else "direct/h11/final.npz")
    body = json.loads(checked(geo / "assembly.json", assembly_sha).read_text())
    mesh = body["contract"]
    require(
        body["status"] == "both_frames_and_complete_deck_verified", "Unverified source"
    )
    c = np.load(geo / "decoded/cells.npy", mmap_mode="r")
    v = np.load(geo / "decoded/vertices.npy", mmap_mode="r")
    require(
        c.shape == (mesh["element_count"], 4)
        and c.dtype == np.int64
        and v.shape == (mesh["vertex_count"], 3)
        and v.dtype == np.float64
        and hashlib.sha256(c).hexdigest() == mesh["connectivity_i8_bytes_sha256"]
        and hashlib.sha256(v).hexdigest() == mesh["serialized_vertex_bytes_sha256"],
        "Changed mesh",
    )
    with np.load(checked(patch, PATCHES[level])) as archive:
        data = dict(archive)
    centers = np.array([g["centers_zero_based"] for g in groups])
    mask = np.zeros(len(v), bool)
    mask[centers] = True
    active = np.flatnonzero(mask[c].any(1))
    require(
        np.array_equal(np.sort(data["old"]), active)
        and np.array_equal(data["ids"], centers.ravel()),
        "Wrong patch",
    )
    t = c[active]
    ids = np.unique(t)
    with np.load(
        checked(geo / "volume.npz", mesh["source_volume_sha256_provenance_only"])
    ) as archive:
        require(
            np.array_equal(archive["vertices"][ids], v[ids]),
            "Different patch coordinates between frames",
        )
    del c
    target = boundary(t.tolist())
    require(
        all(abs(sign) == 1 for sign in target.values())
        and set(centers.ravel()).isdisjoint({i for f in target for i in f})
        and target == boundary(data["cells"].tolist()),
        "Changed oriented boundary",
    )
    result = {
        "assembly_sha256": assembly_sha,
        "patch_sha256": sha(patch),
        "old_cells": len(t),
        "patched_cells": len(data["cells"]),
        "fixed_faces": len(target),
    }
    if level == "H14":
        result["groups"] = []
        for k, g in enumerate(groups):
            take = np.isin(t, centers[k]).any(1)
            tet = t[take]
            old = active[take]
            vid = np.unique(tet)
            b = boundary(tet.tolist())
            faces = np.searchsorted(
                vid, [f if s > 0 else f[::-1] for f, s in b.items()]
            )
            xyz = v[vid]
            require(
                len(tet) == g["old_cells"]
                and len(faces) == g["boundary_faces"]
                and len(vid) == g["vertices"],
                "Unexpected cavity",
            )
            area = xyz[faces]

            def normal(z):
                return np.cross(z[:, 1] - z[:, 0], z[:, 2] - z[:, 0])

            mid = np.rint((xyz.min(0) + xyz.max(0)) * 8) / 16
            rounded = (area - mid).astype(np.float32).astype(float) + mid
            require(
                ((normal(area) * normal(rounded)).sum(1) > 0).all(),
                "Float conversion folded a face",
            )
            vol = np.linalg.det(v[tet][:, 1:] - v[tet][:, :1]) / 6
            require(vol.min() > 0, "Bad cavity volume")
            bounds = {}
            for key in g["without_individual_cell"]:
                i = np.searchsorted(old, int(key))
                require(old[i] == int(key), "Missing target cell")
                bounds[key] = allocation(v[tet[i]])
            trials = []
            for d in (64, 128):
                pick, trial = samples(a, f"zone{k + 1}-{d}", xyz, faces, 1 / d)
                event = split(v[tet], pick)
                trial["original_parent"] = int(old[event.pop("index")])
                trial["original_split"] = event
                trial["volume_difference_percent"] = 100 * (
                    trial["native_volume_mm3"] / vol.sum() - 1
                )
                trials.append(trial)
                if d == 128:
                    picks.append(pick)
            result["groups"].append(
                {
                    "source_tetrahedra": len(tet),
                    "volume_mm3": vol.sum(),
                    "max_float_coordinate_change_mm": float(abs(rounded - area).max()),
                    "direct_four_way_condition_guard": 1000010,
                    "direct_bounds": bounds,
                    "native": trials,
                }
            )
    points = np.vstack([v, data["points"]])
    points[data["ids"]] = data["xyz"]
    result["splits"] = [split(points[data["cells"]], q) for q in picks]
    require(len(set(row["index"] for row in result["splits"])) == 2, "Repeated target")
    return result


def run(a):
    a.out.mkdir(mode=0o700)
    cavities = json.loads(checked(a.cavities, CAVITIES).read_text())
    picks = []
    first = audit(
        a, "H14", cavities["source_assembly_sha256"], cavities["groups"], picks
    )
    second = audit(a, "H11", H11, cavities["groups"], picks)
    np.save(a.out / "points.npy", np.array(picks))
    info = {
        "scope": "Native PicoGK interior samples on the H14 cavity surfaces. Local checks on both patch proposals. No voxel-derived triangles enter the finite element study. No mechanical claim.",
        "cavities_sha256": CAVITIES,
        "points_mm": np.array(picks).tolist(),
        "points_sha256": sha(a.out / "points.npy"),
        "runtime": {
            "dotnet_sdk": subprocess.check_output(
                [a.dotnet, "--version"], text=True
            ).strip(),
            "picogk_nuget": "2.3.0",
            "native_abi": "26.2",
            "managed_sha256": sha(a.probe.with_name("PicoGK.dll")),
            "native_sha256": sha(
                a.probe.parent / "runtimes/osx-arm64/native/picogk.26.2.dylib"
            ),
        },
        "sources": {
            p.name: sha(p)
            for p in [
                HERE / "Program.cs",
                HERE / "Probe.csproj",
                Path(__file__),
                *[
                    HERE.parent / f
                    for f in (
                        "cavity_boundary.py",
                        "lattice_bound.py",
                        "condition_bound.py",
                        "verify_plan.py",
                    )
                ],
            ]
        },
        "H14": first,
        "H11": second,
    }
    with (a.out / "result.json").open("x") as stream:
        json.dump(info, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(info["points_mm"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "cavities", "dotnet", "probe", "out"):
        p.add_argument(arg, type=Path)
    run(p.parse_args())
