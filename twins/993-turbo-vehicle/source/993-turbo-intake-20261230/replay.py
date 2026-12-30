"""Mac CPU replay of the archived nominal RTX 4080 drive (pull.cu, mode 0)."""
import csv
import json
import math
from bisect import bisect_right
from collections import namedtuple
from hashlib import sha256
from itertools import islice, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
GPU = HERE.parent / '993-turbo-20261226' / 'gpu993'
OUT = HERE / 'drive_compare.csv'
Point = namedtuple('Point', 'gear rpm speed_kmh time_s distance_m')


def _drive(p, case, torque):
    """Yield the same RPM bins and open-clutch samples as the original trace."""
    circ = case['circ_m']
    mass = case['mass_kg'] * (1 + case['rot_fraction'])
    weight = case['mass_kg'] * p['gravity']
    drag = .5 * p['air_density_kg_m3'] * case['CdA_m2']
    roll = weight * case['Crr']
    grip = weight * case['mu']
    ratios = p['gear_ratios_including_final']
    step, sub = p['bin_rpm'], p['levels'][-1]
    t = x = 0.
    v = p['start_rpm'] * circ / (60 * ratios[0])
    for gear, ratio in enumerate(ratios, 1):
        k = circ / (60 * ratio)
        a = p['start_rpm'] if gear == 1 else v / k
        stop = p['shift_rpm'] if gear < len(ratios) else p['cutoff_kmh'] / 3.6 / k
        if not p['rpm'][0] <= a < stop <= p['rpm'][-1]:
            raise ValueError(f'Gear {gear} exceeds the baseline torque curve')
        yield Point(gear, a, v * 3.6, t, x)
        while a < stop:
            b = min((int(a / step) + 1) * step, stop)
            dn = (b - a) / sub
            for i in range(sub):
                rpm = a + (i + .5) * dn
                v = k * rpm
                force = float(torque(rpm)) * math.tau * ratio * case['efficiency'] / circ
                acc = (min(force, grip) - drag * v * v - roll) / mass
                if not math.isfinite(force) or not acc > 0:
                    raise ValueError(f'Invalid or insufficient torque in gear {gear} at {rpm:g} rpm')
                dt = k * dn / acc
                t += dt
                x += v * dt
            a, v = b, k * b
            yield Point(gear, a, v * 3.6, t, x)

        if gear == len(ratios):
            break
        dt = p['shift_s'] / (10 * sub)
        for tick in range(10):
            for _ in range(sub):
                mid = v - .5 * dt * (drag * v * v + roll) / mass
                x += mid * dt
                v -= dt * (drag * mid * mid + roll) / mass
                t += dt
            if tick < 9:
                yield Point(0, 0, v * 3.6, t, x)


def compare(torque):
    """Compare scalar torque(rpm) in N·m. Cumulative values include earlier shifts."""
    p = json.loads((GPU / 'inputs.json').read_bytes())
    profile = json.loads((GPU.parent / 'job/profile.json').read_bytes())
    box = profile['transmission']
    ring, pinion = box['rear_final']
    ratios = [a / b * ring / pinion for a, b in box['teeth_forward']]
    if profile['id'] != p['profile'] or ratios != p['gear_ratios_including_final']:
        raise ValueError('Archived inputs and vehicle profile disagree')
    nominal = next(islice(product(*p['grid'].values()), p['nominal_index'], None))
    case = dict(zip(p['grid'], nominal))
    nodes, values = p['rpm'], p['curves_Nm'][case['curve']]

    def original(rpm):
        j = bisect_right(nodes, rpm) - 1
        f = (rpm - nodes[j]) / (nodes[j + 1] - nodes[j])
        return values[j] + f * (values[j + 1] - values[j])

    trace = (GPU / 'drive.csv').read_bytes()
    if sha256(trace).hexdigest() != '503291850101776ffdd4a0891736a247c3efc6fe5bbbb040f552372fab30cbb5':
        raise ValueError('Review changed GPU trace')
    old = [Point(*(float(row[k] or 0) for k in Point._fields))
           for row in csv.DictReader(trace.decode().splitlines())]
    for line, (gpu, cpu) in enumerate(zip(old, _drive(p, case, original), strict=True), 2):
        if not all(abs(a - b) < 1e-8 for a, b in zip(gpu, cpu)):
            raise ValueError(f'CPU replay diverges from drive.csv at line {line}')

    new = list(_drive(p, case, torque))
    rows = []
    for gear in range(1, len(ratios) + 1):
        first, *_, last = [i for i, sample in enumerate(old) if sample.gear == gear]
        a, b = old[first], old[last]
        c, d = new[first], new[last]
        rows.append(dict(gear=gear, entry_rpm=a.rpm, exit_rpm=b.rpm,
                         entry_kmh=a.speed_kmh, exit_kmh=b.speed_kmh,
                         old_s=b.time_s, new_s=d.time_s, delta_s=d.time_s - b.time_s,
                         old_m=b.distance_m, new_m=d.distance_m, delta_m=d.distance_m - b.distance_m,
                         old_pull_s=b.time_s - a.time_s, new_pull_s=d.time_s - c.time_s,
                         old_pull_m=b.distance_m - a.distance_m, new_pull_m=d.distance_m - c.distance_m))
    with OUT.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    return rows
