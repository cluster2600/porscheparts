"""Free-warping P1 torsion of ideal C2 cross-sections, in mm and MPa."""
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
INPUT = HERE/"inputs.json"


def solve(w, h, t, case, pitch):
    """Rectangular outer extents, with optional lid strips or twin side cells."""
    if case not in ("closed", "strips", "bare", "cells", "lower_box", "solid"):
        raise ValueError("Unknown section")
    if pitch not in (0.25,0.5) or not (0 < 2*t < min(w,h) and all((d/pitch).is_integer() for d in (w,h,t,26,32))):
        raise ValueError("Incompatible grid")
    if case != "solid" and (w,h,t) not in ((330,267,3),(330,249,3)):
        raise ValueError("Non-F3 section")
    ny, nz, layers = (int(d / pitch) for d in (w, h, t))
    holes = []
    y, z = np.indices((ny, nz))
    side = np.minimum(y, ny-1-y)
    keep = (z < layers) | (side < layers)
    if case == "closed":
        keep |= z >= nz-layers
        holes.append((t,w-t,t,h-t))
    elif case == "strips":
        keep |= (z >= nz-layers) & (side < 32/pitch)
    elif case == "lower_box":
        keep |= (z >= (100-t)/pitch) & (z < 100/pitch)
        holes.append((t,w-t,t,100-t))
    elif case == "cells":
        keep |= (side >= (26-t)/pitch) & (side < 26/pitch)
        keep |= (z >= nz-layers) & (side < 26/pitch)
        holes.extend([(t,26-t,t,h-t),(w-26+t,w-t,t,h-t)])
    elif case == "solid":
        keep[:] = True
    base = (y[keep]*(nz+1) + z[keep]).ravel()
    triangles = base[:, None, None] + np.array([[0, nz+1, nz+2], [0, nz+2, 1]])
    nodes, idx = np.unique(triangles, return_inverse=True)
    tri = idx.reshape(-1, 3)
    grid = np.array(divmod(nodes, nz+1)).T
    # A boundary vertex touches fewer than four material squares.
    corners = triangles.reshape(-1,6)[:,[0,1,2,5]]
    boundary = np.bincount(corners.ravel())[nodes] < 4
    points = (grid * pitch - [w/2, h/2])[tri]
    area = pitch**2 / 2
    y, z = (grid * pitch).T
    labels = np.arange(len(nodes))
    labels[boundary] = -1
    hole_areas = []
    for j,(y1,y2,z1,z2) in enumerate(holes):
        ring = boundary & (y>=y1) & (y<=y2) & (z>=z1) & (z<=z2)
        if ring.sum() != 2*((y2-y1)+(z2-z1))/pitch:
            raise ValueError("Inner boundary topology")
        labels[ring] = len(nodes)+j
        hole_areas.append((y2-y1)*(z2-z1))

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
    # Subtract nodal values before summing to control cancellation in slender open walls.
    diff = np.einsum("tij,tj->ti", local, warp[tri] - warp[tri][:,:1])
    correction = f - np.bincount(tri.ravel(), weights=diff.ravel())
    warp[1:] += spsolve(K[1:, 1:], correction[1:])
    dw = np.einsum("ti,tij->tj", warp[tri], grad)
    # Three edge midpoints integrate quadratic energy and torque exactly.
    arms = (rotation + np.roll(rotation, 1, axis=1)) / 2
    shear = dw[:, None, :] + arms
    upper = area * np.sum(shear**2) / 3
    torque = area * np.sum(shear * arms) / 3

    # Stress potential fixed at zero outside. Each hole gets an independent constant.
    ids = np.unique(labels, return_inverse=True)[1].ravel()
    P = coo_matrix((np.ones(len(nodes)), (np.arange(len(nodes)), ids))).tocsr()[:, 1:]
    A = (P.T @ K @ P).tocsr()
    b = P.T @ (np.bincount(tri.ravel()) * (2 * area / 3))
    if holes:
        b[-len(holes):] += 2 * np.array(hole_areas)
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
        raise ValueError((case,residual,balance,work,identity))
    return {"pitch_mm": pitch, "holes_mm2": hole_areas, "nodes": len(nodes), "triangles": len(tri), "area_mm2": len(tri)*area,
            "lower_J_mm4": float(lower), "upper_J_mm4": float(upper),
            "relative_residual": float(residual), "normalised_net_shear": float(balance),
            "relative_work_error": float(work), "relative_gap_identity_error": float(identity)}


def report():
    raw = INPUT.read_bytes()
    ref = json.loads(raw)
    mesh = ref["mesh_extents_XYZ_mm"]
    w = mesh["C2/Cover"][1][1] - mesh["C2/Cover"][1][0]
    h = mesh["C2/Cover"][2][1] - mesh["C2/Side_L"][2][0]
    hu = mesh["C2/Side_L"][2][1] - mesh["C2/Side_L"][2][0]
    t, G = ref["thickness_mm"], ref["reference"]["G_MPa"]
    if (ref["lid_edges_at_x980_mm"] != [-165,-133,133,165] or ref["station_x_mm"] != 980
            or ref["lid_edges_at_y0_mm"] != [449,860,1100,1818]
            or (w,h,hu,t) != (330,267,249,3) or mesh["C2/Side_L"][1] != [139,165]
            or mesh["C2/Side_R"][1] != [-165,-139]):
        raise ValueError("Review geometry")
    cases = {}
    for name in ("closed", "strips", "same_height_U", "bare", "cells", "lower_box"):
        height = hu if name in ("bare","cells","lower_box") else h
        r = solve(w, height, t, "bare" if name=="same_height_U" else name, 0.5 if name in ("closed","cells","lower_box") else 0.25)
        r["height_mm"] = height
        r["GJ_N_m2"] = [r[k+"_J_mm4"]*G/1e6 for k in ("lower","upper")]
        closed = cases.get("closed",r)["GJ_N_m2"]
        if name != "closed":
            r["pct_of_closed"] = [100*r["GJ_N_m2"][i]/closed[1-i] for i in (0,1)]
        cases[name] = r
    for k, v in zip(("lower","upper"), cases["closed"]["GJ_N_m2"]):
        if abs(ref["reference"][k+"_GJ_N_m2"]/v-1) > 1e-8:
            raise ValueError("Closed section regression")
    # Bounding boxes expanded outwards to whole mm avoid relying on faceting of cylinders.
    margins = {key:139-math.ceil(max(map(abs,mesh[key][1]))) for key in
               ("Gearshift/Tower","Gearshift/Rod","Transmission/Guide","Transmission/Tube","Tooling/Mandrel")}
    if min(margins.values()) <= 0:
        raise ValueError("Side web reservation changed")
    plate_z = [mesh["C2/Side_L"][2][0] + 100 - t, mesh["C2/Side_L"][2][0] + 100]
    vertical = {k:mesh[k][2][0] - plate_z[1] for k in ("Gearshift/Rod","Gearshift/Tower")}
    clashes = [key for key in ("Tooling/Mandrel", "Transmission/Tube")
               if mesh[key][2][0] < plate_z[0] and plate_z[1] < mesh[key][2][1]
               and mesh[key][0][0] < ref["station_x_mm"] < mesh[key][0][1]
               and mesh[key][1][0] < 0 < mesh[key][1][1]]
    if (plate_z != [294,297] or vertical != {"Gearshift/Rod":17,"Gearshift/Tower":43}
            or len(clashes) != 2):
        raise ValueError("Review partition position")
    control = solve(36,3,1,"solid",.25)
    series = sum(math.tanh(n*math.pi*36/6)/n**5 for n in range(1,2000,2))
    exact = 36*3**3*(1/3 - 64*3*series/(36*math.pi**5))
    if not (control["lower_J_mm4"] < exact < control["upper_J_mm4"]):
        raise ValueError("Open strip control failed")
    return {
        "scope": "Prismatic free-warping idealisations. The closed reference obstructs the C2 tower at this station.",
        "inputs_sha256": sha256(raw).hexdigest(), "script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
        "G_MPa": G, "station_x_mm": 980, "nominal_thickness_mm": t,
        "side_cells_transverse_gaps_to_mesh_boxes_mm": margins,
        "lower_box_C2_only": {"partition_z_mm":plate_z, "vertical_gaps_mm":vertical,
                              "intersects_centred_envelopes":clashes, "tooling_resolved":False},
        "strip_36x3_control": control, "strip_series_J_mm4": exact,
        "cases": cases, "vehicle_stiffness": None, "manufacture_or_fit_verified": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
