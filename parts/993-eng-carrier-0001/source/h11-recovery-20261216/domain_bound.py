"""Audit the 993 carrier H11 selection checkpoint and bound further marking.

The parent population, protection list and all attempted edges stay fixed.
We deliberately relax geometric and quality constraints, overlapping stars
and the requirement to select a complete star when charging the cell budget.
Every feasible extension is contained in the counted population. Exceeding
50% in this upper bound does not establish a feasible selection.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import resource
import sys
import threading
import time

for key in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS',
            'VECLIB_MAXIMUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
import psutil

CHECKPOINT = '55a53b39858c599c873c44572be755cd3f289097868538a0a958e2057a6c984b'
INTAKE = '1e33415293b27d48afefc42f207b9755076ef492c1e0525f65ebf078cc4b4669'
CASES = ('gravity', 'combined')
PAIRS = ((0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3))
LIMIT = 11 * 2**30


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def guard():
    process = psutil.Process()
    while True:
        if process.memory_info().rss > LIMIT:
            os._exit(137)
        time.sleep(0.1)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verified(path, pin):
    check(sha(path) == pin, 'SHA-256 mismatch for ' + path.name)
    return path


def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a)).hexdigest()


def read_input(root, receipt):
    intake = json.loads(verified(receipt, INTAKE).read_text())
    g = root / 'geometry-h10-selection-004'
    src = intake['source_geometry']
    for name, field in [('admission', 'geometry_admission'), ('quality-admission', 'quality_admission'),
                        ('population-verified', 'population')]:
        verified(g / (name + '.json'), src[field + '_sha256'])
    geometry = json.loads((g / 'admission.json').read_text())
    protected = np.array(json.loads((g / 'population-verified.json').read_text())['cells_at_or_above_1e6'])
    check(len(np.unique(protected)) == len(protected) == src['protected_cells'], 'Protection count')
    check(protected.min() >= 0 and protected.max() < src['cells'], 'Protection range')
    check(geometry['volume_sha256'] == src['volume_sha256'], 'Volume identity')
    with np.load(verified(g / 'volume.npz', src['volume_sha256']), allow_pickle=False) as archive:
        tets = archive['tetrahedra']
        check(archive['vertices'].shape == (src['vertices'], 3), 'Vertex count')
    check(tets.shape == (src['cells'], 4) and tets.dtype == '<i8', 'Tet shape')
    check(tets.min() == 0 and tets.max() + 1 == src['vertices'], 'Node ID bounds')
    mark = intake['marking']
    vectors = {}
    for key in (*CASES, 'joint'):
        path = root / 'h10-print17-joint-marking-001' / (key + '-indicator.npy')
        pins = mark['cases'][key] if key != 'joint' else mark
        name = 'indicator_' if key != 'joint' else 'joint_indicator_'
        v = np.load(verified(path, pins[name + 'file_sha256']), mmap_mode='r', allow_pickle=False)
        check(v.shape == (len(tets),) and v.dtype == '<f8', 'Bad indicator vector')
        check(digest(v) == pins[name + 'array_sha256'], 'Bad vector identity')
        check(np.isfinite(v).all() and v.min() >= 0 and v.max() > 0, 'Invalid weights')
        vectors[key] = v
    return intake, geometry, tets, protected, vectors


def domain(vectors, tets, n, screen):
    count = screen['seeds_per_load']
    pool = np.union1d(*(np.argsort(vectors[k])[::-1][:count] for k in CASES))
    check(digest(pool) == screen['shared_seed_pool_array_sha256'], 'Seed pool mismatch')
    orders = {k: digest(pool[np.argsort(vectors[k][pool])[::-1]]) for k in CASES}
    check(orders == screen['orders_sha256'], 'Case order mismatch')
    keys = unique_keys(tets[pool], n)
    check(digest(keys) == screen['candidate_edge_keys_array_sha256'], 'Candidate edge mismatch')
    return pool, keys


def unique_keys(cells, n):
    rows = np.sort(cells, axis=1)
    return np.unique(np.concatenate([rows[:, i] * n + rows[:, j] for i, j in PAIRS]))


def read_checkpoint(root, intake, pool, keys, tets, n):
    folder = root / 'geometry-h11-selection-004/checkpoints'
    obj = json.loads(verified(folder / 'selection-000020.json', CHECKPOINT).read_bytes())
    ctx, state = obj['context'], obj['state']
    check(obj['schema'] == 2 and ctx['numpy_version'] == np.__version__, 'Checkpoint runtime')
    check(ctx['source_volume_sha256'] == intake['source_geometry']['volume_sha256'], 'Wrong volume')
    check(ctx['source_gate_sha256'] == intake['source_sha256'][
        'work/carrier-h11-source-admission-001/admission.json'], 'Wrong source admission')
    check(ctx['orders_sha256'] == intake['initial_domain_screen']['orders_sha256'], 'Wrong orders')
    check(ctx['target_per_case'] == .5 and ctx['shared_union_seed_pool'], 'Wrong selection criteria')
    attempted = np.asarray(state['attempted'], dtype=np.int64)
    check(np.all(np.diff(attempted) > 0) and np.isin(attempted, keys).all(), 'Invalid attempted edges')
    seen = np.asarray(obj['cursor']['seen'], dtype=np.int64)
    check(np.all(np.diff(seen) > 0) and np.isin(seen, pool).all(), 'Invalid seed history')
    stars = state['selected']
    parents = np.fromiter((p for s in stars for p in s['source_cell_indices']), dtype=np.int64)
    check(0 <= parents.min() and parents.max() < len(tets), 'Parent indices')
    selected = np.zeros(len(tets), bool)
    selected[parents] = True
    check(int(selected.sum()) == len(parents), 'Repeated parent cell')
    edges = np.sort(np.asarray([s['edge'] for s in stars]), axis=1)
    edge_keys = edges[:, 0] * n + edges[:, 1]
    check(len(np.unique(edge_keys)) == len(edges) and np.isin(edge_keys, keys).all(), 'Star IDs')
    check(not np.isin(edge_keys, attempted).any(), 'Rejected and selected edges overlap')
    expanded = np.repeat(edges, [len(s['source_cell_indices']) for s in stars], axis=0)
    for i in (0, 1):
        check((tets[parents] == expanded[:, i, None]).any(axis=1).all(), 'Parent not on selected edge')
    header = dict(selected_stars=len(stars), distinct_parents=len(parents), attempted_edges=len(attempted),
                  seen_seeds=len(seen), positions=obj['cursor']['positions'])
    return selected, attempted, edge_keys, seen, header


def incidence(tets, n, blocked, attempted, keys, chosen, seen, pool):
    # 0 = eligible outside the old domain, 1 = forbidden, 2 = eligible inside,
    # 3 = already selected. A sentinel at n*n is above every valid edge key.
    forbidden = np.union1d(unique_keys(tets[blocked], n), attempted)
    available = np.setdiff1d(keys, forbidden, assume_unique=True)
    unseen = np.zeros(len(tets), bool)
    unseen[pool] = True
    unseen[seen] = False
    unseen[blocked] = False
    reachable = np.intersect1d(available, unique_keys(tets[unseen], n), assume_unique=True)
    check(np.array_equal(available, reachable), 'Unseen and all-edge pools differ')
    index = np.append(np.union1d(forbidden, available), n*n)
    code = np.zeros(len(index), np.uint8)
    code[np.searchsorted(index, forbidden)] = 1
    code[np.searchsorted(index, available)] = 2
    code[np.searchsorted(index, chosen)] = 3
    touched = np.zeros(len(tets), np.uint8)
    for begin in range(0, len(tets), 250000):
        end = min(begin + 250000, len(tets))
        rows = np.sort(tets[begin:end], axis=1)
        for i, j in PAIRS:
            pair = rows[:, i]*n + rows[:, j]
            ix = np.searchsorted(index, pair)
            kind = np.where(index[ix] == pair, code[ix], 0)
            touched[begin:end] |= np.left_shift(np.uint8(1), kind)
    same, all_cells, previous = touched & 4 != 0, touched & 5 != 0, touched & 8 != 0
    check(not np.any(all_cells & blocked), 'Disjointness failure')
    counts = dict(unseen_unblocked_seeds=int(unseen.sum()), available_edges_inside_pool=len(available),
                  all_unattempted_edges_inside_pool=len(keys)-len(attempted)-len(chosen),
                  same_pool_and_unseen_edge_sets_equal=True, available_edge_keys_sha256=digest(available))
    return same, all_cells, previous, counts


def upper_bounds(vectors, selected, same, all_cells, budget):
    result = {}
    for name, v in vectors.items():
        total = math.fsum(v)
        covered = math.fsum(v[selected])
        row = dict(total=total, selected=covered, fraction=covered/total)
        for key, mask in [('same_pool', same), ('any_seed', all_cells)]:
            values = v[mask]
            if len(values) > budget:
                values.partition(len(values) - budget)
                values = values[-budget:]
            # fsum on binary64 positives plus outward rounding for addition and division.
            upper = math.nextafter(covered, math.inf) + math.nextafter(math.fsum(values), math.inf)
            upper = math.nextafter(upper, math.inf) / math.nextafter(total, 0.)
            row[key + '_fraction_upper'] = math.nextafter(upper, math.inf)
        result[name] = row
    return result


def joint_necessity(vectors, selected, any_cells, budget, bounds):
    """Both cases must each exceed half, so every convex mixture must as well.

    Upper-round the individual normalized weights before taking the largest
    allowed number, without assuming either condition holds in isolation.
    """
    def up(x):
        return np.nextafter(x, np.inf)

    weights = [up(vectors[k][any_cells] / math.nextafter(bounds[k]['total'], 0.)) for k in CASES]
    prefix = [up(up(bounds[k]['selected']) / math.nextafter(bounds[k]['total'], 0.)) for k in CASES]
    result = {}
    for gravity in (.5, .75, .875, .9375, .96875, .984375, .9921875):
        combined = 1. - gravity
        values = up(up(gravity * weights[0]) + up(combined * weights[1]))
        covered = up(up(gravity * prefix[0]) + up(combined * prefix[1]))
        if len(values) > budget:
            values.partition(len(values) - budget)
            values = values[-budget:]
        result[str(gravity)] = float(up(covered + up(math.fsum(values))))
    return result


def run(root, receipt):
    start = time.monotonic()
    intake, geometry, tets, protected, vectors = read_input(root, receipt)
    n = geometry['vertices']
    screen = intake['initial_domain_screen']
    pool, keys = domain(vectors, tets, n, screen)
    selected, attempted, chosen, seen, header = read_checkpoint(root, intake, pool, keys, tets, n)
    check(not selected[protected].any(), 'Protected parent')
    blocked = selected.copy()
    blocked[protected] = True
    cap = (2**31 - 1 - geometry['scalar_pattern_conservative_upper_bound']) // 144
    budget = cap - header['distinct_parents']
    check(budget > 0, 'Int32 budget exhausted')
    print('Verified H10 inputs, order hashes, seed set and H11 checkpoint.', flush=True)
    same, all_cells, previous, counts = incidence(tets, n, blocked, attempted, keys, chosen, seen, pool)
    check(np.array_equal(previous, selected), 'Incomplete selected edge star')
    result = upper_bounds(vectors, selected, same, all_cells, budget)
    mixtures = joint_necessity(vectors, selected, all_cells, budget, result)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform != 'darwin':
        peak *= 1024
    check(peak < LIMIT, 'RSS guard')
    return dict(schema=1, part_id='993-ENG-CARRIER-0001', study='H10 to H11 selection reachability',
                intake_sha256=INTAKE, checkpoint_sha256=CHECKPOINT, script_sha256=sha(Path(__file__)),
                numpy=np.__version__, source_geometry=intake['source_geometry'],
                orders_sha256=screen['orders_sha256'], seeds=len(pool), seed_array_sha256=digest(pool),
                candidate_edges=len(keys), edge_array_sha256=digest(keys),
                selected_prefix=header, protected_parents_touched=0, complete_selected_incidence=True,
                parent_cap=cap, remaining_parent_budget=budget, extension=counts,
                same_pool_additional_parents=int(same.sum()), any_seed_additional_parents=int(all_cells.sum()),
                indicators=result, target_per_case_and_joint=.5,
                same_pool_impossible=any(r['same_pool_fraction_upper'] < .5 for r in result.values()),
                any_seed_mixture_bounds_by_gravity_weight=mixtures,
                any_seed_impossible=(min(mixtures.values()) < .5 or
                                     any(r['any_seed_fraction_upper'] < .5 for r in result.values())),
                scope='Fixed selected prefix and attempted exclusions. Separate optimistic cell bounds '
                      'per vector. No new geometry, converged field or feasible packing implied.',
                elapsed_seconds=time.monotonic()-start, peak_rss_bytes=peak)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--intake', type=Path, default=Path(
        'docs/reports/carrier-h10-native-results-20261107/marking-intake.json'))
    args = parser.parse_args()
    check(not args.output.exists(), 'Choose a new output')
    threading.Thread(target=guard, daemon=True).start()
    report = run(args.data, args.intake)
    with args.output.open('x') as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write('\n')
    print(report['indicators'])
