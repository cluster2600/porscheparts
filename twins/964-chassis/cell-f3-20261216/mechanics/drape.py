"""Pin-jointed woven net on the convex rear upper shoulder of the F3 left sill."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import build123d as cad
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
STEP = ROOT / "parts/964-central-cell-f3/derived/cell.step"
sys.path.insert(0, str(ROOT / "scripts"))
import kinematic_draping as kd


def patch():
    sill, = (part for part in cad.import_step(STEP).children if part.label == "Sill_L")
    face, = (f for f in sill.faces() if f.geom_type == cad.GeomType.CYLINDER
             and f.center().X > 1700 and f.center().Z > 725)
    r, axis = face.radius, face.axis_of_rotation
    if (r != 54 or abs(axis.direction.Y) < 1 - 1e-10 or len(face.edges()) != 4
            or abs(face.bounding_box().size.Y - 155) > 1e-5):
        raise ValueError("Reassess the F3 cylindrical patch")
    return face


def check(face, angle):
    r = face.radius
    start = np.array(tuple(face.center()))
    centre = np.array(tuple(face.axis_of_rotation.position))
    centre[1] = start[1]
    theta = math.atan2(start[0] - centre[0], start[2] - centre[2])
    normal = np.array([math.sin(theta), 0, math.cos(theta)])
    if np.dot(normal, tuple(face.normal_at())) < 1 - 1e-8:
        raise ValueError("Expected a convex fillet")

    # Construct on the analytic cylinder, then check each point on the trimmed STEP face.
    surface = kd.Surface(lambda p: math.hypot(p[0], p[2]) - r, "F3 Sill_L cylinder")
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    axial = np.array([0., 1., 0.])
    warp = c * axial + s * np.cross(normal, axial)
    net = kd.drape(surface, start - centre, warp, 3., 6, 6)
    if not np.isfinite(net).all():
        raise ValueError("Incomplete drape")
    gap = max(face.distance_to(tuple(p)) for p in (net + centre).reshape(-1, 3))
    result = kd.summary(surface, net, 3.)
    # Independent development of the cylinder to an axial/arc-length plane.
    i, j = np.mgrid[-6:7, -6:7]
    arc = r * (theta - np.arctan2(net[:, :, 0], net[:, :, 2]))
    error = np.hypot(net[:, :, 1] - 3 * (i*c-j*s), arc - 3 * (i*s+j*c)).max()
    shear = result["shear_deg"]["largest"]
    chord = result["largest_error_of_a_yarn_length"]
    if not (result["cells_placed"] == 144 and gap < 1e-6 and chord < 1e-8
            and error < 0.01 and shear < 0.05):
        raise ValueError(f"Failed cylinder check {gap=} {chord=} {error=} {shear=}")
    return {"warp_from_positive_y_deg": angle, "crossings": result["crossings_placed"],
            "cells": result["cells_placed"], "max_step_face_distance_mm": gap,
            "max_chord_error_mm": chord, "max_unrolled_error_mm": float(error),
            "max_absolute_shear_deg": shear}


def report():
    face = patch()
    witness = kd.witness()
    if not witness["passed"]:
        raise ValueError("Kinematic draping controls failed")
    return {
        "scope": "Provisional local woven-net check on a packaging surface",
        "step_sha256": sha256(STEP.read_bytes()).hexdigest(),
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "drape_tool_sha256": witness["script_sha256"],
        "numpy": np.__version__, "build123d": cad.__version__,
        "witness_checks_passed": len(witness["cases"]),
        "part": "Sill_L", "radius_mm": face.radius,
        "start_xyz_mm": list(face.center()), "chord_mm": 3.0,
        "cases": [check(face, angle) for angle in (0, 30)],
        "fabric_selected": False, "whole_mould_draped": False,
        "manufacturing_authorised": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
