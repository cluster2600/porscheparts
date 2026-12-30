"""Collect the small results from the named run folders. Keep geometry private."""

import argparse
import hashlib
import json
from pathlib import Path

from study import inputs


def load(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())


def collect(path):
    nominal, corners = inputs()
    out = {}
    for folder in (
        "coarse",
        "fine",
        "extreme",
        "reverse",
        "mesh",
        "refit",
        "smooth",
        "local",
    ):
        root = path / folder

        def get(name):
            return load(root, name)

        with (root / "retained.stl").open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        check = get("reread")
        if not check["input_surface_pass"] or check["genus"] != 0:
            raise ValueError("Retained stock is not a single audited genus-zero shell")
        data = dict(retained_stl_sha256=digest, reread=check)
        if folder in ("mesh", "refit", "smooth", "local"):
            data.update(remesh=get("remesh"), comparison=get("comparison"))
            comp = data["comparison"]
            parent = out["coarse" if folder == "mesh" else "fine"][
                "retained_stl_sha256"
            ]
            if (
                digest != comp["remeshed"]["stl_sha256"]
                or parent != comp["retained"]["stl_sha256"]
            ):
                raise ValueError("Comparison input mismatch")
        else:
            data.update(build=get("build"), surface=get("surface"))
            case = data["build"]["corner"]
            if case != {"extreme": "255", "reverse": "62"}.get(
                folder, "nominal"
            ) or data["build"]["pitch_mm"] != (0.25 if folder == "fine" else 0.5):
                raise ValueError("Wrong study case or pitch")
            with (root / "raw.stl").open("rb") as raw:
                if (
                    hashlib.file_digest(raw, "sha256").hexdigest()
                    != data["build"]["stl_sha256"]
                    or data["build"]["triangles"] != data["surface"]["input_triangles"]
                    or data["surface"]["exact_signed_volume_mm3"]
                    != check["exact_signed_volume_mm3"]
                ):
                    raise ValueError("Source or retained volume mismatch")
            expected = nominal if case == "nominal" else corners[int(case)]
            if (
                data["build"]["inputs_mm"] != expected
                or data["surface"]["triangles"] != check["triangles"]
            ):
                raise ValueError("Mismatched parameter vector or cleaned STL")
        if folder == "local":
            data["patch"] = get("patch")
            if (
                data["patch"]["target_sha256"] != digest
                or data["patch"]["source_sha256"] != parent
            ):
                raise ValueError("Mismatched patch")
        names = {
            "coarse": "features layers-X layers-Y layers-Z rolled steep upright inverted",
            "fine": "features layers-X rolled steep upright inverted",
            "extreme": "features upright inverted",
            "reverse": "features upright inverted",
            "smooth": "features inverted",
            "local": "features inverted",
            "mesh": "layers-X",
            "refit": "",
        }[folder].split()
        if "inverted" in names:
            screen = get("orientation")
            if screen["stl_sha256"] != digest:
                raise ValueError("Wrong orientation source")
            screen["tested_frames"] = len(screen["rows"])
            labels = {
                "+X",
                "+Z_yaw+45",
                "roll+180_tilt+75",
                "roll+0_tilt+75",
                "roll-135_tilt+0_yaw+45",
                "roll-45_tilt-60_yaw+45",
            }
            labels.update(v["best_fit"] for v in screen["machines"].values())
            screen["rows"] = [r for r in screen["rows"] if r["label"] in labels]
            data["orientation"] = screen
        for key in names:
            row = get(key)
            if row["stl_sha256"] != digest:
                raise ValueError("Different surface in " + key)
            angles = {
                "inverted": "roll+180_tilt+75",
                "upright": "roll+0_tilt+75",
                "steep": "roll-45_tilt-60_yaw+45",
                "rolled": "roll-135_tilt+0_yaw+45",
            }
            if key in angles:
                (expected_row,) = [
                    item for item in screen["rows"] if item["label"] == angles[key]
                ]
                if (
                    row["label"] != angles[key]
                    or row["part_to_build"] != expected_row["part_to_build"]
                ):
                    raise ValueError("Wrong slicing orientation")
            if key.startswith("layers-") and row["axis"] != key[-1]:
                raise ValueError("Wrong slicing axis")
            data[key] = row
        out[folder] = data
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("workspace", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    data = collect(args.workspace)
    with args.output.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
