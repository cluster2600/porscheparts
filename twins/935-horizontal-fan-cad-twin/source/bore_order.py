"""Check whether shaft order 22 predicts the measured bore on other axial bands."""
import argparse
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from compare_joint import local_drive


def crosscheck(points, start, injection=0.):
    x, y, z = points.T
    band = np.floor((z - start) / 2).astype(int)
    theta = np.arctan2(y, x)
    r = np.hypot(x, y) + injection * np.cos(22*theta)
    # Floating centre and ellipticity terms absorb first- and second-order runout.
    terms = [np.ones(len(points)), (z - start)/18]
    for order in (1, 2, 22):
        terms.extend([np.cos(order*theta), np.sin(order*theta)])
    design = np.stack(terms, axis=1)
    counts = [int((band == b).sum()) for b in range(9)]
    if min(counts) < 30 or sum(counts) != len(r) or not np.isfinite(design).all():
        raise ValueError("missing or invalid axial coverage")
    results = []
    for parity in (0, 1):
        fit = band % 2 == parity
        errors = []
        for cols in (6, 8):
            a = design[:, :cols]
            coef, _, rank, _ = np.linalg.lstsq(a[fit], r[fit], rcond=None)
            if rank < cols:
                raise ValueError("insufficient angular coverage")
            errors.append(float(np.sqrt(np.mean((a[~fit] @ coef - r[~fit])**2))))
        results.append(dict(fit_band_parity=parity, test_n=int((~fit).sum()),
                            amplitude_mm=float(np.hypot(*coef[-2:])),
                            coefficient_phase_deg=float(np.degrees(np.arctan2(*coef[-2:][::-1]))),
                            baseline_rms_mm=errors[0], with_order_22_rms_mm=errors[1]))
    return dict(band_counts=counts, injected_amplitude_mm=injection, splits=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rotor_obj", "drive_obj", "datum", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    r = fc.to_fan(fc.load_obj(args.rotor_obj, fc.ROTOR_SCAN_SHA256)[0], fc.load_frame())
    d, _ = local_drive(args.drive_obj, json.loads(args.datum.read_text()))
    result = dict(program_sha256=fc.sha256(Path(__file__)), rotor_sha256=fc.ROTOR_SCAN_SHA256,
                  drive_sha256=fc.DRIVE_SCAN_SHA256, datum_sha256=fc.sha256(args.datum),
                  frame_sha256=fc.sha256(fc.PARAMS/"frame.json"), scale_verified=False,
                  status="signal_test_only", identified_spline=None)
    for name, v, start, lo, hi in (("drive", d, 1, 8, 15), ("bore", r, -21, 9, 13)):
        radius = np.hypot(*v[:, :2].T)
        pts = v[(radius > lo) & (radius < hi) & (v[:, 2] >= start) & (v[:, 2] < start+18)]
        result[name] = crosscheck(pts, start)
        if name == "bore":
            result["synthetic_positive_control"] = crosscheck(pts, start, .5)
    with args.out.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
