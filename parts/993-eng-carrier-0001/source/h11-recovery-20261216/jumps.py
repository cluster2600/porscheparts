"""Interior-only P1 traction jump marking for the 993 carrier.

Compile jumps.cpp with -O3 -std=c++17 -ffp-contract=off -dynamiclib.
Verify both complete native H10 fields before marking H11.
"""
import argparse
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'

import numpy as np

HERE = Path(__file__).resolve().parent
CASES = ('gravity', 'combined')
DOC = Path('docs/reports/carrier-h10-native-results-20261107')
PUBLIC = '9ad14fa903c40739a5217e2d853086c1381318ccb37d22da78b149471afa7d4b'
MARKING = '1e33415293b27d48afefc42f207b9755076ef492c1e0525f65ebf078cc4b4669'
E = 107000.
RELATIVE = 1e-9
ABSOLUTE = 1e-16


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def pinned(path, expected):
    check(sha(path) == expected, 'Hash mismatch ' + path.name)
    return path


def pair(vertices, tets, stresses, modulus=E):
    nv, ne = len(vertices), len(tets)
    check(0 < nv < 2**32 and 0 < ne < 2**32, 'Invalid mesh size')
    check(vertices.shape == (nv, 3) and vertices.dtype == '<f8', 'Vertices')
    check(tets.shape == (ne, 4) and tets.dtype == '<i8', 'Tetrahedra')
    check(len(stresses) == 2 and all(a.shape == (ne, 6) and a.dtype == '<f8'
                                     for a in stresses), 'Stress arrays')
    for a in [vertices, tets, *stresses]:
        check(a.flags.c_contiguous, 'C-contiguous array required')
        if a.dtype == '<f8':
            for lo in range(0, len(a), 100000):
                check(np.isfinite(a[lo:lo+100000]).all(), 'Non-finite input')
    out = [np.zeros(ne), np.zeros(ne)]
    degree = np.zeros(ne, np.uint8)
    counts = np.zeros(4, np.uint64)
    fn = ct.CDLL(str(HERE / 'jumps.dylib')).jumps
    fn.argtypes = [ct.c_uint32, ct.c_uint32, *([ct.c_void_p]*4), ct.c_double, *([ct.c_void_p]*4)]
    fn.restype = ct.c_int
    code = fn(nv, ne, *(a.ctypes.data for a in [vertices, tets, *stresses]), modulus,
              *(a.ctypes.data for a in [*out, degree, counts]))
    check(code == 0, 'Face pairing refused with code ' + str(code))
    boundary, interior, ng, nc = map(int, counts)
    check(2*interior + boundary == 4*ne and int(degree.sum()) == 2*interior, 'Face counts')
    check(all(np.isfinite(v).all() and v.min() >= 0 for v in out), 'Invalid indicator')
    return out, degree, dict(interior_faces=interior, boundary_faces=boundary,
                             nonzero_faces=dict(zip(CASES, (ng, nc))))


def tests():
    # Shared 3-4-5 triangle in xy, area 6. Only xz, yz and zz contribute.
    v = np.array([[0,0,0],[3,0,0],[0,4,0],[0,0,1],[0,0,-2],[1,1,1]], float)
    t = np.array([[0,1,2,3],[1,0,2,4]], dtype='<i8')
    stress = np.array([[2,3,4,5,6,7],[11,12,1,8,2,-5]], float)
    (g, c), degree, counts = pair(v, t, [stress, np.ones_like(stress)])
    check(np.allclose(g, 5*6*(3**2+4**2+12**2)/(2*E), atol=0., rtol=1e-14), 'Shear order')
    check(not c.any() and np.all(degree == 1), 'Equal stress')
    check(counts['interior_faces'] == 1 and counts['boundary_faces'] == 6, 'Face counts')
    bad = np.vstack([t, [1,2,0,5]])
    try:
        pair(v, bad, [np.ones((3,6))]*2)
    except ValueError as exc:
        check('code 4' in str(exc), 'Incorrect rejection')
    else:
        raise ValueError('Nonmanifold face accepted')


def parity(a, b):
    largest = 0.
    fail, exact = 0, 0
    diff = []
    for lo in range(0,len(a),200000):
        lhs, rhs = a[lo:lo+200000], b[lo:lo+200000]
        err = np.abs(lhs-rhs)
        largest = max(largest, float(err.max()))
        exact += int(np.count_nonzero(err == 0))
        fail += int(np.count_nonzero(err > ABSOLUTE+RELATIVE*rhs))
        diff.append(float(err.sum()))
    result = dict(max_abs=largest, relative_l1=math.fsum(diff)/float(b.sum()), exact=exact,
                  rows=len(a), outside_tolerance=fail)
    print(result, flush=True)
    return result


def mesh(directory, contract):
    v, t = [np.load(directory / 'decoded' / name, mmap_mode='r', allow_pickle=False)
            for name in ('vertices.npy','cells.npy')]
    check(v.shape == (contract['vertex_count'], 3) and t.shape == (contract['element_count'], 4),
          'Mismatched mesh size')
    check(hashlib.sha256(v).hexdigest() == contract['serialized_vertex_bytes_sha256']
          and hashlib.sha256(t).hexdigest() == contract['connectivity_i8_bytes_sha256'], 'Mesh changed')
    return v, t


def replay(args):
    if args.stage == 'h10':
        source = args.comparison / 'extraction.json'
        record = json.loads(source.read_text())
        reference = json.loads(pinned(DOC / 'results.json', PUBLIC).read_text())
        check(record['public_receipt_sha256'] == PUBLIC, 'Unexpected native release')
        for k in CASES:
            check(record['cases'][k]['native_sha256'] == reference['cases'][k]['recovery']['raw_sha256'],
                  'Incomplete native extraction')
        inp = json.loads(pinned(DOC / 'marking-intake.json', MARKING).read_text())
        cases = record['cases']
        folder = args.geometry / 'geometry-h10-selection-004'
        contract = dict(vertex_count=5039930, element_count=20083501,
                        serialized_vertex_bytes_sha256='3b953e3b8cb61d11fa0c91c0d310b677b6c4e4598928e183db03c8cdd7d35d8c',
                        connectivity_i8_bytes_sha256='1eba4ad07d118d63588f2d793a09972666abc547090279a1a734157f3f6349dc')
        works = [inp['marking']['cases'][k]['normalization_work_Nmm'] for k in CASES]
    else:
        check(args.verification is not None, 'H10 verification is required')
        cert = json.loads(args.verification.read_text())
        check(cert['status'] == 'complete_H10_native_replay_passed'
              and cert['sources'] == sources() and cert['reference_sha256'] == MARKING, 'Unverified method')
        source = args.comparison / 'result.json'
        record = json.loads(source.read_text())
        check(record['status'] == 'complete_two_case_reconstruction_global_checks_passed'
              and all(record['cases'][k]['packet_global_checks_passed'] for k in CASES),
              'Both full global comparison checks required')
        check(record['stress_order'] == ['xx','yy','zz','xy','xz','yz'] and record['stress_units'] == 'MPa'
              and record['E_MPa'] == E, 'Stress convention mismatch')
        folder = args.geometry
        assembly = json.loads(pinned(folder / 'assembly.json', record['source']['assembly_sha256']).read_text())
        contract = record['source']['H11']
        check(assembly['contract'] == contract, 'Different H11 geometry')
        cases = {k:record['cases'][k]['H11'] for k in CASES}
        works = [cases[k]['external_work_Nmm'] for k in CASES]
    check(all(x > 0 and math.isfinite(x) for x in works), 'Invalid work')
    stress = [np.load(pinned(args.comparison / f'stress-{k}.npy', cases[k]['stress_npy_sha256']),
                      mmap_mode='r', allow_pickle=False) for k in CASES]
    v, t = mesh(folder, contract)
    print('Geometry and field checks passed', len(v), len(t), flush=True)
    output, degree, counts = pair(v, t, stress)
    print(counts, flush=True)
    check(counts['boundary_faces'] == 5764688, 'Exterior changed')
    output.append(output[0]/works[0] + output[1]/works[1])
    check(np.isfinite(output[2]).all(), 'Non-finite joint result')
    names = (*CASES, 'joint')
    report = dict(sources=sources(), comparison_sha256=sha(source), mesh=contract,
                  E_MPa=E, cells=len(t), vertices=len(v), counts=counts, vectors={},
                  stress_sha256={k:cases[k]['stress_npy_sha256'] for k in CASES},
                  external_work_Nmm=dict(zip(CASES,works)),
                  formula='Half h_f A_f ||(sigma_i - sigma_j) n_f||^2 / E to each adjacent cell',
                  joint='gravity/W_gravity + combined/W_combined',
                  boundary_residuals_included=False, convergence_claimed=False,
                  scope='Interior marking indicator on the serialized mesh. No global error bound.')
    ok = True
    for name, a in zip(names, output):
        row = dict(total=math.fsum(a), array_sha256=hashlib.sha256(a).hexdigest())
        report['vectors'][name] = row
        if args.stage == 'h10':
            marking = inp['marking']
            if name in CASES:
                expected = marking['cases'][name]
                pin = expected['indicator_file_sha256']
                row['expected_total'] = expected['total_indicator_Nmm']
                check(counts['interior_faces'] == expected['interior_faces'], 'Interior face mismatch')
            else:
                pin = marking['joint_indicator_file_sha256']
                row['expected_total'] = marking['total_normalized_indicator']
            ref = args.geometry / 'h10-print17-joint-marking-001' / f'{name}-indicator.npy'
            b = np.load(pinned(ref, pin), mmap_mode='r', allow_pickle=False)
            row['archived_npy_sha256'] = pin
            row['comparison'] = parity(a, b)
            ok = ok and math.isclose(row['total'], row['expected_total'], rel_tol=1e-12)
            ok = ok and row['comparison']['outside_tolerance'] == 0
        else:
            path = args.output / f'{name}-indicator.npy'
            with path.open('xb') as f:
                np.save(f, a, allow_pickle=False)
            b = np.load(path, mmap_mode='r', allow_pickle=False)
            check(hashlib.sha256(b).hexdigest() == row['array_sha256'], 'Indicator readback mismatch')
            row['npy_sha256'] = sha(path)
    if args.stage == 'h10':
        report.update(status='complete_H10_native_replay_passed' if ok else 'H10_replay_refused',
                      reference_sha256=MARKING, comparison_rtol=RELATIVE, comparison_atol=ABSOLUTE,
                      total_rtol=1e-12)
    else:
        report.update(status='complete_H11_interior_ranking', verification_sha256=sha(args.verification))
    return report, ok


def sources():
    return {name:sha(HERE / name) for name in ('jumps.py','jumps.cpp','jumps.dylib')}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('h10','h11','tests'))
    parser.add_argument('--comparison', type=Path)
    parser.add_argument('--geometry', type=Path)
    parser.add_argument('--verification', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    start = time.monotonic()
    tests()
    if args.stage == 'tests':
        print('Closed face, boundary exclusion, shear order, zero field and nonmanifold controls passed.')
        sys.exit(0)
    args.output.mkdir(mode=0o700)
    report, passed = replay(args)
    report.update(elapsed_seconds=time.monotonic()-start)
    with (args.output / 'result.json').open('x') as f:
        json.dump(report, f, allow_nan=False, indent=2)
        f.write('\n')
    print(report['status'])
    sys.exit(0 if passed else 1)
