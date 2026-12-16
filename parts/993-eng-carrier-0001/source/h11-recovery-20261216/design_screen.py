"""Two-load, fixed-geometry sensitivity diagnostic for the 993 Turbo carrier.

    python -B design_screen.py WORK NEW_DIR --level 12

WORK holds geo12, solve12, compare12 and the replay evidence. Later levels
use the same conventions and require an independent --comparison-sha256.
No fields are exported. Cell centroids assign volume to projected regions.
"""

import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import resource
import time

import energy_map as em
import full_compare as fc
import provenance
import numpy as np

RHO_KG_M3 = 4420
KG_MM3 = RHO_KG_M3 * 1e-9
RHS = {
    "gravity": "82dde29c03acfa1cf845ec37a0c9377b91278856d7018e5bd5c792f7448bb821",
    "combined": "43f67b644b843c2afa32570abfc5d7ae54dce35ab6d556e7a464acb394bf7a95",
}


def response(force, displacement, amplitude):
    """Single proportional loading path, including any moment at its fixed ratio."""
    em.check(force.shape == displacement.shape and amplitude > 0, "Work dimensions")
    # Exact products and reduction for the serialized load and displacement.
    work = sum(
        Fraction(float(f)) * Fraction(float(u))
        for f, u in zip(force.flat, displacement.flat, strict=True)
    )
    em.check(work > 0, "Nonpositive work")
    return dict(
        amplitude_N=amplitude,
        compliance_fTu_Nmm=float(work),
        generalized_displacement_mm=float(work / amplitude),
        generalized_compliance_mm_per_N=float(work / amplitude**2),
        generalized_stiffness_N_per_mm=float(amplitude**2 / work),
    )


def case_data(root, level, name, case, vol, nodes):
    geo = root / f"geo{level}"
    fine = case[f"H{level}"]
    rhs = np.loadtxt(em.checked(geo / f"{name}.rhs", RHS[name]))
    rows = rhs[:, 0].astype(np.int64)
    cols = rhs[:, 1].astype(np.int64)
    amplitude = 2000 if name == "gravity" else 4000
    em.check(
        rows.min() >= 0
        and rows.max() < nodes
        and len(np.unique(rows)) == fine["loaded_node_count"]
        and math.isclose(math.fsum(rhs[cols == 2, 2]), -amplitude, rel_tol=1e-13),
        "Load vector",
    )
    displacement, pin = fc.read_solver(root / f"solve{level}", name, nodes)
    em.check(pin == case[f"H{level}_u_sha256"], "Displacement changed")
    result = response(rhs[:, 2], displacement[rows, cols], amplitude)
    del displacement
    work = result["compliance_fTu_Nmm"]
    em.check(math.isclose(work, fine["external_work_Nmm"], rel_tol=1e-13), "External work")
    path = em.checked(root / f"compare{level}/stress-{name}.npy", fine["stress_npy_sha256"])
    stress = np.load(path, mmap_mode="r", allow_pickle=False)
    em.check(stress.shape == (len(vol), 6) and stress.dtype == np.float64, "Stress array")
    density = np.empty_like(vol)
    vm = np.empty_like(vol)
    for i in range(0, len(vol), em.CHUNK):
        sl = slice(i, i + em.CHUNK)
        density[sl] = em.energy_density(stress[sl], fc.E, fc.NU)
        vm[sl] = fc.vm(stress[sl])
    del stress
    p95 = fc.percentile(vm, vol)
    del vm
    total = float(np.sum(vol * density))
    em.check(
        np.isfinite(density).all()
        and density.min() >= 0
        and total > 0
        and math.isclose(total, fine["compliance_energy_Nmm"], rel_tol=1e-12)
        and math.isclose(2 * total, work, rel_tol=fc.PACKET_TOL)
        and p95 == fine["VM_volume_weighted_p95_MPa"]
        and math.isclose(float(vol.sum()), fine["integrated_volume_mm3"], rel_tol=1e-12),
        "Energy, volume or weighted p95 mismatch",
    )
    result.update(
        energy_Nmm=total,
        VM_volume_weighted_p95_MPa=p95,
        mean_energy_density_MPa=total / float(vol.sum()),
        relative_work_defect=abs(2 * total / work - 1),
        u_sha256=pin,
        rhs_sha256=RHS[name],
        stress_npy_sha256=fine["stress_npy_sha256"],
    )
    print(name, work, total, p95, flush=True)
    return result, density


def normalized_score(vol, density):
    em.check(np.isfinite(vol).all() and vol.min() > 0, "Invalid volumes")
    totals = {name: float(np.sum(vol * density[name])) for name in fc.CASES}
    score = np.zeros_like(vol, dtype=np.float64)
    for name, total in totals.items():
        em.check(total > 0 and np.isfinite(total) and density[name].min() >= 0, "Invalid density")
        np.maximum(score, density[name] * (float(vol.sum()) / total), out=score)
    return totals, score


def low_volume(vol, score, order, target):
    """Give all cells at a threshold the same fractional weight if necessary."""
    em.check(0 < target < 1, "Volume fraction")
    goal = float(vol.sum()) * target
    i = int(np.searchsorted(np.cumsum(vol[order]), goal))
    cap = float(score[order[i]])
    selected = np.where(score < cap, vol, 0.0)
    tied = score == cap
    weight = (goal - float(selected.sum())) / float(vol[tied].sum())
    selected[tied] = vol[tied] * np.clip(weight, 0, 1)
    em.check(math.isclose(float(selected.sum()), goal, rel_tol=1e-11), "Volume quantile mismatch")
    return selected, cap


def summary(selected, total_vol, densities, totals):
    size = float(selected.sum())
    return dict(
        volume_mm3=size,
        volume_share=size / total_vol,
        mass_kg=size * KG_MM3,
        energy_share={
            name: float(np.sum(selected * d)) / totals[name] for name, d in densities.items()
        },
    )


def project(codes, shape, extent, vol, low, densities, totals):
    """Integrate along the omitted axis. Regions group entire 2 mm bins."""

    def bins(values):
        return np.bincount(codes, weights=values, minlength=math.prod(shape)).reshape(shape)

    full, small = bins(vol), bins(low)
    energies = {k: bins(vol * d) / totals[k] for k, d in densities.items()}
    em.check(
        math.isclose(float(small.sum()), float(low.sum()), rel_tol=1e-12)
        and math.isclose(float(full.sum()), float(vol.sum()), rel_tol=1e-12)
        and all(math.isclose(float(e.sum()), 1.0, rel_tol=1e-12) for e in energies.values()),
        "Projection partition",
    )
    regions = []
    for rows in np.array_split(np.arange(shape[0]), 3):
        for cols in np.array_split(np.arange(shape[1]), 6):
            if not len(rows) or not len(cols):
                continue
            sl = np.ix_(rows, cols)
            size = float(full[sl].sum())
            if not size:
                continue
            x = extent[0] + int(cols[0]) * em.STEP
            y = extent[2] + int(rows[0]) * em.STEP
            n = float(small[sl].sum())
            regions.append(
                dict(
                    bounds_mm=[x, x + len(cols) * em.STEP, y, y + len(rows) * em.STEP],
                    volume_mm3=size,
                    low_volume_mm3=n,
                    within_region_low_share=n / size,
                    low_mass_kg=n * KG_MM3,
                    energy_share={k: float(e[sl].sum()) for k, e in energies.items()},
                )
            )
    return regions, dict(volume_mm3=full.tolist(), low_volume_mm3=small.tolist())


def run(root, output, level, comparison_sha256):
    start = time.monotonic()
    key = f"H{level}"
    if level == 12:
        report, pin = provenance.h12(root)
    else:
        em.check(level > 12 and comparison_sha256, "Supply the verified level comparison digest")
        pin = comparison_sha256
        report = json.loads(em.checked(root / f"compare{level}/result.json", pin).read_text())
    source = report["source"]
    geometry = root / f"geo{level}"
    contract = source[key]
    assembly = json.loads(
        em.checked(geometry / "assembly.json", source["assembly_sha256"]).read_text()
    )
    em.check(
        assembly["contract"] == contract
        and assembly["status"] == "both_frames_and_complete_deck_verified"
        and source["protected_npy_sha256"] == em.PROTECTED
        and report["status"] == "complete_two_case_reconstruction_global_checks_passed"
        and report["E_MPa"] == fc.E
        and report["nu"] == fc.NU
        and report["stress_order"] == ["xx", "yy", "zz", "xy", "xz", "yz"]
        and report["stress_units"] == "MPa"
        and all(report["cases"][k]["packet_global_checks_passed"] for k in fc.CASES),
        "Incomplete geometry, load pair or stress convention",
    )
    output.mkdir(mode=0o700)
    v, c = [
        np.load(geometry / f"decoded/{name}.npy", mmap_mode="r", allow_pickle=False)
        for name in ("vertices", "cells")
    ]
    protected = np.load(em.checked(root / "protected.npy", em.PROTECTED), allow_pickle=False)
    em.check(
        hashlib.sha256(v).hexdigest() == contract["serialized_vertex_bytes_sha256"]
        and hashlib.sha256(c).hexdigest() == contract["connectivity_i8_bytes_sha256"]
        and v.shape == (contract["vertex_count"], 3)
        and c.shape == (contract["element_count"], 4)
        and c.dtype == np.int64
        and v.dtype == np.float64,
        "Changed serialized mesh",
    )
    nodes = len(v)
    vol, codes, sizes, extents, exact = em.grid(v, c, protected)
    del v, c
    total_vol = float(vol.sum())
    print("Integrated", len(vol), "cells", total_vol, flush=True)
    result = dict(
        level=key,
        status="fixed_geometry_two_load_diagnostic",
        scope="Sensitivity on the existing linear mesh. No prediction of removable mass, redesigned stiffness, strength or convergence.",
        response="W=f^T u accumulated exactly over binary64 inputs and rounded once. At fixed load ratios P=nominal downward force, q=W/P, C=q/P, K=1/C. Combined q includes moment work.",
        ranking="Ascending maximum of the two cell strain energy densities divided by their own volume means. Quantiles split tied volume uniformly for accounting only.",
        projection="2 mm centroid bins, X then vertical bounds in mm. 6 by 3 groups of whole bins. The two views integrate the same material. Low denotes the lowest 10% by volume.",
        material_density_kg_m3=RHO_KG_M3,
        volume_mm3=total_vol,
        mass_kg=total_vol * KG_MM3,
        cells=len(vol),
        exact_volumes=exact,
        protected_npy_sha256=em.PROTECTED,
        comparison_sha256=pin,
        assembly_sha256=source["assembly_sha256"],
        script_sha256=em.sha(Path(__file__)),
        cases={},
        low_volume={},
        projections={},
    )
    densities = {}
    for name in fc.CASES:
        result["cases"][name], densities[name] = case_data(
            root, level, name, report["cases"][name], vol, nodes
        )
    totals, score = normalized_score(vol, densities)
    order = np.argsort(score)
    for pct in (5, 10):
        low, cap = low_volume(vol, score, order, pct / 100)
        result["low_volume"][str(pct)] = dict(
            maximum_normalized_density=cap, **summary(low, total_vol, densities, totals)
        )
    del order, score
    for plane in em.PLANES:
        regions, grid = project(
            codes[plane], sizes[plane], extents[plane], vol, low, densities, totals
        )
        path = output / f"{plane.lower()}.json"
        em.save(path, grid, compact=True)
        result["projections"][plane] = dict(
            extent_mm=extents[plane],
            grid_shape=sizes[plane],
            step_mm=em.STEP,
            grid_file=path.name,
            grid_sha256=em.sha(path),
            regions=regions,
        )
    result.update(
        seconds=time.monotonic() - start,
        macOS_peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    em.save(output / "result.json", result)
    print(result["mass_kg"], result["low_volume"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--level", type=int, default=12)
    cli.add_argument("--comparison-sha256")
    run(**vars(cli.parse_args()))
