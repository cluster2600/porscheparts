"""Bound gravity coverage with independent free credit for possible faces."""

import argparse
import json
import math
from pathlib import Path

import numpy as np

from h12probe import PROTECTED, SOURCES, checked, require, sha
from leveldual import UNITS, certify, compile_native, controls, load, suggest


def allocate(weights, restricted):
    """Only cells that have no face option need to compete for edge stars."""
    require(restricted.dtype == bool and restricted.shape == weights.shape, "Bad mask")
    return np.where(restricted, weights, 0.0)


def combine(ceiling, mass, certificate):
    # Same normalized binary64 weights as leveldual. Allow > 32 ulps for
    # the subtraction and the rounded total of the edge-dependent subset.
    paid = certificate["upper_units"] / UNITS
    free = max(0.0, ceiling - mass + 1e-12)
    upper = min(ceiling, free + paid + 1e-12)
    return dict(
        incoming_upper=ceiling,
        restricted_mass=mass,
        remaining_credit=free,
        restricted_upper=paid,
        optimistic_upper=upper,
        below_half=upper < 0.5,
    )


def record(folder):
    path = folder / "result.json"
    digest = sha(path)
    return json.loads(checked(path, digest).read_text()), digest


def run(a):
    w = a.work
    source = w / f"jumps-h{a.level}-1"
    domain = w / f"continuous{a.level}"
    data, digest = record(a.screen)
    previous, before = record(a.condition)
    sample, all_faces = record(a.faces)
    weights, parents, offsets, pins = load(source, domain, 1.0, a.level)
    require(
        data["status"] == "edge_parents_face_screen_only"
        and previous["status"]
        == "mixed_numerical_upper_with_exact_condition_exclusions"
        and sample["domain_sha256"] == pins["domain_sha256"]
        and previous["bound_sha256"] == all_faces
        and data["inventory_sha256"] == pins["inventory_sha256"]
        and all(
            r["level"] == a.level
            and r["marking_sha256"] == pins["marking_sha256"]
            and r["protected_sha256"] == PROTECTED
            for r in (data, sample, previous)
        ),
        "Inconsistent marking or domain",
    )
    with np.load(checked(a.screen / "sample.npz", data["sample_sha256"])) as z:
        seeds, status = z["seeds"], z["status"]
    require(
        seeds.dtype == np.int32
        and seeds.shape == (data["tested"],)
        and len(np.unique(seeds)) == len(seeds)
        and seeds.min() >= 0
        and seeds.max() < len(weights)
        and status.shape == (len(seeds), 4)
        and status.dtype == np.int8
        and np.isin(status, [-8, -7, -6, -5, -4, -3, -2, -1, 1, 2]).all(),
        "Invalid screened cases",
    )
    restricted = np.zeros(len(weights), bool)
    restricted[seeds[(status < 0).all(1)]] = True
    holder = np.zeros(len(weights), bool)
    holder[parents] = True
    with np.load(checked(a.faces / "sample.npz", sample["sample_sha256"])) as z:
        require(not holder[z["seeds"]].any(), "Free set overlaps edge inventory")
    require(
        holder[seeds].all() and restricted.sum() == data["without_face"], "Wrong roster"
    )
    mass = math.fsum(weights[restricted])
    require(abs(mass - data["gravity_without_face"]) < 1e-12, "Bad subset mass")
    del holder, status, seeds
    weights = allocate(weights, restricted)
    del restricted
    if a.verify:
        path = a.verify
        prices = np.load(path, allow_pickle=False)
        tests = None
    else:
        fn = compile_native(a.output)
        tests = controls(fn)
        x, _, choice = suggest(fn, weights, parents, offsets, a.iterations, 0.0)
        del choice
        prices = np.ceil(x * UNITS).astype(np.int64)
        del x
        path = a.output / "prices.npy"
        with path.open("xb") as stream:
            np.save(stream, prices, allow_pickle=False)
    certificate = certify(weights, parents, offsets, prices)
    result = {
        **pins,
        "scope": "Numerical upper on the gravity indicator for disjoint edge and interior face stars only. Parents with unresolved faces and unscreened edge parents get free credit. Edge conflicts are enforced on the complete edge superset. No mesh or solve admission.",
        "condition_sha256": before,
        "all_faces_sha256": all_faces,
        "screen_sha256": digest,
        "prices_sha256": sha(path),
        "iterations": a.iterations if not a.verify else None,
        "verified_saved_prices": bool(a.verify),
        "sources": {
            name: sha(SOURCES / name)
            for name in [
                "mixed_ceiling.py",
                "pricebound.cpp",
                "leveldual.py",
                "h12probe.py",
            ]
        },
        "controls": tests,
        "restricted_parents": data["without_face"],
        "certificate": certificate,
        "gravity": combine(
            previous["coverage"]["gravity"]["optimistic_upper"], mass, certificate
        ),
    }
    with (a.output / "result.json").open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(result["gravity"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "faces", "condition", "screen", "output"):
        p.add_argument(name, type=Path)
    p.add_argument("--level", type=int, required=True)
    p.add_argument("--iterations", type=int, default=150)
    p.add_argument("--verify", type=Path)
    args = p.parse_args()
    require(1 <= args.iterations <= 2000, "Iteration count")
    args.output.mkdir(mode=0o700)
    run(args)
