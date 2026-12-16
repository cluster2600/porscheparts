"""Produce the private drive-frame inputs for the 935 PicoGK assembly study."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.signal import find_peaks
from shapely import Polygon, LineString

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import fan_common as fc
    from compare_joint import checked_rotor, local_drive
    from mount_screen import polar
finally:
    sys.path.pop(0)


def swept_profile(v, f, start=1., n=22*64):
    """Bound each angular cell of the projection of the clipped shaft triangles."""
    tri = v[f]
    tri = tri[tri[:, :, 2].max(axis=1) >= start]
    if not len(tri):
        raise ValueError("no shaft")
    # Project original edges above the clipping plane and the new cut edges.
    a, b = tri.reshape(-1, 3), np.roll(tri, -1, axis=1).reshape(-1, 3)
    keep = (a[:, 2] >= start) & (b[:, 2] >= start)
    cross = (a[:, 2] >= start) ^ (b[:, 2] >= start)
    cut = a[cross]+(b[cross]-a[cross])*((start-a[cross, 2])/(b[cross, 2]-a[cross, 2]))[:, None]
    above = np.where((a[cross, 2] >= start)[:, None], a[cross], b[cross])
    a = np.vstack((a[keep], above, cut[::2]))[:, :2]
    b = np.vstack((b[keep], cut, cut[1::2]))[:, :2]
    # A line segment reaches its maximum radius at one of its endpoints.
    # Split it where it crosses a bin boundary and include both incident bins.
    cell = np.zeros(n)
    for xy in (a, b):
        u = np.arctan2(xy[:, 1], xy[:, 0]) * n/(2*np.pi)
        np.maximum.at(cell, np.floor(u).astype(int) % n, np.linalg.norm(xy, axis=1))
    left = np.arctan2(a[:, 1], a[:, 0])
    right = left+(np.arctan2(b[:, 1], b[:, 0])-left+np.pi)%(2*np.pi)-np.pi
    i = np.ceil(np.minimum(left, right)*n/(2*np.pi)).astype(int)
    end = np.floor(np.maximum(left, right)*n/(2*np.pi)).astype(int)
    d = b-a
    active = np.flatnonzero(i <= end)
    while len(active):
        j = i[active]
        ang = j*(2*np.pi/n)
        x, y = np.cos(ang), np.sin(ang)
        dx, dy = d[active].T
        ax, ay = a[active].T
        den = x*dy-y*dx
        radius = np.divide(ax*dy-ay*dx, den, out=np.zeros(len(j)), where=abs(den)>1e-13)
        for k in (0, 1):
            np.maximum.at(cell, (j-k)%n, radius)
        i[active] += 1
        active = active[i[active] <= end[active]]
    if not np.all(cell > 0):
        raise ValueError("missing angular coverage")
    return np.maximum(cell, np.roll(cell, 1))/np.cos(np.pi/n)


def buffered(r, allowance):
    """Euclidean relief, resampled at fixed angular spacing for PicoGK."""
    t = np.arange(len(r))*2*np.pi/len(r)
    xy = np.c_[np.cos(t), np.sin(t)]
    base = Polygon(xy*r[:, None])
    ring = base.buffer(allowance, quad_segs=10).exterior
    pts = [ring.intersection(LineString([(0., 0.), 20*u])) for u in xy]
    if any(p.geom_type != "Point" or p.is_empty for p in pts):
        raise ValueError("ambiguous polar section")
    profile = np.array([np.hypot(p.x, p.y) for p in pts])
    if not Polygon(xy*profile[:, None]).contains(base):
        raise ValueError("lost angular envelope")
    return profile


def lobes(r):
    peaks = find_peaks(np.tile(r, 3), prominence=.14)[0]
    return int(((peaks >= len(r)) & (peaks < 2*len(r))).sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rotor", "drive", "datum", "mount", "trial", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    m = json.loads(args.mount.read_text())
    origin = json.loads((args.trial/"trial.json").read_text())
    if (m["accepted_transform"] is not None or m["rotor_sha256"] != fc.ROTOR_SCAN_SHA256
            or origin["mount_sha256"] != fc.sha256(args.mount)
            or m["datum_sha256"] != fc.sha256(args.datum)
            or fc.sha256(args.rotor) != fc.ROTOR_SCAN_SHA256):
        raise ValueError("wrong study inputs")
    folder = args.trial/"order22_plus_0.0"
    checked_rotor(folder)
    v, f = local_drive(args.drive, json.loads(args.datum.read_text()))
    base = swept_profile(v, f)
    radii = buffered(base, .125)
    r, _, z = polar(v)
    if (lobes(radii) != 22 or np.max(r[f[z[f].max(axis=1) >= .20]]) >= 13.1
            or np.max(r[f[z[f].max(axis=1) >= 26]]) >= 10.1):
        raise ValueError("wrong shaft envelope")
    # B and D follow the wheel. Place A and C in quadrature on the opposite carrier.
    xy = np.array(m["rear"]["sections"][1]["centres_mm"])
    direction = xy[1]-xy[3]
    clock = m["candidate_phase_deg"] - np.degrees(np.arctan2(direction[1], direction[0]))
    tails = json.loads((fc.PARAMS/"features.json").read_text())["features"]["back_tails"]["items"]
    phase = np.angle(np.mean(np.exp(8j*np.deg2rad([x["angle_deg"] for x in tails]))), deg=True)/8
    report = dict(scope="conditional_geometry_only", calibrated=False, manufacturing_authorized=False,
                  source_sha256=fc.sha256(Path(__file__)), datum_sha256=fc.sha256(args.datum),
                  mount_sha256=fc.sha256(args.mount), features_sha256=fc.sha256(fc.PARAMS/"features.json"),
                  drive_sha256=m["drive_sha256"], rotor_sha256=m["rotor_sha256"],
                  wheel_sha256=fc.sha256(folder/"rotor.stl"), lobes=lobes(radii),
                  drive_frame_nominal_mm=True, verified_thread=None, verified_bearing=None,
                  shaft_profile=radii.tolist(), allowance_mm=.125, b_deg=float(clock),
                  stud_radius=float(np.mean(np.linalg.norm(xy[:2]-xy[2:], axis=1))/2),
                  outer_deg=float(m["candidate_phase_deg"]-phase), outer_radius=51.62,
                  old_counts={k:q["shaft"][0] for k,q in origin["full_scan"].items()})
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    np.savez(args.output/"drive.npz", v=v, f=f)
    report["drive_frame_sha256"] = fc.sha256(args.output/"drive.npz")
    (args.output/"inputs.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print("Shaft envelope", len(base), lobes(radii), radii.min(), radii.max(), clock)


if __name__ == "__main__":
    main()
