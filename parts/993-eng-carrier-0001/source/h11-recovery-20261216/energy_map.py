"""Localize the measured 993 carrier stress-difference energies.

Only binned projections, concentration statistics and input hashes are exported.
Every cell is assigned to the 2 mm square containing its serialized centroid.
The maps are fractions of each case's energy and share an identical color scale.
"""

import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import time

for key in (
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[key] = "1"
import numpy as np

SOURCE = "7d3dd6f418e96a8d5b3c2c78a4b1114da2aa3d014daf1de383a6903691ff07ef"
PROTECTED = "d3124abd523110e4f8246df47291a45d3be5e56ca9125dbd04536490f29b98c3"
CASES = ("gravity", "combined")
PLANES = ("XZ", "XY")
STEP = 2
CHUNK = 65536


def check(cond, message):
    if not cond:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def checked(path, pin):
    check(sha(path) == pin, f"Changed {path.name}")
    return path


def save(path, obj, compact=False):
    with path.open("x") as f:
        json.dump(
            obj,
            f,
            indent=None if compact else 2,
            allow_nan=False,
            separators=(",", ":") if compact else None,
        )
        f.write("\n")


def volume_exact(p):
    a, b, c = [
        [Fraction(float(x)) - Fraction(float(y)) for x, y in zip(row, p[0])]
        for row in p[1:]
    ]
    return float(
        (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            + a[1] * (b[2] * c[0] - b[0] * c[2])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
        / 6
    )


def grid(v, c, protected):
    lower = STEP * np.floor(v.min(axis=0) / STEP).astype(int)
    upper = STEP * np.ceil(v.max(axis=0) / STEP).astype(int)
    dims = (upper - lower) // STEP
    vol = np.empty(len(c))
    codes = {p: np.empty(len(c), np.int32) for p in PLANES}
    sizes = {p: (int(dims[d]), int(dims[0])) for p, d in zip(PLANES, (2, 1))}
    extent = {
        p: list(map(int, (lower[0], upper[0], lower[d], upper[d])))
        for p, d in zip(PLANES, (2, 1))
    }
    exact = 0
    for i in range(0, len(c), CHUNK):
        j = min(i + CHUNK, len(c))
        x = v[c[i:j]]
        block = vol[i:j]
        block[:] = np.linalg.det(x[:, 1:] - x[:, :1]) / 6
        special = np.union1d(
            protected[(protected >= i) & (protected < j)] - i,
            np.flatnonzero((block <= 0) | ~np.isfinite(block)),
        )
        for idx in special:
            block[idx] = volume_exact(x[idx])
        exact += len(special)
        check((block > 0).all() and np.isfinite(block).all(), "Cell determinant")
        b = np.floor((x.mean(axis=1) - lower) / STEP).astype(int)
        check(((b >= 0) & (b < dims)).all(), "Centroid outside projection")
        for p, d in zip(PLANES, (2, 1)):
            codes[p][i:j] = b[:, 0] + b[:, d] * dims[0]
    return vol, codes, sizes, extent, exact


def energy_density(s, young, nu):
    # Orthogonal decomposition into deviatoric and hydrostatic contributions.
    mean = s[:, :3].mean(1)
    dev2 = ((s[:, :3] - mean[:, None]) ** 2).sum(1) + 2 * (s[:, 3:] ** 2).sum(1)
    return ((1 + nu) * dev2 + 3 * (1 - 2 * nu) * mean**2) / (2 * young)


def localize(folder, case, report, vol, parents, n0, base, fine):
    case_data = report["cases"][case]

    def stress(level, name, count):
        pin = case_data[level]["stress_npy_sha256"]
        field = np.load(checked(folder / name, pin), mmap_mode="r")
        check(
            field.shape == (count, 6) and field.dtype == np.dtype("<f8"), "Stress shape"
        )
        return field

    old = stress(
        base,
        f"stress-h10-{case}.npy"
        if fine == "H11"
        else f"../compare{1 if base == 'H11' else base[1:]}/stress-{case}.npy",
        n0,
    )
    new = stress(fine, f"stress-{case}.npy", len(vol))
    energy = np.empty(len(vol))
    for lo, hi in ((0, n0), (n0, len(vol))):
        for i in range(lo, hi, CHUNK):
            j = min(i + CHUNK, hi)
            ref = old[i:j] if lo == 0 else old[parents[i - n0 : j - n0]]
            energy[i:j] = vol[i:j] * energy_density(
                new[i:j] - ref, report["E_MPa"], report["nu"]
            )
    check(
        np.isfinite(energy).all() and (energy >= 0).all(), "Invalid correction energy"
    )
    return energy


def describe(
    e, report, case, v, c, n0, parents, protected, codes, sizes, out, increment
):
    total = math.fsum(float(e[i : i + CHUNK].sum()) for i in range(0, len(e), CHUNK))
    expected = report["cases"][case][increment][
        "stress_difference_compliance_energy_Nmm"
    ]
    check(
        expected > 0 and math.isclose(total, expected, rel_tol=1e-12),
        "Complete energy mismatch",
    )

    def share(n, energy):
        return dict(cells=int(n), energy_Nmm=float(energy), share=float(energy / total))

    split = np.ones(len(e), bool)
    split[:n0] = False
    split[parents] = True
    children = share(split.sum(), e[split].sum())
    unchanged = share((~split).sum(), e[~split].sum())
    extreme = share(len(protected), e[protected].sum())
    check(
        math.isclose(
            children["energy_Nmm"] + unchanged["energy_Nmm"], total, rel_tol=1e-12
        ),
        "Partition",
    )
    peak = int(e.argmax())
    centroid = v[c[peak]].mean(0)
    order = np.sort(e)[::-1]
    top = {str(k): share(k, order[:k].sum()) for k in [1, 10, 100, 1000]}
    np.cumsum(order, out=order)
    count = {str(i): int(np.searchsorted(order, total * i / 100)) + 1 for i in (50, 90)}
    maps = {}
    for plane in PLANES:
        binned = np.bincount(
            codes[plane], weights=e, minlength=math.prod(sizes[plane])
        ).reshape(sizes[plane])
        check(
            math.isclose(float(binned.sum()), total, rel_tol=1e-12),
            "Projection energy mismatch",
        )
        grid_file = out / f"{case}-{plane.lower()}.json"
        save(grid_file, (binned / total).tolist(), compact=True)
        maps[plane] = dict(
            filename=grid_file.name,
            sha256=sha(grid_file),
            total_Nmm=float(binned.sum()),
            largest_bin_share=float(binned.max() / total),
            occupied_bins=int(np.unique(codes[plane]).size),
        )
    return dict(
        energy_Nmm=total,
        comparison_energy_Nmm=expected,
        relative_difference=(total - expected) / expected,
        children_of_split_parents=children,
        unchanged=unchanged,
        protected_subset_of_unchanged=extreme,
        highest_energy_cell=dict(
            element_one_based=peak + 1,
            parent_one_based=int(peak if peak < n0 else parents[peak - n0]) + 1,
            centroid_mm=centroid.tolist(),
            split=bool(split[peak]),
            protected=bool(peak in protected),
        ),
        highest_energy_cells=top,
        minimum_cells_for_percent=count,
        projections=maps,
    )


def run(root, out, level, plan_path, reference_pin):
    start = time.monotonic()
    out.mkdir(mode=0o700)
    base, fine = f"H{level - 1}", f"H{level}"
    suffix = 1 if level == 11 else level
    mixed = level >= 13
    folder = root / f"compare{suffix}"
    receipt = folder / "result.json"
    record = json.loads(receipt.read_text())
    published = (
        Path(__file__).resolve().parents[4]
        / "docs/reports/carrier-h11-recovery-20261216/results.json"
    )
    if level >= 12:
        published = published.with_name(f"h{level}-results.json")
    pin = (
        "0ec19ed24adf8f9ea34bff2edbbf0553dd16be1f744f07cc0947fd3fa5df05dc"
        if level == 12
        else SOURCE
        if level == 11
        else reference_pin
    )
    reference = json.loads(checked(published, pin).read_text())
    for key in ("E_MPa", "nu", "stress_order", "stress_units"):
        check(record[key] == reference[key], "Material or convention changed")
    for key in ("plan_sha256", fine, "protected_sha256"):
        check(
            record["source"][key] == reference["source"][key],
            "Changed plan or geometry",
        )
    for name in CASES:
        for key in (base, fine):
            check(
                record["cases"][name][key]["stress_npy_sha256"]
                == reference["cases"][name][key]["stress_npy_sha256"],
                "Different stress field",
            )
    check(
        record["status"] == "complete_two_case_reconstruction_global_checks_passed"
        and record["stress_order"] == ["xx", "yy", "zz", "xy", "xz", "yz"]
        and record["stress_units"] == "MPa",
        "Field contract",
    )
    src = record["source"]
    g = root / f"geo{suffix}/decoded"
    v, c = [np.load(g / name, mmap_mode="r") for name in ("vertices.npy", "cells.npy")]
    check(
        hashlib.sha256(v).hexdigest() == src[fine]["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c).hexdigest() == src[fine]["connectivity_i8_bytes_sha256"],
        "Fine geometry",
    )
    if not mixed:
        plan_path = root / ("select2/plan.npz" if level == 12 else "plan.npz")
    with np.load(checked(plan_path, src["plan_sha256"])) as plan:
        split_ids = plan["parents"]
        if mixed:
            from mixed import check_map

            coarse = root / f"geo{level - 1}/decoded"
            old = np.load(coarse / "cells.npy", mmap_mode="r")
            check(
                hashlib.sha256(old).hexdigest()
                == src[base]["connectivity_i8_bytes_sha256"],
                "Coarse mesh",
            )
            data = dict(plan)
            check(
                check_map(old, c, data, src[base]["vertex_count"])
                == src["nested_connectivity"],
                "Mixed map",
            )
            parents = data["appended_parents"]
            del data, old
        else:
            parents = split_ids
            children = plan["children"]
            check(
                np.array_equal(c[parents], children[::2])
                and np.array_equal(c[len(c) - len(parents) :], children[1::2]),
                "Parent map",
            )
            del children
    n0 = len(c) - len(parents)
    protected = np.load(checked(root / "protected.npy", PROTECTED))
    check(
        len(protected) == len(np.unique(protected)) == 135
        and protected.min() >= 0
        and protected.max() < n0
        and not np.isin(protected, parents).any(),
        "Protected-cell roster",
    )
    check(
        len(np.unique(split_ids)) == len(split_ids)
        and split_ids.min() >= 0
        and split_ids.max() < n0
        and n0 == src[base]["element_count"],
        "Parent map dimensions",
    )
    vol, codes, sizes, extent, exact = grid(v, c, protected)
    print("Mapped", len(c), "cells", exact, "exact volumes", flush=True)
    result = dict(
        coarse_level=base,
        fine_level=fine,
        status="two_complete_increments_localized",
        comparison_sha256=sha(receipt),
        input_hashes=dict(
            assembly=src["assembly_sha256"],
            plan=src["plan_sha256"],
            protected_npy=PROTECTED,
            stresses={
                name: {
                    level: record["cases"][name][level]["stress_npy_sha256"]
                    for level in (base, fine)
                }
                for name in CASES
            },
        ),
        source_sha256=sha(Path(__file__)),
        source_cells=n0,
        fine_cells=len(c),
        split_parents=len(split_ids),
        exact_volumes=exact,
        method="Positive complementary energy of the full stress difference in each serialized tetrahedron. Values in each projection are fractions of the total, assigned by centroid without clipping or smoothing.",
        scope=f"Localization of the {base} to {fine} change. No estimate of absolute error, stress convergence or strength.",
        grid_step_mm=STEP,
        extents_mm=extent,
        grid_shapes=sizes,
        grid_orientation="Rows ascend in the vertical axis. Columns ascend in X. Extents are left, right, bottom, top.",
        cases={},
    )
    for case in CASES:
        e = localize(folder, case, record, vol, parents, n0, base, fine)
        desc = describe(
            e,
            record,
            case,
            v,
            c,
            n0,
            parents,
            protected,
            codes,
            sizes,
            out,
            f"{base}_to_{fine}",
        )
        result["cases"][case] = desc
        print(
            case,
            desc["relative_difference"],
            desc["minimum_cells_for_percent"],
            flush=True,
        )
        del e
    result["seconds"] = time.monotonic() - start
    save(out / "energy-map.json", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--level", type=int, default=11)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--comparison-sha256")
    args = parser.parse_args()
    if args.level < 11 or (
        args.level >= 13 and (not args.plan or not args.comparison_sha256)
    ):
        parser.error(
            "Choose H11 or higher. Mixed levels require --plan and --comparison-sha256."
        )
    run(args.root, args.out, args.level, args.plan, args.comparison_sha256)
