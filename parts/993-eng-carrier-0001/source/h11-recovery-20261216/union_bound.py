"""Exact parent-union bounds for finite mixed carrier refinement inventories.

    python -B union_bound.py WORK NEW_DIR PROBE_DIR [PROBE_DIR ...] --level 14

Every selection covers a subset of the union. Nonnegative indicators make
this an upper bound even if conflicts and mesh budgets are ignored. All face
rows count, including alternatives omitted by each probe's greedy matching.
"""

import argparse
import hashlib
import json
import math
from fractions import Fraction
from pathlib import Path

import numpy as np

from energy_map import PROTECTED, check, checked, save, sha

BLOCK = 1 << 20
SCALE = 1 << 1074


def units(values):
    """Sum finite nonnegative binary64 values exactly in units of 2**-1074."""
    check(
        values.dtype == np.float64
        and values.ndim == 1
        and len(values) <= BLOCK
        and np.isfinite(values).all()
        and (values >= 0).all(),
        "Invalid weights",
    )
    bits = values.view(np.uint64)
    exp = ((bits >> 52) & 2047).astype(np.int32)
    mantissa = (bits & ((1 << 52) - 1)) | ((exp != 0).astype(np.uint64) << 52)
    # Each bin adds at most 2**20 integers smaller than 2**27. All additions
    # are exact in binary64. Shift and merge the bins with Python integers.
    low = np.bincount(exp, weights=mantissa & ((1 << 27) - 1))
    high = np.bincount(exp, weights=mantissa >> 27)
    return sum(
        (int(a) + (int(b) << 27)) << max(i - 1, 0)
        for i, (a, b) in enumerate(zip(low, high, strict=True))
    )


def bound(included, total):
    check(0 <= included <= total and total > 0, "Invalid totals")
    ratio = Fraction(included, total)
    return {
        "exact_fraction": str(ratio),
        "upper": float(ratio),
        "below_half": 2 * included < total,
        "shortfall_to_half": float(Fraction(max(0, total - 2 * included), 2 * SCALE)),
    }


def receipt(folder):
    path = folder / "result.json"
    pin = sha(path)
    return json.loads(checked(path, pin).read_text()), pin


def edge_mask(folder, rec, n):
    mask = np.zeros(n, bool)
    with np.load(checked(folder / "inventory.npz", rec["inventory_sha256"])) as z:
        seeds = z["seeds"]
        check(
            seeds.dtype == np.int32
            and np.array_equal(seeds, np.arange(n, dtype=np.int32)),
            "Incomplete seed roster",
        )
        del seeds
        offsets = z["offsets"]
        check(
            offsets.dtype == np.int64
            and offsets.shape == (rec["eligible_edges"] + 1,)
            and offsets[0] == 0
            and (np.diff(offsets) >= 3).all(),
            "Edge offsets",
        )
        count = offsets[-1]
        del offsets
        ids = z["parents"]
        check(
            ids.shape == (count,)
            and ids.dtype == np.int32
            and (ids >= 0).all()
            and (ids < n).all(),
            "Edge parents",
        )
        mask[ids] = True
    return mask


def face_mask(folders, n, level, pin, inventory):
    mask = np.zeros(n, bool)
    probes = []
    for folder in folders:
        data, digest = receipt(folder)
        check(
            data["level"] == level
            and data["marking_sha256"] == pin
            and data.get("inventory_sha256", inventory) == inventory,
            "Wrong probe source",
        )
        with np.load(checked(folder / "probe.npz", data["probe_sha256"])) as z:
            rows = z["rows"]
            check(
                rows.dtype.kind == "i" and rows.shape == (data["eligible"], 7),
                "Probe layout",
            )
            ids = rows[:, :2]
            check(
                (ids >= 0).all() and (ids < n).all() and (ids[:, 0] != ids[:, 1]).all(),
                "Face parents",
            )
            mask[ids] = True
        probes.append(
            {
                "receipt_sha256": digest,
                "probe_sha256": data["probe_sha256"],
                "rows": len(rows),
            }
        )
    return mask, probes


def run(work, output, probes, level):
    output.mkdir(mode=0o700)
    marking = work / f"jumps-h{level}-1"
    info, pin = receipt(marking)
    n = info["cells"]
    check(
        info["status"] == f"complete_H{level}_interior_ranking"
        and 0 < n < 2**31
        and info["mesh"]["element_count"] == n,
        "Incomplete marking",
    )
    records, masks, results = {}, {}, {}
    for key, domain in (
        ("witness", f"H{level}_full_screened_witnesses"),
        ("continuous", f"complete_H{level}_relaxed_continuous_condition"),
    ):
        folder = work / f"{key}{level}"
        rec, digest = receipt(folder)
        check(
            rec["status"] == f"H{level + 1}_domain_probe_only"
            and rec["domain"] == domain
            and rec["marking_sha256"] == pin
            and rec["union_seed_cells"] == n
            and rec["source_assembly_sha256"] == info["source_assembly_sha256"]
            and rec["protected_sha256"] == PROTECTED,
            "Wrong edge source",
        )
        records[key] = rec
        masks[key] = edge_mask(folder, rec, n)
        results[key] = {
            "receipt_sha256": digest,
            "inventory_sha256": rec["inventory_sha256"],
            "edges": rec["eligible_edges"],
            "edge_parents": int(masks[key].sum()),
            "cases": {},
        }
    witness, continuous = records["witness"], records["continuous"]
    check(
        continuous["witness_sha256"] == witness["inventory_sha256"]
        and continuous["grid_sha256"] == witness["input_inventory_sha256"]
        and not (masks["witness"] & ~masks["continuous"]).any(),
        "Inconsistent inventories",
    )
    faces, sources = face_mask(probes, n, level, pin, continuous["inventory_sha256"])
    for key, mask in masks.items():
        results[key]["union_parents"] = int((mask | faces).sum())
    for case in ("gravity", "combined", "joint"):
        row = info["vectors"][case]
        vector = np.load(
            checked(marking / f"{case}-indicator.npy", row["npy_sha256"]), mmap_mode="r"
        )
        check(
            vector.shape == (n,)
            and vector.dtype == np.float64
            and hashlib.sha256(vector).hexdigest() == row["array_sha256"],
            "Indicator layout or hash",
        )
        total = 0
        edge = dict.fromkeys(masks, 0)
        added = dict.fromkeys(masks, 0)
        for i in range(0, n, BLOCK):
            sl = slice(i, i + BLOCK)
            x = vector[sl]
            total += units(x)
            for key, mask in masks.items():
                edge[key] += units(x[mask[sl]])
                added[key] += units(x[faces[sl] & ~mask[sl]])
        del vector
        check(float(Fraction(total, SCALE)) == row["total"] > 0, "Marking total")
        for key in masks:
            base = bound(edge[key], total)
            check(
                math.isclose(
                    base["upper"],
                    records[key]["full_no_budget_upper"][case],
                    rel_tol=1e-13,
                ),
                "Edge coverage mismatch",
            )
            results[key]["cases"][case] = {
                "edge_only": base,
                "with_probes": bound(edge[key] + added[key], total),
            }
    save(
        output / "result.json",
        {
            "scope": "Finite inventory upper bounds only. Every listed parent receives credit once. No claim about omitted positions, mesh quality or convergence.",
            "arithmetic": "Exact sums of stored binary64 indicators. Fractions and comparisons are exact. Upper and shortfall display values are rounded. Shortfall is in N mm for individual loads and dimensionless for joint.",
            "level": level,
            "cells": n,
            "script_sha256": sha(Path(__file__)),
            "marking_sha256": pin,
            "probes": sources,
            "face_parents": int(faces.sum()),
            **results,
        },
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("probes", nargs="+", type=Path)
    ap.add_argument("--level", required=True, type=int)
    run(**vars(ap.parse_args()))
