"""Bind both complete H11 load vectors to the archived H10 input decks."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

if not __debug__:
    raise RuntimeError("Run with Python assertions enabled")
root = Path(sys.argv[1])
d = Path(sys.argv[2])
q = json.loads((d / "assembly.json").read_text())
assert q["status"] == "both_frames_and_complete_deck_verified"
assert (
    q["deck"]["mesh_sha256"]
    == "09ae6b13de3940d7bcdc2436cdd501b9714848b5e98f49d7c33ce09dcff350f3"
)
for key, pin in [
    ("vertices", "cbc7b9951e77ff7c48be4ce4140ebe0f572f014246d013e3e8c756a91ad5c625"),
    ("cells", "8587f1e6b36214b105582a3d296f336397389d855010eb6c6b95403b068acd2e"),
]:
    data = np.load(d / "decoded" / (key + ".npy"), mmap_mode="r", allow_pickle=False)
    assert (
        data.offset == 128
        and data.flags.c_contiguous
        and hashlib.sha256(data).hexdigest() == pin
    )
groups = root / "packet019-build/assessment-gravity/groups.npz"
assert (
    hashlib.sha256(groups.read_bytes()).hexdigest()
    == "d52a0054401c0f5b0c2fb6217956f13e9d9d83d8a1f84da62f8f4a9758602e16"
)
with (d / "fixed.bin").open("xb") as file:
    np.load(groups)["fixed"].astype("<i4").tofile(file)
for case in ["gravity", "combined"]:
    f = d / (case + ".inp")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == q["load_decks_sha256"][case]
    fixed = []
    loads = []
    elastic = []
    bc = []
    for line in f.read_text().splitlines():
        if line.startswith("**"):
            continue
        if line.startswith("*"):
            mode = line
            continue
        a = line.split(",")
        if mode == "*NSET,NSET=FIXED":
            fixed.extend(int(x) - 1 for x in a)
        if mode == "*CLOAD":
            loads.append((int(a[0]) - 1, int(a[1]) - 1, float(a[2])))
        if mode == "*ELASTIC":
            elastic = list(map(float, a))
        if mode == "*BOUNDARY":
            bc.append(a)
    assert (
        elastic == [107000, 0.31]
        and bc == [["FIXED", "1", "3"]]
        and len(fixed) == 14064
    )
    assert np.array_equal(np.fromfile(d / "fixed.bin", "i4"), fixed)
    arr = np.load(
        root
        / "packet019-build"
        / ("assessment-" + case)
        / (case + "-serialized-loads.npz")
    )
    ids = arr["node_indices"]
    force = arr["force_N"]
    assert not np.intersect1d(ids, fixed).size
    vv = np.zeros_like(force)
    for i, j, x in loads:
        b = np.searchsorted(ids, i)
        assert ids[b] == i
        vv[b, j] += x
    assert np.array_equal(vv, force)
    with (d / (case + ".rhs")).open("x") as file:
        for i, j, x in loads:
            print(i, j, repr(x), file=file)
    print(case, len(loads), vv.sum(0))
