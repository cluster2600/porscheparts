"""Bind the 5 mm end blend, repaired surface and layer study to their source STLs."""

import argparse
import json
from pathlib import Path

from face_check import NEW_SHA
from h8 import sha, require
from study import inputs


def collect(folder):
    report = {"manufacturing_authorized": False}
    for name, pitch in [("coarse", 0.5), ("fine", 0.25), ("local", None)]:
        d = folder / name
        raw = json.loads((d / "reread.json").read_bytes())
        digest = sha(d / "retained.stl")
        require(
            raw["input_surface_pass"]
            and raw["genus"] == 0
            and raw["edge_connected_shells"] == 1
            and raw["self_intersection_pairs_capped_64"] == 0
            and raw["triangles"] * 50 + 84 == (d / "retained.stl").stat().st_size,
            "Check surface",
        )
        row = report[name] = dict(retained_stl_sha256=digest, reread=raw)
        if pitch:
            build = json.loads((d / "build.json").read_bytes())
            require(
                build["stl_sha256"] == digest
                and build["pitch_mm"] == pitch
                and build["end_blend_mm"] == 5
                and build["inputs_mm"] == inputs()[0]
                and build["corner"] == "nominal"
                and build["vdb_sha256"] == sha(d / "stock.vdb")
                and build["manufacturing_authorized"] is False,
                "Wrong build",
            )
            row["build"] = build
        else:
            for key in ("features", "patch", "remesh", "inverted"):
                row[key] = json.loads((d / (key + ".json")).read_bytes())
            p = row["patch"]
            layers = row["inverted"]
            require(
                digest
                == NEW_SHA
                == p["target_sha256"]
                == layers["stl_sha256"]
                == row["features"]["stl_sha256"]
                and p["source_sha256"] == report["fine"]["retained_stl_sha256"]
                and p["oriented_triangle_multiset_matches"]
                and p["collapsed_segments_on_surviving_edges"]
                and row["remesh"]["after"]["quality_below_0_1"] == 0,
                "Wrong repair",
            )
            orientation = json.loads((d / "orientation.json").read_bytes())
            require(
                orientation["stl_sha256"] == digest
                and len(orientation["rows"]) == 360
                and layers["all_layers_closed_unbranched_valid"]
                and layers["base_components"] == 1
                and not layers["new_island_count"]
                and not layers["unlinked_layer_ranges"],
                "Unexpected layer study",
            )
            row["orientation_trials"] = len(orientation["rows"])
            row["machines"] = orientation["machines"]
            (row["selected_projection"],) = [
                r for r in orientation["rows"] if r["label"] == layers["label"]
            ]
            require(
                row["selected_projection"]["part_to_build"] == layers["part_to_build"],
                "Wrong frame",
            )
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    record = collect(a.folder)
    with a.output.open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
