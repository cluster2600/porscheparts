"""Full door-entry profile inserts for a provisional pre-roof C2 assembly."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import build123d as cad

HERE = Path(__file__).resolve().parent
CELL_STEP = HERE.parents[3] / "parts/964-central-cell-f3/derived/cell.step"
TOOLS_STEP = HERE.parent / "cad/tools.step"
sys.path.insert(0, str(HERE.parent))
from check_step import CELL, load, require, screen, volume_common

LENGTH, WIDTH, RISE, OUTWARD = 1560, 155, 40, 200


def profile(sill, tool):
    def faces(solid, sign):
        return sorted((f for f in solid.faces() if f.normal_at().Z * sign > 0.01),
                      key=lambda f: f.center().X)

    tops, cavities = faces(sill, 1), faces(tool, -1)
    require(len(tops) == len(cavities) == 9, "Incomplete door-entry profile")
    areas = []
    x = 350
    for index, (top, cavity) in enumerate(zip(tops, cavities)):
        kind = cad.GeomType.CYLINDER if index % 2 else cad.GeomType.PLANE
        require(top.geom_type == cavity.geom_type == kind, "Unexpected contact face")
        if index % 2:
            require(top.radius == cavity.radius == 54, "Reassess fillet radius")
        box = top.bounding_box()
        require(abs(box.min.X - x) < 1e-6 and abs(box.size.Y - WIDTH) < 1e-6
                and box.size.X > 0, "Discontinuous contact strips")
        x = box.max.X
        area = (top & cavity).area
        require(area > 0 and all(math.isclose(area, f.area, rel_tol=1e-8)
                                 for f in (top, cavity)), "Incomplete contact")
        areas.append(round(area, 6))
    require(abs(x - 1910) < 1e-6, "Incomplete sill length")
    return areas


def run(out):
    parts = load(CELL_STEP)
    require(parts.keys() == CELL and not out.exists(), "Check inputs and use a fresh output")
    fixed = {name: parts[name] for name in ("Floor", "Sill_L", "Sill_R")}
    fixed["Platen"] = load(TOOLS_STEP)["Platen"]
    inserts = []
    for side in ("L", "R"):
        sill = parts["Sill_" + side]
        tool = sill.translate((0, 0, RISE)).cut(sill)
        tool.label = "Insert_" + side
        inserts.append(tool)
    require(cad.export_step(cad.Compound(children=inserts, label="PreRoofSillPair"), out,
                            write_pcurves=False, timestamp="2026-12-16T00:00:00"), "Export failed")
    tools = load(out)
    require(tools.keys() == {"Insert_L", "Insert_R"}, "Reopen both inserts")
    sweeps, results = {}, {}
    for side, sign in (("L", 1), ("R", -1)):
        name = "Sill_" + side
        sill, tool = parts[name], tools["Insert_" + side]
        require(math.isclose(tool.volume, LENGTH * WIDTH * RISE, rel_tol=1e-8),
                "Insert volume changed")
        areas = profile(sill, tool)
        initial = screen({side: tool}, fixed)
        require(initial["touches"] == 1 and initial["closest"][1] == name, "Seating failed")
        overlap = volume_common(tool.translate((0, 0, -0.25)), sill)
        roof = volume_common(tool, parts["Roof_" + side])
        require(math.isclose(overlap, LENGTH * WIDTH * 0.25, rel_tol=1e-8)
                and roof > 0, "Expected reverse penetration and installed roof conflict")

        # At every X the insert occupies [Z(X), Z(X)+RISE]. Extend its inner
        # end outwards, then double the vertical band to enclose the diagonal pull.
        end, = (f for f in tool.faces() if f.normal_at().Y * sign < -0.999999)
        band = cad.Solid.extrude(end, (0, sign*(WIDTH+OUTWARD), 0))
        swept = band.fuse(band.translate((0, 0, RISE)))
        require(swept.is_valid and len(swept.solids()) == 1 and
                math.isclose(swept.volume, LENGTH * (WIDTH+OUTWARD) * 2*RISE, rel_tol=1e-8),
                "Incomplete path enclosure")
        sweep = screen({side: swept}, fixed)
        require(sweep["touches"] == 1 and sweep["closest"][1] == name, "Unexpected obstruction")
        sweeps[side] = swept
        pull = (0, sign*OUTWARD, RISE)
        results[side] = {
            "contact_areas_front_to_rear_mm2": areas, "total_mm2": round(sum(areas), 6),
            "common_volume_mm3": volume_common(tool, sill), "initial": initial,
            "reverse_0_25_mm_overlap_mm3": overlap, "installed_roof_overlap_mm3": roof,
            "pull_mm": pull, "envelope": sweep,
            "final": screen({side: tool.translate(pull)}, fixed, clearance=True),
        }
    return {
        "scope": "Upper sill envelopes only, before bulkheads and roof, rigid translation",
        "sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in
                   (CELL_STEP, TOOLS_STEP, Path(__file__), HERE.parent / "check_step.py", out)},
        "build123d": cad.__version__, "vertical_rise_mm": RISE, "fixed": list(fixed),
        "sides": results, "envelope_pair": screen(sweeps, clearance=True),
        "complete_mould": False, "manufacturing_authorised": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_step", type=Path)
    print(json.dumps(run(parser.parse_args().output_step), indent=2, allow_nan=False))
