"""Bound Saint-Venant torsion of the ideal closed F3 tunnel by two P1 fields."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import numpy as np
import scipy
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

HERE = Path(__file__).resolve().parent
SCREEN = HERE.parent / "result.json"
MATERIAL = HERE.parents[2] / "material-reference-20261106/result.json"
PITCH = 0.5  # mm


def section(w, h, t):
    """Uniform triangles on a rectangular ring. Use t=0 for a solid control."""
    if not (min(w, h) >= 2*PITCH and 0 <= 2*t < min(w, h)
            and all((d / PITCH).is_integer() for d in (w, h, t))):
        raise ValueError("Expected a grid-aligned rectangle")
    ny, nz, layers = (int(d / PITCH) for d in (w, h, t))
    y, z = np.indices((ny, nz))
    if layers:
        keep = np.minimum.reduce([y, z, ny-1-y, nz-1-z]) < layers
        y, z = y[keep], z[keep]
    base = (y*(nz+1) + z).ravel()
    triangles = base[:, None, None] + np.array([[0, nz+1, nz+2], [0, nz+2, 1]])
    nodes, idx = np.unique(triangles, return_inverse=True)
    tri = idx.reshape(-1, 3)
    grid = np.array(divmod(nodes, nz+1)).T
    distance = np.minimum(grid, [ny, nz] - grid).min(axis=1)
    points = (grid * PITCH - [w/2, h/2])[tri]
    area = PITCH**2 / 2
    hole = (w-2*t)*(h-2*t) if layers else 0
    if area*len(tri) != w*h - hole:
        raise ValueError("Mesh area mismatch")

    # P1 basis gradients for counterclockwise triangles, in section coordinates Y,Z.
    opposite = np.roll(points, -1, axis=1) - np.roll(points, 1, axis=1)
    grad = opposite[:, :, ::-1] * [1, -1] / (2*area)
    local = area * (grad @ grad.transpose(0, 2, 1))
    rows = np.repeat(tri, 3, axis=1).ravel()
    cols = np.tile(tri, (1, 3)).ravel()
    K = coo_matrix((local.ravel(), (rows, cols))).tocsr()

    # Displacement formulation. Remove only the arbitrary constant of warping.
    rotation = points[:, :, ::-1] * [-1, 1]
    rhs = -area * np.einsum("tij,tj->ti", grad, rotation.mean(axis=1))
    f = np.bincount(tri.ravel(), weights=rhs.ravel())
    warp = np.r_[0., spsolve(K[1:, 1:], f[1:])]
    dw = np.einsum("ti,tij->tj", warp[tri], grad)
    # Three edge midpoints integrate quadratic energy and torque exactly.
    arms = (rotation + np.roll(rotation, 1, axis=1)) / 2
    shear = dw[:, None, :] + arms
    upper = area * np.sum(shear**2) / 3
    torque = area * np.sum(shear * arms) / 3

    # Stress formulation. Collapse the inner boundary to one unknown, with
    # 2 * hole area in its load. The outer boundary takes potential zero.
    labels = np.arange(len(nodes))
    if layers:
        labels[distance == layers] = len(nodes)
    labels[distance == 0] = -1
    ids = np.unique(labels, return_inverse=True)[1].ravel()
    P = coo_matrix((np.ones(len(nodes)), (np.arange(len(nodes)), ids))).tocsr()[:, 1:]
    A = (P.T @ K @ P).tocsr()
    b = P.T @ (np.bincount(tri.ravel()) * (2 * area / 3))
    b[-1] += 2 * hole
    u = spsolve(A, b)
    dp = np.einsum("ti,tij->tj", (P @ u)[tri], grad)
    stress = dp[:, ::-1] * [1, -1]
    stress_torque = area * np.sum(stress * arms.mean(axis=1))
    norm2 = area * np.sum(stress**2)
    lower = 2 * (b @ u) - norm2

    residual = max(np.linalg.norm(K @ warp - f)/np.linalg.norm(f),
                   np.linalg.norm(A @ u - b)/np.linalg.norm(b))
    balance = max(np.linalg.norm(shear.sum(axis=(0, 1)))/3,
                  np.linalg.norm(stress.sum(axis=0))) * area / math.sqrt(upper*area*len(tri))
    work = max(abs(torque/upper-1), abs(stress_torque/norm2-1), abs(stress_torque/(b@u)-1))
    gap = area * np.sum((shear - stress[:, None, :])**2) / 3
    identity = abs(upper - lower - gap) / upper
    if not (0 < lower <= upper and all(v < 1e-8 for v in (residual, balance, work, identity))):
        raise ValueError("Section equilibrium or variational check failed")
    return {"nodes": len(nodes), "triangles": len(tri), "area_mm2": len(tri)*area,
            "lower_J_mm4": float(lower), "upper_J_mm4": float(upper),
            "relative_residual": float(residual), "normalised_net_shear": float(balance),
            "relative_work_error": float(work), "relative_gap_identity_error": float(identity)}


def report():
    raw = SCREEN.read_bytes()
    reference = json.loads(raw)
    material = MATERIAL.read_bytes()
    w, h, _ = reference["outer_width_height_base_z_mm"]["tunnel"]
    t = reference["effective_wall_mm"]
    if ((w, h, t) != (330, 267, 3) or reference["station_x_mm"] != 1200
            or sha256(material).hexdigest() != reference["elastic_reference_sha256"]
            or sha256(SCREEN.with_name("screen.py").read_bytes()).hexdigest() != reference["screen_sha256"]
            or reference["manufacturing_authorised"] or reference["physical_laminate_or_process_selected"]):
        raise ValueError("Review changed F3 reference")
    G = json.loads(material)["effective_G_MPa"]
    square = section(24, 24, 0)
    series = sum(math.tanh(n*math.pi/2)/n**5 for n in range(1, 2000, 2))
    exact = 24**4 * (1/3 - 64 * series / math.pi**5)
    if not (square["lower_J_mm4"] <= exact <= square["upper_J_mm4"]
            and (square["upper_J_mm4"] - square["lower_J_mm4"]) / exact < 0.01):
        raise ValueError("Solid square failed")
    tunnel = section(w, h, t)
    bredt = (reference["structural_lid"]["closed_path_GJ_N_m2"]
             - reference["no_structural_lid"]["closed_path_GJ_N_m2"])
    return {
        "scope": "Free warping of one uniform closed section, static isotropic surrogate",
        "python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
        "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "screen_result_sha256": sha256(raw).hexdigest(),
        "pitch_mm": PITCH, "G_MPa": G,
        "solid_24_mm_square": square, "square_series_J_mm4": exact,
        "tunnel": tunnel, "bredt_GJ_N_m2": bredt,
        "lower_GJ_N_m2": G*tunnel["lower_J_mm4"]/1e6,
        "upper_GJ_N_m2": G*tunnel["upper_J_mm4"]/1e6,
        "vehicle_torsion_Nm_per_degree": None, "strength_evaluated": False,
        "manufacturing_authorised": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
