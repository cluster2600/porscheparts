"""All-angle axial separation outside the co-rotating shaft core, nominal mm."""
import argparse
import json
from pathlib import Path

import numpy as np

from insertion import fc, load_case
from mount_screen import envelope


def bound(assembly, drive, names, step, lower):
    """Each occupied bin covers the full angular range, including all triangle edges."""
    start = int(np.ceil(lower/step-1e-8))
    gap = assembly[start:] - drive[start:]
    if not np.isfinite(gap).any():
        raise ValueError("no common radial bins")
    i = int(np.argmin(gap))+start
    return dict(from_radius_mm=start*step, to_radius_mm=140,
                lower_bound_mm=float(assembly[i]-drive[i]), limiting_part=names[i],
                limiting_cell_mm=[i*step, (i+1)*step], common_bins=int(np.isfinite(gap).sum()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs", "folder", "checks", "output"):
        cli.add_argument(key, type=Path)
    a = cli.parse_args()
    rows = []
    for step in (.25, .10, .05):
        low = np.full(round(140/step), np.inf)
        names = np.full(len(low), "", dtype="U16")
        for name, _, v, f in load_case(a.inputs, a.folder, a.checks):
            if name == "Drive":
                high = envelope(v, f, False, step)
                continue
            if np.max(np.hypot(*v[:, :2].T)) >= 140:
                raise ValueError("outside radial study")
            values = envelope(v, f, True, step)
            names[values < low] = name
            low = np.minimum(low, values)
            if name == "Wheel":
                wheel = values
        rows.append(dict(step_mm=step, assembly=bound(low, high, names, step, 13.1),
                         wheel=bound(wheel, high, ["Wheel"]*len(low), step, 0)))
    receipt = dict(source_sha256=fc.sha256(Path(__file__)), checks_sha256=fc.sha256(a.checks),
                   measured_surfaces_only=True, rows=rows, physical_fit=False,
                   manufacturing_authorized=False)
    with a.output.open("x") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
    print(rows)
    if min(rows[-1][key]["lower_bound_mm"] for key in ("wheel", "assembly")) <= 0:
        raise SystemExit("axial bound inconclusive")


if __name__ == "__main__":
    main()
