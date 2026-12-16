"""Independent angular holdout and axial stack checks on the private 935 mount."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import fan_common as fc
    from check_rotor_mesh import binary_triangles
    from compare_joint import rigid
    from mount_screen import polar, radial_limits
finally:
    sys.path.pop(0)


def fit_band(points, threaded):
    """Fit on alternating 15 degree sectors, then score the untouched sectors."""
    r, theta, z = polar(points)
    u = z-z.mean()
    sectors = np.floor((theta+np.pi)*12/np.pi).astype(int) % 24
    counts = np.bincount(sectors, minlength=24)
    if min(np.count_nonzero(counts[i::2] >= 10) for i in (0, 1)) < 9:
        raise ValueError("insufficient angular coverage")
    gaps = np.diff(np.sort(theta), append=theta.min()+2*np.pi)
    base = np.c_[np.ones(len(u)), u, u*u, np.cos(theta), np.sin(theta),
                 np.cos(2*theta), np.sin(2*theta)]
    folds = []
    for parity in (0, 1):
        train = sectors % 2 == parity

        def score(order, period):
            phase = 2*np.pi*u/period-order*theta if threaded else order*theta
            x = np.column_stack([base, np.cos(phase), np.sin(phase)])
            coeff, _, rank, _ = np.linalg.lstsq(x[train], r[train], rcond=None)
            if rank != x.shape[1]:
                raise ValueError("degenerate fit")
            sq = (r-x@coeff)**2
            return dict(order=order, period_mm=period,
                        train_rms_mm=float(np.sqrt(sq[train].mean())),
                        test_rms_mm=float(np.sqrt(sq[~train].mean())))

        def best(order):
            if not threaded:
                return score(order, None)
            def search(grid):
                return min((score(order, j/1000) for j in grid), key=lambda x: x["train_rms_mm"])
            coarse = search(range(500, 3001, 25))
            j = round(coarse["period_mm"]*1000)
            return search(range(max(j-25, 500), min(j+25, 3000)+1))

        orders = (0, 1, -1, 2, -2) if threaded else range(8, 61)
        ranking = sorted(map(best, orders), key=lambda x: x["train_rms_mm"])
        folds.append(dict(train_sector_parity=parity, held_out=int((~train).sum()),
                          winner=ranking[0], ranked=ranking))
    return dict(n=len(r), sector_counts=counts.tolist(), max_azimuth_gap_deg=float(np.rad2deg(gaps.max())),
                diameter_p01_p50_p99_mm=np.percentile(2*r, [1, 50, 99]).tolist(),
                folds=folds)


def clearance(tri, drive, faces):
    """Bound radial separation at all angles across the part's full axial span."""
    low, high = tri[:, :, 2].min(), tri[:, :, 2].max()
    z = drive[faces, 2]
    keep = (z.max(axis=1) >= low) & (z.min(axis=1) <= high)
    if not keep.any():
        raise ValueError("missing axial overlap")
    r = np.hypot(*drive[faces[keep]].reshape(-1, 3)[:, :2].T)
    bore = radial_limits(tri)[0].min()
    return dict(z_mm=[float(low), float(high)], min_bore_radius_mm=float(bore),
                upper_shaft_radius_mm=float(r.max()), shaft_faces=int(keep.sum()),
                lower_gap_mm=float(bore-r.max()))


def common_flat(lower, upper, level):
    """Intersection area of coplanar STL triangles, excluding curved edge patches."""
    from shapely import polygons, union_all

    def face(tri):
        on_plane = np.all(tri[:, :, 2] == level, axis=1)
        if not on_plane.any():
            raise ValueError("missing coplanar face")
        return union_all(polygons(tri[on_plane, :, :2]))

    return float(face(lower).intersection(face(upper)).area)


def crossing_scan(hub, drive, faces, seat):
    """Report only sampled trial poses, never backlash or elastic contact."""
    from igl.copyleft.cgal import intersect_other

    hv, inv = np.unique(hub.reshape(-1, 3), axis=0, return_inverse=True)
    hf = np.ascontiguousarray(inv.reshape(-1, 3), dtype=np.int64)
    ids, inv = np.unique(faces[drive[faces, 2].max(axis=1) >= 0], return_inverse=True)
    df = np.ascontiguousarray(inv.reshape(-1, 3), dtype=np.int64)
    xyz = drive[ids]

    def count(angle=0., advance=0.):
        t = np.deg2rad(angle)
        c, s = np.cos(t), np.sin(t)
        v = xyz @ [[c, s, 0], [-s, c, 0], [0, 0, 1]] + [0, 0, advance]
        return len(intersect_other(hv, hf, v, df, detect_only=True)[0])

    if seat <= 0 or count():
        raise ValueError("invalid unloaded reference")
    rows = []
    for key, step, n in (("angle", .025, 40), ("angle", -.025, 40), ("advance", .005, 40)):
        for i in range(1, n+1):
            hits = count(**{key: i*step})
            if hits:
                rows.append(dict(quantity=key, last_clear=(i-1)*step, first_crossing=i*step,
                                 crossing_pairs=hits, step=step))
                break
        else:
            raise ValueError("contact outside search")
    return dict(shafts_positive_angle_about_z=True, angle_unit="deg", advance_unit="mm",
                shoulder_advance_mm=seat, shoulder_crossing_pairs=count(advance=seat),
                transitions=rows)


def review(root, datum_path):
    case_path = root/"input/inputs.json"
    path = root/"input/drive.npz"
    folder = root/"corrected"
    manifest = folder/"assembly.json"
    inputs = json.loads(case_path.read_text())
    datum = json.loads(datum_path.read_text())
    assembly = json.loads(manifest.read_text())
    if (inputs["datum_sha256"] != fc.sha256(datum_path)
            or inputs["drive_frame_sha256"] != fc.sha256(path)
            or assembly["trace"]["case"] != fc.sha256(case_path)
            or inputs["drive_sha256"] != fc.DRIVE_SCAN_SHA256
            or datum["source_sha256"] != fc.DRIVE_SCAN_SHA256
            or datum["mm_per_source_unit"] != 1 or datum["features"]["shoulder"]["z_mm"] != 0):
        raise ValueError("inconsistent shaft frame")
    transform = rigid(datum["source_to_local"])
    parts = {}
    for name in ("Hub", "Nut", "Washer"):
        row = assembly["parts"][name]
        file = folder/(name+".stl")
        if not row["mesh_pass"] or row["sha256"] != fc.sha256(file):
            raise ValueError("changed or unaudited mesh")
        parts[name] = binary_triangles(file.read_bytes())
    with np.load(path) as data:
        drive, f = data["v"], data["f"]
    r, _, z = polar(drive)
    tip = drive[(z >= 26) & (z < 35) & (r > 8) & (r < 13)]
    teeth = drive[(z >= 1) & (z < 19) & (r > 8) & (r < 15)]
    if len(tip) != 5919 or len(teeth) != 12226:
        raise ValueError("unexpected shaft bands")
    radial = {k: clearance(parts[k], drive, f) for k in ("Nut", "Washer")}
    seat = float(parts["Hub"][:, :, 2].min())
    z1, z2 = radial["Washer"]["z_mm"]
    area = dict(hub_washer=common_flat(parts["Hub"], parts["Washer"], z1),
                washer_nut=common_flat(parts["Washer"], parts["Nut"], z2))
    return dict(case_sha256=fc.sha256(case_path), assembly_sha256=fc.sha256(manifest),
                code_sha256=fc.sha256(Path(__file__)), drive_sha256=inputs["drive_sha256"],
                transform_determinant=float(np.linalg.det(transform[:3, :3])),
                mm_per_unit=1, scale_verified=False, thread_specification=None,
                spline_specification=None, safe_speed_rpm=None, manufacturing_authorized=False,
                physical_fit=False, thread=fit_band(tip, True), spline=fit_band(teeth, False),
                clearance=radial, coplanar_overlap_mm2=area,
                highest_scan_vertex_above_nut_mm=float(z.max()-radial["Nut"]["z_mm"][1]),
                shaft_to_hub=crossing_scan(parts["Hub"], drive, f, seat))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("component_directory", "datum", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    report = review(args.component_directory, args.datum)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)


if __name__ == "__main__":
    main()
