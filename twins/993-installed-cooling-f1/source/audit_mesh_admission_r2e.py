#!/usr/bin/env python3
"""Audit the two local R2e corner blends with the original #452 surface rule."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
STUDY = Path(__file__).resolve().parents[1]
R2D_AUDITOR = STUDY / "source/audit_mesh_admission_r2d.py"
R2D_SHA256 = "8dad0a7247e2b79595daef70daa2c95e2a4e4d7a002aeb751758ea72f61d0330"
PREPARER_SHA256 = "da6fc366c28be1958f0179aa3c0425cd106a9b48d2a490e4a9d3dc78b52273b9"
GENERATOR = STUDY / "source-r2e/generate.py"
PROGRAM_SHA256 = "7ee42519ddc576e2d6f3209ef8ece2ce3104fc64f72d456ad80b8fc5b608f5d8"
CARD_SHA256 = "b94ed9e63a2a986c34a1acded64fc514b219f76950bd1bc8883f3bcc24e37523"
CORNER_X = np.sqrt(70**2 - 45**2)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def load_r2d():
    if sha256(R2D_AUDITOR.read_bytes()) != R2D_SHA256:
        raise ValueError("The pinned R2d auditor changed")
    spec = importlib.util.spec_from_file_location("audit_mesh_admission_r2d_pinned", R2D_AUDITOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


R2D = load_r2d()
R2C = R2D.load_r2c()
R2 = R2C.load_r2()


def local_mean(u, box, side, distance):
    """Blend the two separate 24-point means, never their radii."""
    low = R2D.side_mean(R2C, u, box, side, 12, 12)
    near = distance < 36
    if near.any():
        high = R2D.side_mean(R2C, u[near], box[near], side[near], 18, 18)
        t = (36 - distance[near]) / 24
        mixed = low[near] + (high - low[near]) * (t * t * (3 - 2 * t))
        low[near] = np.where(distance[near] <= 12, high, mixed)
    return low


def bind_r2e_model(g):
    """Retain the pinned faces and junctions. Only the corner term changes."""
    base = R2C.bind_r2c_model(R2, R2.load_base(), g)
    constituents_r2c = base.constituents

    def constituents(p, geometry):
        values, parts = constituents_r2c(p, geometry)
        values["corner_distance"] = np.sqrt((np.abs(p[:, 0]) - CORNER_X)**2
                                            + (p[:, 1] + 5)**2 + (p[:, 2] - 225)**2)
        return values, parts

    def wall_sdf(values):
        box = values["plenum_box"]
        mean = local_mean(values["r2c_shared_plane"], box, values["r2c_alternator_side"],
                          values["corner_distance"])
        union = np.maximum(R2.smin(values["r2_fan_cylinder"], box, g["reentrant_blend_mm"]), mean)
        for name in sorted(values):
            if name.startswith("branch_cone_"):
                union = R2.smin(union, values[name], base.CONE_BLEND_K)
        return union

    def fluid_sdf(values):
        return np.maximum(wall_sdf(values), np.maximum(values["inlet_plane"], values["outlet_plane"]))

    base.constituents = constituents
    base.wall_sdf = wall_sdf
    base.fluid_sdf = fluid_sdf
    return base


def check_rims(base, g):
    """Compare with the R2 preparer's constructive rims at the unchanged pitch."""
    old = R2.bind_r2_model(R2.load_base(), g)
    rims = R2.constructive_rims(old, g, g["voxel_mm"])
    p = np.vstack(list(rims.values()))
    change = np.abs(base.wall_sdf(base.constituents(p, g)[0]) - old.wall_sdf(old.constituents(p, g)[0]))
    if not np.all(change <= 1e-6):
        raise ValueError("The R2e model moves a port rim")
    return {"max_mm": float(change.max()), "points": len(p)}


def run(case, native, study, output):
    if output.exists():
        raise FileExistsError(output)
    raw_card = study.read_bytes()
    if sha256(raw_card) != CARD_SHA256:
        raise ValueError("Expected the fixed R2e study card")
    card = json.loads(raw_card)
    g = card["geometry"]
    generation = json.loads((native.parent / "runtime-receipt.json").read_text())
    prep = json.loads((case / "preparation.json").read_text())
    model = prep["explicit_feature_edges"]["constructive_model"]
    path = "constant/triSurface/duct.stl"
    raw = (case / path).read_bytes()
    if (generation["program_sha256"] != PROGRAM_SHA256
            or generation["source_hashes"][str(GENERATOR.relative_to(ROOT))] != sha256(GENERATOR.read_bytes())
            or generation["study"]["sha256"] != CARD_SHA256
            or generation["generation"]["geometry_revision"] != "R2e"
            or generation["generation"]["local_corner_blend_mm"] != g["local_corner_blend_mm"]
            or generation["outputs"]["delivery-fluid-domain.stl"] != sha256(native.read_bytes())):
        raise ValueError("Native receipt does not bind the R2e program, card and delivery surface")
    if (prep["study"]["sha256"] != CARD_SHA256 or prep["geometry_revision"] != card["revision"]
            or prep["native_surface_sha256"] != generation["outputs"]["delivery-fluid-domain.stl"]
            or prep["files"][path] != sha256(raw) or prep["decimation"] != "none"
            or prep["source_sha256"] != PREPARER_SHA256 or sha256(R2D.PREPARER.read_bytes()) != PREPARER_SHA256
            or model["auditor_sha256"] != R2C.R2_AUDITOR_SHA256 or model["generator_sha256"] != R2.R2_PROGRAM_SHA256):
        raise ValueError("R2 preparation receipt mismatch")
    base = bind_r2e_model(g)
    rims = check_rims(base, g)
    _, mesh, regions, labels = base.load_analysis_surface(R2._Gzipped(raw))
    surface = base.surface_audit(mesh, g, regions, labels)
    admissible, hard, creases = R2.admission(base, surface)
    report = {
        "issue": 452, "status": "r2e_surface_audit_admissible" if admissible else "r2e_surface_audit_not_admissible",
        "study": prep["study"], "auditor_sha256": sha256(Path(__file__).read_bytes()),
        "criteria": {"pinned_auditor": R2.BASE_SHA256, "pinned_r2_auditor": R2C.R2_AUDITOR_SHA256,
                     "pinned_r2c_auditor": R2D.R2C_AUDITOR_SHA256, "pinned_r2d_auditor": R2D_SHA256,
                     "sharp_deg": base.SHARP_DEG, "surface_tol_mm": base.SURFACE_TOL_MM,
                     "hard_re_entrant_kinds": list(base.HARD_RE_ENTRANT)},
        "generator": {"program_sha256": PROGRAM_SHA256, "local_corner_blend_mm": g["local_corner_blend_mm"],
                      "side_positions": R2D.SIDE_POSITIONS},
        "native_surface_sha256": prep["native_surface_sha256"],
        "preparation": {"preparer_sha256": PREPARER_SHA256, "rims_under_r2e_model": rims},
        "analysis_surface": {"sha256": sha256(raw), **surface},
        "counted_edges": R2.counted_edges(base, mesh, g),
        "verdict": {"input_admissible_for_settings_sweep": admissible, "mesh_admitted": False,
                    "flow_solver_started": False, "hard_re_entrant_length_mm": hard,
                    "creases_off_constructive_junctions": creases},
        "manufacturing_authorized": False, "physical_validation": False,
    }
    payload = json.dumps(report, indent=2, allow_nan=False)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        stream.write(payload + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("case", "native", "study", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    print(json.dumps(run(**vars(parser.parse_args()))["verdict"], indent=2))
