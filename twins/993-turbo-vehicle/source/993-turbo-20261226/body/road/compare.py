"""Period test checks on the original nominal trace. See README.md for sources."""
import csv
import hashlib
from pathlib import Path

out = Path(__file__).resolve().parent
trace = out / "../../gpu993/drive.csv"
if hashlib.sha256(trace.read_bytes()).hexdigest() != "503291850101776ffdd4a0891736a247c3efc6fe5bbbb040f552372fab30cbb5":
    raise ValueError("Expected the original case 3280 drive")
with trace.open(newline="") as f:
    rows = list(csv.DictReader(f))
t = [float(r["time_s"]) for r in rows]
v = [float(r["speed_kmh"])/1.609344 for r in rows]
x = [float(r["distance_m"]) for r in rows]
assert len(t) == 445 and all(t[i]<t[i+1] and x[i]<x[i+1] for i in range(len(t)-1))


def first(xs, ys, target):
    # Speed can fall during a shift. Use only the first rising crossing.
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        if a <= target < b:
            return ys[i] + (target-a)/(b-a)*(ys[i+1]-ys[i]), i
    raise ValueError(f"No rising crossing at {target}")


assert first([0, 3, 1, 4], [0, 3, 4, 7], 2) == (2, 0)
cross = {s: first(v, t, s) for s in range(30, 141, 10)}
# Secondary reporting in Weissach.net. MotorTrend June 1995 is primary.
pairs = [("CD95", 60, 100, 9.4-3.7), ("RT95", 60, 100, 9.9-3.9),
         ("CC96", 60, 100, 9.5-4.1), ("MT95", 60, 100, 9.1-3.7)]
mt = [1.3, 2.1, 2.9, 3.7, 5.0, 6.1, 7.6, 9.1, 11.3, 13.4, 16.2, 21.0]
pairs += [("MT95", 60, 130, mt[-2]-mt[3]), ("MT95", 60, 140, mt[-1]-mt[3])]
pairs += [("MT95", s, s+10, b-a) for s, a, b in zip(range(30, 140, 10), mt, mt[1:])]
assert abs(cross[100][0]-cross[60][0]-5.89939) < .00002
with (out / "intervals.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["test", "from_mph", "to_mph", "test_s", "model_s", "model_minus_test_s",
                "lower_s", "upper_s", "from_gear", "to_gear"])
    for test, low, high, observed in pairs:
        start, i = cross[low]
        stop, j = cross[high]
        delta = stop-start-observed
        lower, upper = t[j]-t[i+1]-observed-.1, t[j+1]-t[i]-observed+.1
        assert lower <= delta <= upper and observed > 0 and stop > start
        w.writerow([test, low, high, f"{observed:.1f}", f"{stop-start:.4f}", f"{delta:.4f}",
                    f"{lower:.4f}", f"{upper:.4f}", rows[i]["gear"], rows[j]["gear"]])

# Align to the published 60 mph event, with no simulated standing start.
window = 66 * .3048
for test, elapsed in (("CD95", 12.3-3.7), ("MT95", 12.1-3.7)):
    start, i = cross[60]
    for finish in (t[i]+elapsed-.1, start+elapsed, t[i+1]+elapsed+.1):
        distance = first(t, x, finish)[0]
        enter = first(x, t, distance-window)[0]
        mph = first(t, v, finish)[0]
        mean_mph = window / (finish-enter) / .44704
        assert 100 < mean_mph < mph < 120
        print(f"{test} +{finish-start:.4f} s  point {mph:.3f} mph  final 66 ft mean {mean_mph:.3f} mph")
