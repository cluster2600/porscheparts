"""Reversible nominal spline tests. The original CAD and both scans stay unchanged."""
import argparse
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np

import fan_common as fc
from check_rotor_mesh import audit, binary_triangles
from compare_joint import checked_rotor, local_drive
from mount_screen import polar


def wave(theta, fit, order=22, phase=0.):
    # Phase is relative to the measured shaft frame. Only the modelled frequency changes.
    u = order*(theta - np.deg2rad(phase))
    a, b, c, d = fit["cos_sin_mm"]
    return (fit["mean_diameter_mm"]/2 + a*np.cos(u) + b*np.sin(u)
            + c*np.cos(2*u) + d*np.sin(2*u))


def profiles(test, fit):
    radius, theta, _ = polar(test)
    rows = []
    for order in (21, 22, 23):
        sweep = np.arange(180)*360/(180*order)
        outside = radius[None, :]-wave(theta[None, :], fit, order, sweep[:, None])
        for i, label in [(0, "indexed"), (90, "half_pitch"),
                         (int(np.argmin(np.mean(outside**2, axis=1))), "best_rms")]:
            h = outside[i]
            rows.append(dict(order=order, trial=label, phase_deg=float(sweep[i]),
                             rms_mm=float(np.sqrt(np.mean(h**2))), p95_mm=float(np.quantile(h, .95)),
                             max_mm=float(h.max()), outside={str(x): int((h>x).sum())
                                                            for x in (0, .1, .2, .3, .5)}))
    return rows


def stl(path, v, f):
    t = v[f]
    normals = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    if lengths.min() <= 0:
        raise ValueError("degenerate trial triangle")
    data = np.zeros(len(f), dtype=[("normal", "<f4", 3), ("xyz", "<f4", (3, 3)), ("tag", "<u2")])
    data["normal"] = normals/lengths[:, None]
    data["xyz"] = t
    with path.open("xb") as stream:
        stream.write(b"935 INSPECTION ONLY".ljust(80, b" ")+len(f).to_bytes(4, "little"))
        data.tofile(stream)


def cut(v, f, fit, margin, path):
    import manifold3d as m
    base = m.Manifold(m.Mesh64(np.ascontiguousarray(v, dtype=float), f.astype(np.uint64)))
    # The same wave uses vertex samples on the inspection grid and midpoint
    # samples on the fine grid. Keep rejected float32 tessellations separately.
    offset = .5 if len(f) > 1000000 else 0.
    t = (np.arange(22*32)+offset)*(2*np.pi/(22*32))
    radii = wave(t, fit)+margin
    section = m.CrossSection([np.column_stack([np.cos(t)*radii, np.sin(t)*radii])])
    tool = m.Manifold.extrude(section, 90.).translate((0., 0., -50.))
    part = base-tool
    if part.status() != m.Error.NoError or part.is_empty():
        raise ValueError("bore trial failed")
    mesh = part.to_mesh64()
    stl(path, mesh.vert_properties[:, :3], mesh.tri_verts)
    tri = binary_triangles(path.read_bytes())
    receipt = audit(tri)
    receipt.update(stl_sha256=fc.sha256(path), trial_radial_bias_mm=margin, sample_offset=offset,
                   source="experimental bore relief", manufacturing_authorized=False)
    with (path.parent/"audit.json").open("x") as stream:
        json.dump(receipt, stream, indent=2, allow_nan=False)
    if not receipt["mesh_pass"]:
        raise ValueError("experimental mesh failed audit")
    v, idx = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    return v, idx.reshape(-1, 3).astype(np.int64)


def inside(v, f, d, offsets):
    import igl
    radius, _, z = polar(d)
    zones = {"shaft": (radius > 8) & (radius < 15) & (z >= 1) & (z < 19),
             "shoulder": (radius >= 13) & (radius <= 15) & (abs(z) < 1),
             "other": (radius < 140) & (z > -40)}
    zones["other"] &= ~(zones["shaft"] | zones["shoulder"])
    mask = np.logical_or.reduce(list(zones.values()))
    query = d[mask][None, :, :]-np.array(offsets)[:, None, None]*[0, 0, 1]
    depth = -igl.signed_distance(query.reshape(-1, 3), v, f,
                                 igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0].reshape(len(offsets), -1)
    if not np.isfinite(depth).all():
        raise ValueError("invalid distances")
    result = {}
    for name, zone in zones.items():
        values = depth[:, zone[mask]]
        result[name] = [dict(offset_mm=off, witnesses=values.shape[1], inside=int((row>0).sum()),
                             max_depth_mm=float(row.max()), above_0p2=int((row>.2).sum()))
                        for row, off in zip(values, offsets)]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("drive", "datum", "mesh", "mount", "out"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    mount = json.loads(a.mount.read_text())
    if (mount["stl_sha256"] != fc.sha256(a.mesh/"rotor.stl")
            or mount["datum_sha256"] != fc.sha256(a.datum)
            or mount["accepted_transform"] is not None):
        raise ValueError("mismatched geometry or report")
    a.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    datum = json.loads(a.datum.read_text())
    d, _ = local_drive(a.drive, datum)
    fit = datum["features"]["lobed"]
    if fit["angular_order"] != 22:
        raise ValueError("unexpected shaft order")
    v, f = checked_rotor(a.mesh)
    t = np.array(mount["test_pose_mm"])
    theta = np.deg2rad(mount["candidate_phase_deg"])
    c, s = np.cos(theta), np.sin(theta)
    turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    v = (v @ t[:3, :3].T + t[:3, 3]) @ turn.T
    test = d[1::2]
    r, _, z = polar(test)
    band = test[(r > 8) & (r < 15) & (z >= 1) & (z < 19)]
    rd, _, zd = polar(d)
    band_xyz = d[(rd > 8) & (rd < 15) & (zd >= 1) & (zd < 19)]
    band_xyz.astype("<f4").tofile(a.out/"shaft.f32")
    report = dict(status="diagnostic_only", witness_sha256=fc.sha256(a.out/"shaft.f32"), manufacturing_authorized=False, accepted_transform=None,
                  code_sha256=fc.sha256(Path(__file__)), mount_sha256=fc.sha256(a.mount),
                  source_stl_sha256=mount["stl_sha256"], drive_sha256=fc.DRIVE_SCAN_SHA256,
                  versions={k: version(k) for k in ("numpy", "libigl", "manifold3d")},
                  shaft_test_n=len(band), comparisons=profiles(band, fit), full_scan={})
    for margin in (None, 0., .3):
        label = "smooth" if margin is None else f"order22_plus_{margin}"
        if margin is None:
            xyz, faces = v, f
        else:
            dest = a.out/label
            dest.mkdir()
            xyz, faces = cut(v, f, fit, margin, dest/"rotor.stl")
        report["full_scan"][label] = inside(xyz, faces, d, [0., .25, .5])
        (a.out/"trial.json").write_text(json.dumps(report, indent=2, allow_nan=False))
        print(label, report["full_scan"][label]["shaft"][0], flush=True)


if __name__ == "__main__":
    main()
