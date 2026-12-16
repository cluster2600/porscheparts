"""Compare two ideal section load paths and diffusion through two inert coupons."""
from hashlib import sha256
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[1] / "material-reference-20261106/result.json"
ELASTIC_SHA = "6998f4323ecc1d0710fad7fd032c3b8b3b24808effd34212201f83570e75a72f"
WALL = 3.0  # effective thickness for the ideal sections only, mm


def section(members, E, G):
    """Members use outer width, closed height, base Z (mm) and a lid flag."""
    strips = []
    j_closed = 0.0
    for w, h, z, lid in members:
        if not all(map(math.isfinite, (w, h, z))) or min(w, h) < 20 * WALL:
            raise ValueError("Review thin-wall idealisation")
        strips.append((w, WALL, z + WALL / 2))
        web = h - 2 * WALL  # both webs stay fixed when the lid is removed
        strips.append((2 * WALL, web, z + WALL + web / 2))
        if lid:
            strips.append((w, WALL, z + h - WALL / 2))
            # Bredt's single-cell formula on the wall midline.
            area = (w - WALL) * (h - WALL)
            perimeter = 2 * (w + h - 2 * WALL)
            j_closed += 4 * area**2 * WALL / perimeter
    neutral = sum(b * d * c for b, d, c in strips) / sum(b * d for b, d, _ in strips)
    iy = sum(b * d * (d**2 / 12 + (c - neutral)**2) for b, d, c in strips)
    return {"neutral_z_mm": round(neutral, 6),
            "axial_EIy_N_m2": round(E * iy / 1e6, 6),
            "closed_path_GJ_N_m2": round(G * j_closed / 1e6, 6)}


def diffusion(intervals):
    """Forward Euler at fixed spatial pitch. Both surfaces take a unit step."""
    pitch = WALL / 80
    u = [1.0] + [0.0] * (intervals - 1) + [1.0]
    rows = []
    for step in range(1, 3201):
        u = [1.0] + [0.4 * (a + c) + 0.2 * b for a, b, c in zip(u, u[1:], u[2:])] + [1.0]
        if step in (800, 1600, 3200):
            fo = 0.4 * step / intervals**2
            exact = 1 - 4 / math.pi * sum(
                (-1)**k * math.exp(-((2*k+1) * math.pi)**2 * fo) / (2*k+1)
                for k in range(16))
            centre = u[intervals // 2]
            if not 0 < centre < 1 or abs(centre - exact) > 0.0002:
                raise ValueError("Slab solution failed the series check")
            rows.append({"diffusivity_times_time_mm2": round(0.4 * step * pitch**2, 6),
                         "centre_fraction": round(centre, 8), "series_fraction": round(exact, 8)})
    return {"thickness_mm": intervals * pitch, "samples": rows}


def report():
    upstream = json.loads((HERE.parent / "interfaces.json").read_text())
    if upstream["functional_geometry_admitted"] or upstream["source_to_scan_transform"] is not None:
        raise ValueError("Review revised geometry before using the section assumptions")
    raw = REFERENCE.read_bytes()
    if sha256(raw).hexdigest() != ELASTIC_SHA:
        raise ValueError("Review changed elastic reference")
    ref = json.loads(raw)
    params = json.loads((HERE.parent / "parameters.json").read_text())
    if (params["units"] != "mm" or params["donor_registration"] is not None
            or params["manufacturing_release"] or not params["floor_start"] < 1200 < params["floor_end"]):
        raise ValueError("Expected a provisional F3 section in mm")
    base = params["floor_bottom"]
    sill = (params["sill_width"], params["sill_height"], base, True)
    tunnel = (params["tunnel_width"], params["tunnel_height"], base + params["floor_depth"])
    E, G = ref["effective_E_MPa"], ref["effective_G_MPa"]
    closed = section([sill, sill, (*tunnel, True)], E, G)
    channel = section([sill, sill, (*tunnel, False)], E, G)
    return {
        "scope": "Assumed rectangular members and inert coupons only",
        "upstream_registration": upstream["registration_status"],
        "screen_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "elastic_reference_sha256": ELASTIC_SHA,
        "station_x_mm": 1200,
        "effective_wall_mm": WALL,
        "outer_width_height_base_z_mm": {"sill": list(sill[:3]), "tunnel": list(tunnel)},
        "structural_lid": closed,
        "no_structural_lid": channel,
        "diffusion": [diffusion(80), diffusion(160)],
        "vehicle_torsion_Nm_per_degree": None,
        "physical_laminate_or_process_selected": False,
        "manufacturing_authorised": False,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
