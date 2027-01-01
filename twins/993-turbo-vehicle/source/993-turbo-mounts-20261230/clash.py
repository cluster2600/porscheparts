"""Frame-zero support-to-car screen. Use --export to test the metric output itself."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import fcl
import numpy as np
from pxr import Usd, UsdGeom

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent / '993-turbo-intake-20261230' / 'Vehicle.usdc'
CAD = HERE / 'surfaces.npz'
BASIS = HERE / 'evidence.json'
STUDY = '/Turbo/Engine/SupportStudy'
SKIP = ('/Turbo/Engine/Carrier0', '/Turbo/Chassis/SupportReferences')
MARGIN = 5.0  # Near-pair reporting threshold in mm, not an engineering requirement.


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


class Surface:
    def __init__(self, vertices, faces):
        v = np.ascontiguousarray(vertices, dtype='float64')
        f = np.ascontiguousarray(faces, dtype='int32')
        assert v.ndim == f.ndim == 2 and v.shape[1] == f.shape[1] == 3
        assert np.isfinite(v).all() and f.min() >= 0 and f.max() < len(v)
        self.v, self.f = v, f
        self.lo, self.hi = v.min(0), v.max(0)
        model = fcl.BVHModel()
        model.beginModel(len(f), len(v))
        model.addSubModel(v, f)
        model.endModel()
        self.obj = fcl.CollisionObject(model)


def crossing(a, b):
    # FCL's reported contact position may be on just one face. Intersect the
    # returned triangle pair directly. Coplanar contacts can lack a unique witness.
    points = []
    for p, q in ((a, b), (b, a)):
        for start, end in zip(p, np.roll(p, -1, axis=0)):
            matrix = np.column_stack((end - start, q[0] - q[1], q[0] - q[2]))
            if abs(np.linalg.det(matrix)) < 1e-10:
                continue
            t, u, v = np.linalg.solve(matrix, q[0] - start)
            if min(t, u, v, 1 - t, 1 - u - v) >= -1e-7:
                points.append(start + t * (end - start))
    if points:
        return np.tile(np.mean(points, axis=0), (2, 1))
    return np.full((2, 3), '')


def on_face(point, triangle):
    # Verify the witness lies on the reported facet using barycentric weights.
    edges = (triangle[1:] - triangle[0]).T
    u, v = np.linalg.lstsq(edges, point - triangle[0], rcond=None)[0]
    projected = triangle[0] + edges @ np.array([u, v])
    return min(u, v, 1 - u - v) >= -1e-5 and np.linalg.norm(point - projected) < 1e-5


def compare(a, b):
    c = fcl.CollisionResult()
    request = fcl.CollisionRequest(num_max_contacts=1, enable_contact=True)
    if fcl.collide(a.obj, b.obj, request, c):
        i, j = c.contacts[0].b1, c.contacts[0].b2
        pts = crossing(a.v[a.f[i]], b.v[b.f[j]])
        return 'surface_contact', 0., pts, i, j
    d = fcl.DistanceResult()
    gap = fcl.distance(a.obj, b.obj, fcl.DistanceRequest(enable_nearest_points=True), d)
    pts = np.array(d.nearest_points)
    assert gap >= 0 and np.isfinite(gap)
    assert abs(np.linalg.norm(pts[0] - pts[1]) - gap) < 1e-6
    assert on_face(pts[0], a.v[a.f[d.b1]]) and on_face(pts[1], b.v[b.f[d.b2]])
    return 'gap', gap, pts, d.b1, d.b2


def check_kernel():
    p = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0.]])
    q = np.array([[.1, .1, -1], [.1, .1, 1], [.5, .5, 1]])
    f = [[0, 1, 2]]
    a = Surface(p, f)
    assert compare(a, a)[0] == 'surface_contact'
    event, _, points, *_ = compare(a, Surface(q, f))
    assert event == 'surface_contact' and np.allclose(points, [.2, .2, 0])
    assert compare(a, Surface(p + [0, 0, 3], f))[:2] == ('gap', 3.)


def faces(prim):
    mesh = UsdGeom.Mesh(prim)
    assert np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get(0)) == 3), prim
    return np.asarray(mesh.GetFaceVertexIndicesAttr().Get(0)).reshape(-1, 3)


def screen(export):
    stagefile = HERE / 'EngineInBody.usdc' if export else STAGE
    prefix = 'clash-export' if export else 'clash'
    signatures = {p.name: digest(p) for p in [stagefile, BASIS, CAD]}
    evidence = json.loads(BASIS.read_text())
    if not export:
        assert signatures[STAGE.name] == evidence['sha256'][STAGE.name]
    offset = np.array(evidence['engine_study_translation_mm'])
    stage = Usd.Stage.Open(str(stagefile))
    scale = UsdGeom.GetStageMetersPerUnit(stage) * 1000
    assert scale == (1000 if export else 1)
    cache = UsdGeom.XformCache(Usd.TimeCode(0))
    engine = np.array(cache.GetLocalToWorldTransform(stage.GetPrimAtPath('/Turbo/Engine')))
    assert np.allclose(engine[:3,:3], np.eye(3), rtol=0, atol=1e-7)
    assert np.allclose(engine[3,:3] * scale, offset, rtol=0, atol=1e-4)

    def local(prim):
        if prim.IsA(UsdGeom.Mesh):
            v = np.asarray(UsdGeom.Mesh(prim).GetPointsAttr().Get(0), dtype=float)
        else:
            extent = np.asarray(UsdGeom.Boundable(prim).ComputeExtent(0))
            v = np.array(list(product(*extent.T)))
        xf = np.array(cache.GetLocalToWorldTransform(prim))
        return (v @ xf[:3,:3] + xf[3,:3]) * scale - offset

    study = {}
    with np.load(CAD) as npz:
        for key in npz.files:
            if key.endswith('_p'):
                name = key[:-2]
                p, t = npz[key], npz[name + '_t']
                if export:
                    prim = stage.GetPrimAtPath(STUDY + '/' + name.replace('__', '/'))
                    assert prim and prim.IsA(UsdGeom.Mesh), name
                    v, f = local(prim), faces(prim)
                    assert len(f) == len(t), (name, 'exported study has different face count')
                    assert np.allclose(p[t], v[f], atol=1e-3, rtol=0), name
                    p, t = v, f
                study[name] = Surface(p, t)
    stats = Counter()
    rows = []
    for prim in stage.Traverse():
        if not prim.IsA(UsdGeom.Gprim):
            continue
        path = str(prim.GetPath())
        if path.startswith(STUDY + '/'):
            stats['exported_study'] += 1
            continue
        if any(path == s or path.startswith(s + '/') for s in SKIP):
            stats['excluded'] += 1
            continue
        stats[str(prim.GetTypeName())] += 1
        v = local(prim)
        left, right = v.min(0), v.max(0)
        obj = None
        for name, cad in study.items():
            lb = np.linalg.norm(np.maximum(0, np.maximum(left - cad.hi, cad.lo - right)))
            extra = ((name == 'Bracket18__SteppedPlate' and
                      path.startswith(('/Turbo/Engine/CaseL0/', '/Turbo/Engine/CaseR0/')))
                     or (name.endswith('CupFlange') and path == '/Turbo/Exterior/body'))
            if lb > MARGIN and not extra:
                continue
            assert prim.IsA(UsdGeom.Mesh), path  # Never approximate a near analytic shape.
            if obj is None:
                obj = Surface(v, faces(prim))
            event, gap, pts, i, j = compare(cad, obj)
            assert gap + 1e-6 >= lb, (name, path)
            if event == 'surface_contact':
                print(name, path, event, pts[0])
            rows.append([name, path, event, lb, gap, *pts.ravel(), i, j])
            stats[event] += 1
    assert stats['exported_study'] == (len(study) if export else 0)
    assert all(signatures[p.name] == digest(p) for p in [stagefile, BASIS, CAD])
    total = sum(stats[k] for k in ('Mesh', 'Sphere', 'Cylinder'))
    assert total and study and rows
    with (HERE / (prefix + '.csv')).open('w', newline='') as fp:
        writer = csv.writer(fp)
        writer.writerow(['study', 'vehicle', 'status', 'bbox_gap_mm', 'surface_gap_mm',
                         'study_x', 'study_y', 'study_z', 'vehicle_x', 'vehicle_y', 'vehicle_z',
                         'study_triangle', 'vehicle_triangle'])
        writer.writerows(rows)
    print(prefix, stats, len(study))
    notes = [
        '# Frame-zero support clearance screen', '',
        f'Tested {len(study)} study meshes against {total} vehicle prims in {stagefile.name}. '
        f'Of {len(study)*total:,} cross-pairs, {len(rows)} received triangle tests. '
        f'FCL found {stats["surface_contact"]} touching or intersecting pairs.', '',
        '## Contacts, nearby surfaces and attachment context', '',
        '| Study mesh | Vehicle mesh | Result in mm |',
        '| --- | --- | ---: |',
    ]
    for name, path, event, _, gap, *_ in sorted(rows, key=lambda r: r[4]):
        if (gap <= MARGIN or path.endswith(('/ShellL', '/ShellR', '/RibsL', '/RibsR'))
                or (name.endswith('CupFlange') and path == '/Turbo/Exterior/body')):
            label = 'contact' if event == 'surface_contact' else f'{gap:.3f}'
            notes.append(f'| {name} | {path} | {label} |')
    notes += ['', '## Scope', '',
              'All distances and witness coordinates are in millimetres about the crank origin, '
              'with X forward, Y left and Z up. The body skin is an exterior visual surface. '
              'Neither the body skin nor the engine shell supplies a measured attachment seat.', '',
              'Frame 0 only. The old Carrier0 and Chassis/SupportReferences are excluded. '
              'Bounds reject pairs separated by more than 5 mm, except for explicit plate-to-case '
              'and cup-to-body checks. All cylinders and spheres cleared that bounds screen. '
              'FCL compares triangles for the remaining pairs, including visual proxies. '
              'The threshold selects candidates and has no tolerance significance.', '',
              'Contact includes touching. Triangle indices are zero-based. A contact witness refers '
              'to the first reported triangle pair and can be blank on coplanar faces. '
              'The screen does not test containment, support-to-support contacts, moving parts, '
              'material compliance or physical fit. Mesh gaps are model diagnostics only.', '',
              'The earlier clash-initial.csv records the pre-adjustment screen against the '
              'same vehicle. Use its contact flags for comparison only. The two original contact '
              'coordinates came from the FCL solver and may lie away from the intersecting edge.', '',
              '## Reproduction', '',
              'From the repository root run '
              '`.venv-check/bin/python3 work/993-turbo-mounts-20261230/clash.py'
              + (' --export' if export else '') + '`.', '',
              f'OpenUSD {Usd.GetVersion()}, python-fcl {fcl.__version__}, NumPy {np.__version__}.', '']
    notes += [f'- {k} SHA-256 `{v}`' for k, v in signatures.items()]
    (HERE / (prefix + '.md')).write_text('\n'.join(notes) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', action='store_true')
    check_kernel()
    screen(parser.parse_args().export)
