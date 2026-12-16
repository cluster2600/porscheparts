"""Independently verify an H11 edge-star plan against the pinned H10 geometry.

Usage: python verify_plan.py SOURCE PLAN.npz NEW_DIRECTORY [--partial]

SOURCE is geometry-h10-selection-004. Each edge fraction runs from the first
endpoint to the second. Children are interleaved per parent, in either order.
An under-covered plan cannot pass. --partial requests the complete diagnostics
even if the marking target already fails. No assembled mesh or solve is implied.
"""
import argparse
from hashlib import file_digest
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys
import time

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'
import numpy as np


INTAKE = '1e33415293b27d48afefc42f207b9755076ef492c1e0525f65ebf078cc4b4669'
NODES, CELLS = 5039930, 20083501
BOUND, LIMIT = 1709804808, 2**31
CASES = ('gravity', 'combined', 'joint')
BLOCK = 65536
PAIRS = tuple(combinations(range(4), 2))
REFERENCE = np.array([[1., .5, .5], [0., np.sqrt(.75), np.sqrt(3.) / 6],
                      [0., 0., np.sqrt(2. / 3)]])
INVERSE_REFERENCE = np.linalg.inv(REFERENCE)


def require(test, reason):
    if not test:
        raise ValueError(reason)


def sha(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def checked(path, pin):
    require(sha(path) == pin, 'Source hash mismatch for ' + path.name)
    return path


def source_data(source):
    receipt = Path(__file__).resolve().parents[4] / 'docs/reports/carrier-h10-native-results-20261107/marking-intake.json'
    refs = json.loads(checked(receipt, INTAKE).read_text())
    pins = refs['source_geometry']
    admission = json.loads(checked(source/'admission.json', pins['geometry_admission_sha256']).read_text())
    quality = json.loads(checked(source/'quality-admission.json', pins['quality_admission_sha256']).read_text())
    population = json.loads(checked(source/'population-verified.json', pins['population_sha256']).read_text())
    protected = np.array(population['cells_at_or_above_1e6'])
    require(len(np.unique(protected)) == len(protected) == quality['exact_energy_cell_count'] == 135,
            'Protected population mismatch')
    require(admission['scalar_pattern_conservative_upper_bound'] == BOUND, 'Wrong H10 pattern bound')
    frames = []
    for name, file in [('original', 'volume.npz'), ('serialized', 'serialized-volume.npz')]:
        ref = admission['original_and_serialized_frames_complete_checks'][name]
        proof = json.loads(checked(source/(name+'-exact-volume.json'), ref['report_sha256']).read_text())
        require(proof['exact_positive_cells'] == CELLS and proof['maximum_interval_volume_upper_mm3'] <= .5,
                'Missing exact parent volume and orientation proof')
        with np.load(checked(source/file, ref['archive_sha256']), allow_pickle=False) as data:
            vertices = data['vertices']
            require(vertices.shape == (NODES, 3) and vertices.dtype == np.float64 and
                    np.isfinite(vertices).all(), 'H10 vertex frame mismatch')
            if not frames:
                require(ref['archive_sha256'] == pins['volume_sha256'], 'Wrong H10 source')
                cells = data['tetrahedra']
                require(cells.shape == (CELLS, 4), 'H10 element count mismatch')
            else:
                require(np.array_equal(data['tetrahedra'], cells), 'H10 frame connectivity changed')
            frames.append(vertices)
    return refs, frames, cells, protected


def coverage(source, marking, parents):
    base = source.parent/'h10-print17-joint-marking-001'
    results = {}
    for name in CASES:
        pin = (marking['joint_indicator_file_sha256'] if name == 'joint' else
               marking['cases'][name]['indicator_file_sha256'])
        vector = np.load(checked(base/(name+'-indicator.npy'), pin), mmap_mode='r', allow_pickle=False)
        require(vector.shape == (CELLS,) and np.isfinite(vector).all() and (vector >= 0).all(),
                'Invalid indicator vector')
        total, covered = math.fsum(vector), math.fsum(vector[parents])
        results[name] = dict(total=total, selected=covered, fraction=covered/total,
                             half_reached=2*covered >= total)
    return results


def validate_arrays(plan, nodes, cells, protected):
    s, p = len(plan['edges']), len(plan['parents'])
    required = dict(edges=(s, 2), offsets=(s+1,), parents=(p,), numerators=(s,),
                    denominators=(s,), points=(s, 3), serialized_points=(s, 3), children=(2*p, 4))
    for name, shape in required.items():
        arr = plan[name]
        expected = np.float64 if name.endswith('points') else np.int64
        require(arr.shape == shape and arr.dtype == expected, 'Wrong shape or type for ' + name)
    require(s > 0 and p > 0, 'Empty plan')
    edges, parents, offsets = plan['edges'], plan['parents'], plan['offsets']
    require(edges.min() >= 0 and edges.max() < nodes and (edges[:, 0] != edges[:, 1]).all(),
            'Invalid edge')
    keys = edges.min(1)*nodes + edges.max(1)
    require(len(np.unique(keys)) == s, 'Repeated edge star')
    require(offsets[0] == 0 and offsets[-1] == p and (offsets >= 0).all() and
            (offsets <= p).all() and (np.diff(offsets) >= 3).all(), 'Invalid star ranges')
    require(parents.min() >= 0 and parents.max() < cells and len(np.unique(parents)) == p,
            'Repeated or out-of-range parent')
    require(not np.isin(protected, parents).any(), 'Protected cell modified')
    n, d = plan['numerators'], plan['denominators']
    require(((n > 0) & (n < d) & (np.gcd(n, d) == 1)).all(), 'Invalid interior fraction')
    return keys


def check_incidence(cells, keys, offsets, nodes):
    """Every declared parent is checked separately. Count hits in all H10 cells.

    The low-bit table is only a negative filter. All surviving keys are compared
    in full before counting, including collisions between selected edges.
    """
    order = keys.argsort()
    sorted_keys = keys[order]
    hits = np.zeros(len(keys), dtype=np.int64)
    mask = (1 << 24) - 1
    present = np.zeros(mask+1, dtype=bool)
    present[keys & mask] = True
    for start in range(0, len(cells), 4*BLOCK):
        t = cells[start:start+4*BLOCK]
        for i, j in PAIRS:
            a, b = t[:, i], t[:, j]
            k = np.minimum(a, b).astype(np.int64)*nodes + np.maximum(a, b)
            k = k[present[k & mask]]
            pos = np.searchsorted(sorted_keys, k).clip(max=len(keys)-1)
            np.add.at(hits, pos[sorted_keys[pos] == k], 1)
    require(np.array_equal(hits, np.diff(offsets)[order]), 'Missing or extra incident cells')


def check_cycles(links, offsets, stars, nodes):
    """Each opposite-edge graph must be a single cycle of length at least three."""
    endpoints = (links + (stars*nodes)[:, None]).ravel()
    ranked = endpoints.argsort()
    paired = endpoints[ranked].reshape(-1, 2)
    require((paired[:, 0] == paired[:, 1]).all() and (np.diff(paired[:, 0]) > 0).all(),
            'Open link or incorrect vertex degree')
    partner = np.empty_like(ranked)
    partner[ranked] = ranked.reshape(-1, 2)[:, ::-1].ravel()
    start = offsets[:-1]*2
    current = start.copy()
    degree = np.diff(offsets)
    active = np.arange(len(start))
    for step in range(1, int(degree.max())+1):
        current[active] = partner[current[active] ^ 1]
        closed = current[active] == start[active]
        require(np.array_equal(closed, degree[active] == step), 'Disconnected or repeated link')
        active = active[~closed]


def topology(cells, nodes, plan):
    """Prove the oriented split by checking each row as an even permutation.

    Each pair replaces opposite endpoints of its parent by the same appended
    node. Thus the internal child face cancels. A complete closed link pairs all
    subdivided original faces, and every remaining cavity face is unchanged.
    """
    parents, edges, offsets = plan['parents'], plan['edges'], plan['offsets']
    stars = np.repeat(np.arange(len(edges)), np.diff(offsets))
    links = np.empty((len(parents), 2), dtype=np.int64)
    for i in range(0, len(parents), BLOCK):
        sl = slice(i, i+BLOCK)
        t = cells[parents[sl]]
        a, b = edges[stars[sl]].T
        ma, mb = t == a[:, None], t == b[:, None]
        require((ma.sum(1) == 1).all() and (mb.sum(1) == 1).all(), 'Parent outside selected star')
        links[sl] = t[~(ma | mb)].reshape(-1, 2)
        child = plan['children'][2*i:2*(i+BLOCK)].reshape(-1, 2, 4)
        first = (child[:, 0] == a[:, None]).any(1)
        replace = np.where(first[:, None], mb, ma)
        changed = np.stack((replace, (ma | mb) & ~replace), axis=1)
        expected = np.where(changed, (stars[sl]+nodes)[:, None, None], t[:, None, :])
        matches = child[:, :, :, None] == expected[:, :, None, :]
        require((matches.sum(2) == 1).all() and (matches.sum(3) == 1).all(), 'Child partition mismatch')
        perm = matches.argmax(3)
        odd = np.zeros(first.shape + (2,), dtype=bool)
        for u, v in PAIRS:
            odd ^= perm[:, :, u] > perm[:, :, v]
        require(not odd.any(), 'Child orientation reversed')
    check_cycles(links, offsets, stars, nodes)


def exact_points(vertices, edges, n, d, points):
    """Compare binary64 dyadics after integer rescaling, with no rounding."""
    require(np.isfinite(points).all(), 'Nonfinite edge point')
    for i in range(0, len(edges), BLOCK):
        sl = slice(i, i+BLOCK)
        endpoints = vertices[edges[sl]]
        for ends, num, den, xyz in zip(endpoints.tolist(), n[sl].tolist(), d[sl].tolist(), points[sl].tolist()):
            for a, b, x in zip(*ends, xyz):
                aa, da = a.as_integer_ratio()
                bb, db = b.as_integer_ratio()
                xx, dx = x.as_integer_ratio()
                scale = max(da, db, dx)
                require((den-num)*aa*(scale//da) + num*bb*(scale//db) == den*xx*(scale//dx),
                        'Inexact point on parent edge')


def decimals(points):
    """A decimal witness for each serialized coordinate under CalculiX F20.0."""
    import struct
    maximum = 0
    for value in points.ravel().tolist():
        token = repr(value)
        if len(token) > 20:
            forms = [format(value, f'.{i}g') for i in range(1, 18)]
            forms.extend(format(value, f'.{i}f') for i in range(25))
            for token in forms:
                if 'e' in token:
                    base, exponent = token.split('e')
                    token = base + 'e' + str(int(exponent))
                if token.startswith('0.') or token.startswith('-0.'):
                    token = token.replace('0.', '.', 1)
                if len(token) <= 20 and struct.pack('d', float(token)) == struct.pack('d', value):
                    break
            else:
                raise ValueError('No bit-exact coordinate fits the 20-character field')
        maximum = max(maximum, len(token))
    return maximum


def quality(vertices, points, children):
    extended = np.vstack((vertices, points))
    maximum = normalized = 0.
    minimum = math.inf
    for i in range(0, len(children), BLOCK):
        xyz = extended[children[i:i+BLOCK]]
        jac = (xyz[:, 1:]-xyz[:, :1]).transpose(0, 2, 1)
        raw = np.linalg.cond(jac)
        regular = np.linalg.cond(jac @ INVERSE_REFERENCE)
        require((raw < 1e6).all() and (regular < 1e6).all(), 'Child condition limit reached')
        maximum = max(maximum, float(raw.max()))
        normalized = max(normalized, float(regular.max()))
        volume = np.linalg.det(jac)/6
        require(((volume > 0) & (volume <= .5)).all(), 'Child orientation or volume refused')
        length2 = sum(((xyz[:, u]-xyz[:, v])**2).sum(axis=1) for u, v in PAIRS)
        minimum = min(minimum, float(np.min(12*(3*volume)**(2/3)/length2)))
    return dict(raw_max=maximum, normalized_max=normalized, minimum_mean_ratio=minimum)


def run(source, file, partial, report):
    refs, frames, cells, protected = source_data(source)
    report['plan_sha256'] = sha(file)
    with np.load(file, allow_pickle=False) as z:
        plan = {k:z[k] for k in ('edges','offsets','parents','numerators','denominators',
                                'points','serialized_points','children')}
    keys = validate_arrays(plan, NODES, CELLS, protected)
    parents = plan['parents']
    pattern = BOUND + 144*len(parents)
    report.update(stars=len(keys), split_parents=len(parents), children=2*len(parents),
                  vertices=NODES+len(keys), cells=CELLS+len(parents), protected_untouched=len(protected),
                  source_volume_sha256=refs['source_geometry']['volume_sha256'],
                  scalar_pattern_upper_bound=pattern, below_int32_limit=pattern < LIMIT,
                  maximum_denominator=int(plan['denominators'].max()),
                  exact_nonmidpoints=int((plan['denominators'] != 2).sum()))
    require(pattern < LIMIT, 'Scalar pattern exceeds int32 capacity')
    ratios = coverage(source, refs['marking'], parents)
    met = all(row['half_reached'] for row in ratios.values())
    report.update(indicators=ratios, coverage_target_met=met)
    if not partial:
        require(met, 'Selection below 50% for at least one complete indicator')
    topology(cells, NODES, plan)
    check_incidence(cells, keys, plan['offsets'], NODES)
    report.update(complete_closed_connected_stars=True, oriented_partition=True)
    report['max_serialized_decimal_width'] = decimals(plan['serialized_points'])
    for label, vertices, points in zip(('original','serialized'), frames,
                                       (plan['points'],plan['serialized_points'])):
        exact_points(vertices, plan['edges'], plan['numerators'], plan['denominators'], points)
        report[label] = quality(vertices, points, plan['children'])
        report[label]['exact_fractional_volume_partition'] = True
    require(sha(file) == report['plan_sha256'], 'Plan changed during verification')
    report['local_geometry_checks_passed'] = True
    require(met, 'Selection below 50% for at least one complete indicator')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('plan', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--partial', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    start = time.monotonic()
    report = dict(status='refused', scope='H10 to H11 local edge-star plan only',
                  complete_mesh_accepted=False, convergence_claimed=False, mass_limit=None,
                  verifier_sha256=sha(Path(__file__)), intake_sha256=INTAKE, numpy=np.__version__)
    try:
        run(args.source, args.plan, args.partial, report)
    except Exception as exc:
        report.update(reason=f'{type(exc).__name__}: {exc}')
    else:
        report['status'] = 'plan_verified_for_assembly'
    report['elapsed_seconds'] = time.monotonic()-start
    with (args.output/'verification.json').open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report['status'] == 'plan_verified_for_assembly' else 2


if __name__ == '__main__':
    sys.exit(main())
