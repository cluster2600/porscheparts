"""Check helical evidence and idealized space for retention on the 935 drive."""
import argparse
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from compare_joint import local_drive
from mount_screen import polar


def compare_tip(points, low, high):
    r, theta, z = polar(points)
    use = (r > 8) & (r < 13) & (z >= low) & (z < high)
    r, a, u = r[use], theta[use], z[use]-low
    base = [np.ones(len(u)), u, u*u]
    for k in range(1, 5):
        base.extend([np.cos(k*a), np.sin(k*a)])
    rows = []
    for parity in (0, 1):
        train = (np.floor(u) % 2 == parity)
        if min(train.sum(), (~train).sum()) < 30:
            raise ValueError("missing tip bands")
        for order in (1, -1, 0, 2, -2):
            best = None
            for j in range(50, 301):
                phase = 2*np.pi*u/(j/100)-order*a
                x = np.stack(base+[np.cos(phase), np.sin(phase)], axis=1)
                coef, _, rank, _ = np.linalg.lstsq(x[train], r[train], rcond=None)
                if rank != x.shape[1]:
                    raise ValueError("underdetermined tip")
                errors = (r-x@coef)**2
                score = float(np.sqrt(errors[train].mean()))
                if best is None or score < best["train_rms_mm"]:
                    best = dict(order=order, train_parity=parity, axial_period_mm=j/100,
                                train_rms_mm=score, test_rms_mm=float(np.sqrt(errors[~train].mean())))
            rows.append(best)
    return dict(z_mm=[low, high], vertices=len(u), fits=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("drive", "datum", "mount", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    m = json.loads(args.mount.read_text())
    if m["datum_sha256"] != fc.sha256(args.datum) or m["accepted_transform"] is not None:
        raise ValueError("unexpected seating study")
    d, _ = local_drive(args.drive, json.loads(args.datum.read_text()))
    windows = [(26, 35), (27, 34), (27, 35), (25, 35), (26, 34)]
    # Limit the envelope to the portion above Z=28. A smaller seat below is unresolved.
    window = min(m["upper_window_mm"]["28"])
    result = dict(status="conditional_only", drive_sha256=fc.DRIVE_SCAN_SHA256,
                  mount_sha256=fc.sha256(args.mount), code_sha256=fc.sha256(Path(__file__)),
                  helix=[compare_tip(d, *w) for w in windows], thread_specification=None,
                  z28_to_tip_mm=m["exposed_tip_mm"] + m["rotor_span_mm"] - 28,
                  envelope_radius_mm=window,
                  centred_hex_radial_reserve_mm={w: window-w/np.sqrt(3) for w in (27, 30, 32)},
                  hardware_verified=False, manufacturing_authorized=False)
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
