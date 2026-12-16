"""Static C2 wheel envelopes and assumed transmission translations in F3."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from check_step import EPS, VOLUME_EPS, cad, load, require, screen, volume_common
from interfaces import BASE, read

HERE = Path(__file__).resolve().parent
PROXY_SHA = "8da2540a3ee9099ab747dfe042ebb84c67bc994808f0bc0e35fb1a084af754d4"


def wheels(cell):
    source = read(BASE + "sculpted-cell-f2-20261106/parameters.json", PROXY_SHA)
    proxy = source["assembly_proxy_parameters"]
    limits = source["programme_envelope"]
    front, rear = proxy["axles"]
    require(rear["x_mm"] - front["x_mm"] == 2272, "Unexpected C2 axle separation")
    boxes = [s.bounding_box() for s in cell.values()]
    width = max(b.max.Y for b in boxes) - min(b.min.Y for b in boxes)
    top = max(b.max.Z for b in boxes)
    bottom = min(b.min.Z for b in boxes)
    margins = [limits["assumed_structural_width_limit_mm"] - width,
               limits["assumed_structural_frame_height_limit_mm"] - top,
               bottom - limits["assumed_static_ground_clearance_budget_mm"]]
    require(min(margins) >= 0, "C2 structural design budget exceeded")
    result = {"width_height_clearance_mm": [round(v, 6) for v in (width, top, bottom)],
              "budget_margins_mm": [round(v, 6) for v in margins],
              "proxy_translation_mm": [-front["x_mm"], 0, -proxy["ground_z_mm"]]}
    for axle in (front, rear):
        x = axle["x_mm"] - front["x_mm"]
        z = axle["centre_z_mm"] - proxy["ground_z_mm"]
        radius, w = axle["tyre_outer_radius_mm"], axle["tyre_width_mm"]
        require(abs(z - radius) < EPS, "Tyre off nominal ground")
        # Every cell solid lies inside its own box. The shortest distance from
        # the infinite axle to any of those XZ rectangles, less the radius,
        # bounds both finite cylinders from below, regardless of track width.
        lower = min(math.hypot(max(0, b.min.X - x, x - b.max.X),
                               max(0, b.min.Z - z, z - b.max.Z)) for b in boxes) - radius
        for sign, side in ((1, "L"), (-1, "R")):
            key = f'{axle["id"]}_{side}'
            y = sign * axle["half_track_mm"]
            wheel = cad.Solid.make_cylinder(radius, w, cad.Plane((x, y - w/2, z), z_dir=(0, 1, 0)))
            measured = screen({key: wheel}, cell, clearance=True)
            require(lower > 0 and abs(measured["minimum_mm"] - lower) <= EPS,
                    "Check wheel minimum independently against the box bound")
            result[key] = {"centre_mm": [x, y, z], "radius_mm": radius, "width_mm": w,
                           "box_lower_mm": round(lower, 6), **measured}
    return result


def motion(folder):
    receipt = (HERE / "clearance.json").read_bytes()
    hashes = json.loads(receipt)["sha256"]

    def reopen(name):
        path = folder / f"{name}.step"
        require(hashlib.sha256(path.read_bytes()).hexdigest() == hashes[path.name],
                f"{name} no longer matches the static screen")
        return load(path)

    ducts = reopen("services")
    c2 = reopen("cell")
    results = {"scope": "Design-space tests only. No wheel motion or physical linkage model.",
               "proxy_sha256": PROXY_SHA, "static_report_sha256": hashlib.sha256(receipt).hexdigest(),
               "C2_wheels": wheels(c2), "translation_norm_limit_mm": 5}
    for variant, cell, moving, fixed in (("c2", c2, "Tower", "Cover"),
                                        ("c4", reopen("c4"), "Guide", "Front")):
        drive = reopen("drive_" + variant)
        baseline = screen(drive, {**cell, **ducts}, clearance=True)
        # Independent witnesses for the closest gaps on this revision. C2
        # compares the tower corner with the round at the opening. C4 compares
        # the guide radius with the coaxial circular port in the rear wall.
        witness = 12 - math.hypot(110 - (120 - 12), 125 - (133 - 12)) if variant == "c2" else 24 - 16
        require(abs(baseline["minimum_mm"] - witness) <= EPS, "Unexpected static minimum")
        # By the reverse triangle inequality no relative translation of norm
        # at most r can consume more than r from any point-to-point distance.
        bound = baseline["minimum_mm"] - EPS - results["translation_norm_limit_mm"]
        require(bound > 0, f"{variant}: unproved translation allowance")
        hits = [volume_common(cad.Pos(0, dy, 0) * drive[moving], cell[fixed]) for dy in (-10, 10)]
        require(all(math.isfinite(v) and v > VOLUME_EPS for v in hits), "Missed intrusion control")
        results[variant] = {"static": baseline, "gap_witness_mm": round(witness, 6),
                            "translation_lower_mm": math.floor(1000 * bound) / 1000,
                            "negative_control": [moving, fixed], "offset_y_mm": [-10, 10],
                            "intersections_mm3": [round(v, 6) for v in hits]}
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", type=Path, required=True)
    print(json.dumps(motion(parser.parse_args().dir), allow_nan=False, indent=2))
