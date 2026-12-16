"""935 photo-guided comparison in nominal mm. Never authorize a joint."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

import fan_common as fc
from compare_joint import checked_rotor, local_drive, pose


def polar(v):
    return np.hypot(*v[:, :2].T), np.arctan2(v[:, 1], v[:, 0]), v[:, 2]


def covered_sector(v):
    """Longest circular run of 10-degree bins present in all twelve axial bands."""
    r, a, z = polar(v)
    mask = (r > 9) & (r < 13) & (z >= -15) & (z < -3)
    counts, _, _ = np.histogram2d(np.degrees(a[mask]), z[mask],
                                  bins=[np.arange(-180, 181, 10), np.arange(-15, -2)])
    good = np.all(counts > 0, axis=1)
    if not good.any():
        raise ValueError("no fully populated sector")
    length, index = max((int(np.cumprod(np.roll(good, -i)).sum()), -i) for i in range(36))
    start = -180 - 10*index
    width = 10*length
    return v[mask & ((np.degrees(a)-start) % 360 < width)], [start, start+width]


def spectrum(v, z0):
    """Fit a trend and angular orders 1..4. Compare additional orders on alternate bands."""
    r, a, z = polar(v)
    base = [np.ones(len(z)), z-z0, (z-z0)**2]
    for k in range(1, 5):
        base.extend([np.cos(k*a), np.sin(k*a)])
    out = {}
    for k in [0, *range(8, 61)]:
        x = np.stack(base+([np.cos(k*a), np.sin(k*a)] if k else []), axis=1)
        rows = []
        for parity in [0, 1]:
            fit = np.floor(z-z0).astype(int) % 2 == parity
            if min(fit.sum(), (~fit).sum()) < 30:
                raise ValueError("missing alternating bands")
            c, _, rank, _ = np.linalg.lstsq(x[fit], r[fit], rcond=None)
            if rank != x.shape[1]:
                raise ValueError("insufficient angular diversity")
            rms = np.sqrt(np.mean((x[~fit] @ c-r[~fit])**2))
            rows.append(dict(rms_mm=float(rms), amplitude_mm=float(np.hypot(*c[-2:])) if k else None,
                             phase_deg=float(np.degrees(np.arctan2(c[-1], c[-2]))) if k else None))
        out[k] = dict(mean_rms_mm=float(np.mean([q["rms_mm"] for q in rows])), splits=rows)
    ranking = sorted(range(8, 61), key=lambda k: out[k]["mean_rms_mm"])
    return dict(n=len(v), top_three=ranking[:3], orders=out)


def match_radii(bore, shaft, angle):
    """Use axial distance and arclength on the reference cylinder. Include wraparound."""
    rb, ab, zb = polar(bore)
    rs, a, zs = polar(shaft)
    theta = np.concatenate([a-2*np.pi, a, a+2*np.pi])
    tree = cKDTree(np.column_stack((11.5*theta, np.tile(zs, 3))))
    out = []
    for half_step in [0, .5]:
        rows = []
        for k in range(22):
            phase = angle + (k+half_step)*360/22
            phi = (np.deg2rad(phase)-ab+np.pi) % (2*np.pi)-np.pi
            distance, idx = tree.query(np.column_stack((11.5*phi, zb)))
            ok = distance < .25
            if ok.sum() < 100:
                raise ValueError("insufficient paired samples")
            delta = rb[ok] - rs[idx[ok] % len(rs)]
            rows.append(dict(deg=phase, pairs=int(ok.sum()), median_mm=float(np.median(delta)),
                             below_minus_half_share=float((delta < -.5).mean())))
        out.append(rows)
    return dict(aligned=out[0], half_step=out[1])


def angular_gaps(xy):
    xy = np.asarray(xy)
    a = np.sort(np.degrees(np.arctan2(xy[:, 1], xy[:, 0])))
    return np.diff(np.r_[a, a[0]+360])


def posts(rotor):
    """Centre candidates by local circles, without assuming quadrant spacing."""
    r, _, z = polar(rotor)
    select = rotor[(r > 20) & (r < 35.2) & (abs(z+40.4) < .9)]
    seeds = np.array([[-9, 26], [15, 22], [8.5, -26], [-15.5, -22.5]])
    xy = select[:, :2]
    far = np.linalg.norm(xy[:, None, :]-seeds, axis=2).min(axis=1) > 5.4
    plane = np.linalg.lstsq(np.c_[xy[far], np.ones(far.sum())], select[far, 2], rcond=None)[0]
    local = rotor[(r > 18) & (r < 37) & (z < -39)]
    height = local[:, :2] @ plane[:2]+plane[2]-local[:, 2]
    results = []
    for h in (.7, 1.7, 2.5, 3.2):
        centres = []
        for seed in seeds:
            samples = local[(abs(height-h) < .375) & (np.linalg.norm(local[:, :2]-seed, axis=1) < 5.4), :2]
            if len(samples) < 10:
                raise ValueError("missing local patch")
            c = np.linalg.lstsq(np.c_[2*samples, np.ones(len(samples))],
                                (samples**2).sum(axis=1), rcond=None)[0][:2]
            centres.append(c)
        xy = np.array(centres)
        # Fit the nearest square by rotating one *opposed* pair relative to the other.
        a = np.degrees(np.arctan2(*xy[:, ::-1].T))
        pair = [(a[i] + ((a[i+2]-a[i]) % 360-180)/2) for i in range(2)]
        delta = float((pair[0]-pair[1]) % 180-90)
        results.append(dict(h_mm=h, centres_mm=xy.tolist(), gaps_deg=angular_gaps(xy).tolist(),
                            pair_shift_deg=delta, diagonal_mm=np.linalg.norm(xy[:2]-xy[2:], axis=1).tolist()))
    return dict(plane=plane.tolist(), sections=results)


def radial_limits(tri):
    """Exact radial range of a triangle projection, including coverage of the origin."""
    v = tri[:, :, :2]
    edge = np.roll(v, -1, axis=1)-v
    denom = (edge*edge).sum(axis=2)
    t = np.divide(-(v*edge).sum(axis=2), denom, where=denom > 0, out=np.zeros_like(denom))
    nearest = v+np.clip(t, 0, 1)[:, :, None]*edge
    low = np.linalg.norm(nearest, axis=2).min(axis=1)
    cross = v[:, :, 0]*edge[:, :, 1]-v[:, :, 1]*edge[:, :, 0]
    low[(cross.min(axis=1) > 0) | (cross.max(axis=1) < 0)] = 0
    return low, np.linalg.norm(v, axis=2).max(axis=1)


def envelope(v, f, bottom, step):
    """Overbound the Z support of each triangle for every touched radial cell."""
    op = np.minimum if bottom else np.maximum
    result = np.full(round(140/step), np.inf if bottom else -np.inf)
    for start in range(0, len(f), 50000):
        tri = v[f[start:start+50000]]
        lo, hi = radial_limits(tri)
        k = np.floor(lo/step).astype(int)
        end = np.minimum(np.floor(hi/step).astype(int), len(result)-1)
        z = op.reduce(tri[:, :, 2], axis=1)
        active = np.flatnonzero(k <= end)
        while len(active):
            op.at(result, k[active], z[active])
            k[active] += 1
            active = active[k[active] <= end[active]]
    return result


def retainer_window(v, f, zmin):
    local = v[(np.hypot(*v[:, :2].T) < 25) & (v[:, 2] >= zmin)]
    if not len(local):
        raise ValueError("missing central wall")
    zmax = v[:, 2][f].max(axis=1)
    return float(radial_limits(v[f[zmax >= zmin]])[0].min())


def clearance(d, df, v, f):
    values = {}
    for pitch in (.25, .1, .05):
        gap = envelope(v, f, True, pitch)-envelope(d, df, False, pitch)
        pieces = [(13, 17.5), (17.5, 140), (53, 62)]
        values[str(pitch)] = {f"{lo}-{hi}": float(gap[round(lo/pitch):round(hi/pitch)].min())
                              for lo, hi in pieces}
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rotor", "drive", "datum", "folder", "output"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    if a.output.exists():
        raise ValueError("use a new report")
    raw, rf = fc.load_obj(a.rotor, fc.ROTOR_SCAN_SHA256)
    r = fc.to_fan(raw, fc.load_frame())
    datum = json.loads(a.datum.read_text())
    d, df = local_drive(a.drive, datum)
    v, f = checked_rotor(a.folder)
    lo, _ = pose(r, False)
    hi, _ = pose(r, True)
    bore, sector = covered_sector(r)
    rd, _, z = polar(d)
    shaft = d[(rd > 8) & (rd < 15) & (z >= 1) & (z < 19)]
    bs = spectrum(bore, -15)
    ds = spectrum(shaft, 1)
    phase = float(np.mean([p["phase_deg"] for s in [bs, ds] for p in s["orders"][22]["splits"]])/11)
    b = bore @ lo[:3, :3].T + lo[:3, 3]
    # match_radii expects the unreflected bore angular direction.
    b[:, 1] *= -1
    pairs = match_radii(b, shaft, phase)
    front = v @ lo[:3, :3].T + lo[:3, 3]
    points = r @ lo[:3, :3].T + lo[:3, 3]
    result = dict(schema="935/mount-screen/1", assumed_mm_per_unit=1, scale_verified=False,
                  accepted_transform=None, manufacturing_authorized=False,
                  rotor_sha256=fc.ROTOR_SCAN_SHA256, drive_sha256=fc.DRIVE_SCAN_SHA256,
                  stl_sha256=fc.sha256(a.folder/"rotor.stl"), datum_sha256=fc.sha256(a.datum),
                  frame_sha256=fc.sha256(fc.PARAMS/"frame.json"), code_sha256=fc.sha256(Path(__file__)),
                  versions={key: version(key) for key in ("numpy", "scipy")},
                  test_pose_mm=lo.tolist(), rotor_span_mm=float(lo[2, 3]+hi[2, 3]),
                  exposed_tip_mm=datum["features"]["end"]["z_mm"]-lo[2, 3]-hi[2, 3],
                  rear=posts(r), sector_deg=sector, bore=bs, shaft=ds, candidate_phase_deg=phase,
                  raw_offsets=pairs, all_clock_axial_bounds_mm=clearance(d, df, front, f),
                  upper_window_mm={str(h): [retainer_window(points, rf, h),
                                            retainer_window(front, f, h)] for h in (27, 28, 30)})
    with a.output.open("x") as stream:
        json.dump(result, stream, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
