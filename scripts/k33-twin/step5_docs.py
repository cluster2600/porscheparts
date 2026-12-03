#!/usr/bin/env python3
"""Step 5: K33 record register (issue #750).

Hashes every committed record of the K33 voxel-reconstruction chain under
docs/k33-digital-twin/ and writes docs/k33-digital-twin/register.json: one
entry per record with its SHA-256, the step and issue that produced it, what
it says and what it does not say. It also lists the private outputs (scan
derivatives and meshes, never committed) by the digests the records give them.

Nothing here is validated, fitted or released. The prose that the first
version of this step generated (claims and limits, rerun manifest) now lives,
corrected, in docs/k33-digital-twin/README.md; the register is deliberately not
under an evidence/ directory, which this repository pins.

Usage:
    python3 scripts/k33-twin/step5_docs.py           # write register.json
    python3 scripts/k33-twin/step5_docs.py --check   # exit 1 if it is stale

Needs only the Python standard library and the committed records.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOCS_TWIN = REPO / "docs" / "k33-digital-twin"
REGISTER = DOCS_TWIN / "register.json"
SCAN_SHA256 = "6b6a16846bf1028269c4e808159896fa66994eb1c1de0fcd78fb7bd73907a1c1"

# (path under docs/k33-digital-twin, step, issue, kind, says, does not say)
RECORDS = (
    ("provenance/scan-provenance.json", "0", 744, "provenance",
     "scan identity (SHA-256, size), instrument and licence; 0.25 mm is point spacing",
     "accuracy, scale or calibration of the scan"),
    ("provenance/intake-record.json", "0", 744, "provenance",
     "rigid PCA pose normalization round-trips within 7.2e-14 source units; no face removed",
     "registration to any datum; units (scale_verified is false)"),
    ("frames/frame.json", "1", 745, "frame",
     "plane, ring and rod fits with residuals, on the pose-normalized scan",
     "turbocharger datums (names come from a cylinder-head template); the frame of the "
     "later records, which applied it to the raw scan (README, review finding 1)"),
    ("occupancy/occupancy-grid.json", "1b", 746, "occupancy",
     "grid origin, pitch and shape; Open3D signed distance on the open scan",
     "a winding-number field as #746 prescribed"),
    ("occupancy/occupancy-summary.json", "1b", 746, "occupancy",
     "voxel counts: 3.23 L negative-signed, 0.25 L within 0.5 mm of the scan",
     "an occluded volume: the 'ambiguous' count is a shell around the scan (finding 5)"),
    ("reference-surface/t1-surface-summary.json", "2", 747, "surface",
     "T1 triangles, volume, genus, watertightness; written by the agent after the run was killed",
     "a surface on the scan: T1 lies 0.14 to 0.51 mm inside it (finding 2)"),
    ("cad-body/cad-body-summary.json", "3", 748, "surface",
     "T1 re-exported; 31.0 % of its area within 0.5 mm of the scan (unsigned)",
     "a CAD body (no fit, section, union or STEP); 'inferred' is not 'occluded' (finding 4)"),
    ("cad-body/hypotheses.json", "3", 748, "hypothesis",
     "H01 and H03 as the run wrote them",
     "real gaps: H01 is the shell above, H03 an artefact of the frame (findings 1 and 5)"),
    ("scorecard/scorecard-k33.json", "4", 749, "scorecard",
     "89.6 % of scan area within 0.5 mm and 98.9 % within 1 mm of T1, a surface built "
     "from the same scan",
     "part accuracy; its twin-to-scan shares are sign counts, not distances (finding 3)"),
    ("review/review-distances-20261203.json", "review", None, "review",
     "unsigned re-measurement of T1 against the scan, both directions; the frame poses",
     "accuracy of T1 or of the scan: it compares T1 with its own source"),
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(rel: str) -> dict:
    return json.loads((DOCS_TWIN / rel).read_text())


def build() -> dict:
    entries = []
    for rel, step, issue, kind, says, not_says in RECORDS:
        path = DOCS_TWIN / rel
        if not path.is_file():
            raise SystemExit(f"missing record: {path.relative_to(REPO)}")
        entries.append({
            "path": str(path.relative_to(REPO)),
            "sha256": sha256_file(path),
            "step": step,
            "issue": issue,
            "kind": kind,
            "says": says,
            "does_not_say": not_says,
        })
    intake = load("provenance/intake-record.json")
    scorecard = load("scorecard/scorecard-k33.json")
    if intake["sha256"] != SCAN_SHA256 or scorecard["scan_sha256"] != SCAN_SHA256:
        raise SystemExit("a record names a different scan")
    private = [
        {"path": intake["scan_path"], "sha256": intake["sha256"],
         "recorded_in": "provenance/intake-record.json"},
        {"path": intake["normalized_obj"], "sha256": intake["normalized_obj_sha256"],
         "recorded_in": "provenance/intake-record.json"},
        {"path": "work/k33-twin/private/t1-reference-surface.ply",
         "sha256": scorecard["twin_surface_sha256"],
         "recorded_in": "scorecard/scorecard-k33.json"},
        {"path": "work/k33-twin/private/cad-body.stl",
         "sha256": scorecard["cad_body_sha256"],
         "recorded_in": "scorecard/scorecard-k33.json"},
    ]
    return {
        "schema": "k33-record-register/2",
        "chain": "K33 voxel reconstruction, issues #744 to #750, run 2026-11-24",
        "readme": "docs/k33-digital-twin/README.md",
        "scan_sha256": SCAN_SHA256,
        "records": entries,
        "private_outputs_not_committed": private,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if register.json is stale")
    args = ap.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    if args.check:
        current = REGISTER.read_text() if REGISTER.is_file() else ""
        if current != text:
            print(f"stale: {REGISTER.relative_to(REPO)}; run without --check", file=sys.stderr)
            return 1
        print(f"up to date: {REGISTER.relative_to(REPO)}")
        return 0
    REGISTER.write_text(text)
    print(f"written: {REGISTER.relative_to(REPO)} ({len(RECORDS)} records)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
