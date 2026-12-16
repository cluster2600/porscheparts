"""Check the H12 proposal independently before any assembly."""

import sys
from pathlib import Path
import provenance
from verify_plan import (
    checked,
    check_incidence,
    decimals,
    exact_points,
    quality,
    require,
    sha,
    topology,
    validate_arrays,
)
from h12probe import CASES, NODES, CELLS, LOWER, inputs, pattern
import numpy as np
import json
import math
import time

root, proposal, out = map(Path, sys.argv[1:])
out.mkdir(mode=0o700)
start = time.monotonic()
frames, cells, free, protected, weights, pin = inputs(
    root / "geo1", root / "jumps-h11-1"
)
digest = sha(proposal)
require(
    digest == provenance.reference("h12-verification")["plan_sha256"], "Wrong H12 plan"
)
with np.load(proposal, allow_pickle=False) as f:
    p = {
        k: f[k]
        for k in (
            "edges",
            "offsets",
            "parents",
            "numerators",
            "denominators",
            "points",
            "serialized_points",
            "children",
        )
    }
keys = validate_arrays(p, NODES, CELLS, protected)
parents = p["parents"]
report = dict(
    scope="H11 to H12 local star verification",
    plan_sha256=digest,
    marking_sha256=pin,
    source_assembly_sha256=sha(root / "geo1/assembly.json"),
    verifier_sha256=sha(Path(__file__)),
    stars=len(keys),
    split_parents=len(parents),
    vertices=NODES + len(keys),
    cells=CELLS + len(parents),
    mass_limit=None,
    convergence_claimed=False,
)
data = json.loads(checked(root / "jumps-h11-1/result.json", pin).read_text())
ratios = {}
for case in CASES:
    r = data["vectors"][case]
    a = np.load(
        checked(root / "jumps-h11-1" / (case + "-indicator.npy"), r["npy_sha256"]),
        mmap_mode="r",
    )
    total = math.fsum(a)
    marked = math.fsum(a[parents])
    ratios[case] = dict(
        total=total,
        selected=marked,
        fraction=marked / total,
        half_reached=marked * 2 >= total,
    )
print(ratios, flush=True)
report["indicators"] = ratios
require(all(x["half_reached"] for x in ratios.values()), "insufficient coverage")
report["graph"] = pattern(cells, free, p["edges"], parents, p["offsets"], LOWER)
require(report["graph"]["symmetric_full_scalar_pattern_fits_int32"], "Graph overflow")
topology(cells, NODES, p)
check_incidence(cells, keys, p["offsets"], NODES)
report["max_serialized_decimal_width"] = decimals(p["serialized_points"])
for name, v, x in zip(
    ("original", "serialized"), frames, [p["points"], p["serialized_points"]]
):
    exact_points(v, p["edges"], p["numerators"], p["denominators"], x)
    report[name] = quality(v, x, p["children"])
    print(name, report[name], flush=True)
require(sha(proposal) == digest, "Plan changed")
report.update(
    status="plan_verified_for_assembly",
    protected_untouched=len(protected),
    elapsed_seconds=time.monotonic() - start,
)
provenance.equivalent(
    "h12-verification",
    report,
    source_assembly_sha256=sha(root / "geo1/assembly.json"),
    marking_sha256=pin,
)
with (out / "verification.json").open("x") as h:
    json.dump(report, h, indent=2, allow_nan=False)
