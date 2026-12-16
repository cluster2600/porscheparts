"""Rebuild a verified 993 edge or mixed geometry, prove both oriented boundaries and read its full deck back."""

import hashlib
import json
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
from calculix_compare_nested_p1 import check_nested_connectivity, nesting_controls
from calculix_coordinate_format import format_coordinate


def sha(f):
    with f.open("rb") as h:
        return hashlib.file_digest(h, "sha256").hexdigest()


def save(f, d):
    with f.open("x") as h:
        json.dump(d, h, indent=2, allow_nan=False)
        h.write("\n")


def positions(f):
    offsets = []
    with zipfile.ZipFile(f) as z, f.open("rb") as h:
        for name in ("vertices", "tetrahedra"):
            ref = z.getinfo(name + ".npy")
            assert ref.compress_type == zipfile.ZIP_STORED
            h.seek(ref.header_offset + 26)
            length = sum(struct.unpack("<HH", h.read(4)))
            h.seek(length, 1)
            version = np.lib.format.read_magic(h)
            shape, fortran, dtype = np.lib.format.read_array_header_1_0(h)
            assert (
                version == (1, 0)
                and not fortran
                and dtype == np.dtype("f8" if name == "vertices" else "i8")
            )
            offsets.extend([str(h.tell()), str(shape[0])])
    return offsets


def decimal(value):
    token = repr(float(value))
    return token if len(token) <= 20 else format_coordinate(value)


def run(d, plan, verify, checker, dest, h11=None, level=None):
    mixed = level is not None
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    archive = d / "geometry-h10-selection-004"
    assert (
        sha(archive / "admission.json")
        == "b8dbd04408b06a74b5a898f8ac3abc723d094dddc5b1d9936fe6b7b1da6a5b3c"
    )
    original = json.loads((archive / "admission.json").read_text())
    refs = original["original_and_serialized_frames_complete_checks"]
    if h11 is None:
        src = archive
        count = original["vertices"]
        mesh_pin = original["solver_mesh_sha256"]
        archives = {name: ref["archive_sha256"] for name, ref in refs.items()}
        parent_cells = (
            "1eba4ad07d118d63588f2d793a09972666abc547090279a1a734157f3f6349dc"
        )
        plan_pin = "28d7b1e2c1e9a33ee9371e284b4497e0978a93635a68622ecb55e0a706334ae2"
    elif mixed:
        from mixed import check_map

        src = h11
        target = int(str(level))
        assert target >= 13 and src.name == f"geo{target - 1}"
        ver = json.loads(verify.read_text())
        assert ver["source_assembly_sha256"] == sha(src / "assembly.json")
        assert ver["marking_sha256"] == sha(
            src.parent / f"jumps-h{target - 1}-1/result.json"
        )
        assert ver["protected_untouched"] == 135
        assert all(
            ver["indicators"][name]["fraction"] >= 0.5
            for name in ("gravity", "combined", "joint")
        )
        meta = json.loads((src / "assembly.json").read_text())
        assert meta["status"] == "both_frames_and_complete_deck_verified"
        count = meta["contract"]["vertex_count"]
        mesh_pin = meta["deck"]["mesh_sha256"]
        archives = {name: ref["archive_sha256"] for name, ref in meta["frames"].items()}
        parent_cells = meta["contract"]["connectivity_i8_bytes_sha256"]
        plan_pin = ver["plan_sha256"]
    else:
        src = h11
        base = (
            Path(__file__).resolve().parents[4]
            / "docs/reports/carrier-h11-recovery-20261216/assembly.json"
        )
        assert (
            sha(base)
            == "53921bd69d71fbf5326b1a0b723e68dd811a8e1ff455c969acc2e24d71ed4924"
        )
        meta = json.loads(base.read_text())
        count = meta["contract"]["vertex_count"]
        mesh_pin = meta["deck"]["mesh_sha256"]
        archives = {name: ref["archive_sha256"] for name, ref in meta["frames"].items()}
        parent_cells = meta["contract"]["connectivity_i8_bytes_sha256"]
        plan_pin = "5c2e529a16e24dd57a365d1c6c9e5566cf7dab1cbb98b1459af3887a712c0827"
    assert sha(plan) == plan_pin
    ver = json.loads(verify.read_text())
    assert (
        ver["status"] == "plan_verified_for_assembly"
        and sha(plan) == ver["plan_sha256"]
    )
    dest.mkdir(mode=0o700)
    with np.load(plan) as f:
        p, e, _k, c, points, serialized = [
            f[name]
            for name in (
                "parents",
                "edges",
                "offsets",
                "children",
                "points",
                "serialized_points",
            )
        ]
        if mixed:
            mapping = dict(
                zip(
                    (
                        "parents",
                        "edges",
                        "offsets",
                        "children",
                        "points",
                        "serialized_points",
                    ),
                    (p, e, _k, c, points, serialized),
                )
            )
            mapping.update(faces=f["faces"], appended_parents=f["appended_parents"])
    result = dict(
        plan_sha256=sha(plan),
        verification_sha256=sha(verify),
        assembler_sha256=sha(Path(__file__)),
        checker_sha256=sha(checker),
        frames={},
        mass_limit=None,
        mechanical_solve_executed=False,
    )
    for key, pre, pts in [
        ("original", "", points),
        ("serialized", "serialized-", serialized),
    ]:
        file = src / (pre + "volume.npz")
        boundary = archive / (pre + "source.mesh64")
        assert (
            sha(file) == archives[key]
            and sha(boundary) == refs[key]["source_boundary_sha256"]
        )
        with np.load(file) as data:
            vertices = np.vstack([data["vertices"], pts])
            t = data["tetrahedra"]
        if mixed and not pre:
            assert hashlib.sha256(t).hexdigest() == parent_cells
            fine = np.vstack([t, c[len(p) :]])
            fine[p] = c[: len(p)]
            result["nesting"] = check_map(t, fine, mapping, count)
            print("Mixed map checked", result["nesting"], flush=True)
        elif not pre:
            fine = np.vstack([t, c[1::2]])
            fine[p] = c[::2]
            nesting_controls()
            result["nesting"] = check_nested_connectivity(t, fine, p, e, count)
            print("Map checked", result["nesting"], flush=True)
        else:
            assert hashlib.sha256(t).hexdigest() == parent_cells
        nv, ne = len(vertices), len(fine)
        assert (nv, ne) == (ver["vertices"], ver["cells"])
        path = dest / file.name
        np.savez(path, vertices=vertices, tetrahedra=fine)
        report = dest / (key + "-exact-volume.json")
        subprocess.run(
            [
                str(checker),
                str(path),
                *positions(path),
                "0",
                str(boundary),
                str(report),
            ],
            check=True,
        )
        audit = json.loads(report.read_text())
        assert (
            audit["exact_positive_cells"] == ne
            and audit["cell_components"] == 1
            and audit["unused_vertices"] == 0
            and audit["oriented_boundary_faces"] == 5764688
        )
        result["frames"][key] = dict(
            archive_sha256=sha(path), boundary_sha256=sha(boundary), audit=audit
        )
        print(key, audit, flush=True)
    raw = dest / "mesh.inp"
    with (src / "mesh.inp").open("rb") as old, raw.open("xb") as f:
        assert sha(src / "mesh.inp") == mesh_pin
        for _ in range(count + 1):
            f.write(next(old))
        for j, row in enumerate(serialized, count + 1):
            f.write((str(j) + "," + ",".join(map(decimal, row)) + "\n").encode("ascii"))
        header = next(old)
        assert header.strip() == b"*ELEMENT,TYPE=C3D4,ELSET=BODY"
        f.write(header)
        for j in range(0, ne, 65536):
            f.writelines(
                ("%d,%d,%d,%d,%d\n" % (i, *row)).encode("ascii")
                for i, row in enumerate((fine[j : j + 65536] + 1).tolist(), j + 1)
            )
    contract = dict(
        serialized_vertex_bytes_sha256=hashlib.sha256(vertices).hexdigest(),
        vertex_count=nv,
        element_count=ne,
        connectivity_i8_bytes_sha256=hashlib.sha256(fine).hexdigest(),
        source_volume_sha256_provenance_only=result["frames"]["original"][
            "archive_sha256"
        ],
    )
    deck = dict(
        mesh_sha256=sha(raw),
        mesh_bytes=raw.stat().st_size,
        ordered_connectivity_readback_sha256=contract["connectivity_i8_bytes_sha256"],
    )
    save(dest / "derived-input-contract.json", contract)
    save(dest / "deck-report.json", deck)
    print("Checking complete deck", deck, flush=True)
    decoder = d / "packet019-build/assessment-gravity/decode_mesh.py"
    assert (
        sha(decoder)
        == "89186fe2a64a00015d6cedb91c7b32cace7506978568312ae6d285de5183f74a"
    )
    import runpy

    runpy.run_path(str(decoder))["decode"](raw, dest / "decoded", contract, deck)
    result.update(
        decoder_sha256=sha(decoder), deck=deck, contract=contract, load_decks_sha256={}
    )
    for name, pin in [
        ("gravity", "627d80ca343f230ecd8fd216b45d384236773f91213827b38671bdff3a58c207"),
        (
            "combined",
            "b8fdec95b7c9aa7dcfb9158e462366796f4e2a7ee4cada032095f774e5a7269c",
        ),
    ]:
        f = d / ("packet019-build/carrier/current/" + name + ".inp")
        assert sha(f) == pin
        shutil.copyfile(f, dest / f.name)
        assert sha(dest / f.name) == pin
        result["load_decks_sha256"][name] = pin
    result.update(
        status="both_frames_and_complete_deck_verified",
        free_dofs=3 * (nv - 14064),
        expected_print17_bytes=398 + 89 * (nv + 14064) + 212 * ne,
        convergence_claimed=False,
    )
    if h11 is not None:
        assert nv == ver["graph"]["free_nodes"] + 14064
        for name in ("gravity.rhs", "combined.rhs", "fixed.bin"):
            shutil.copyfile(src / name, dest / name)
            assert sha(dest / name) == sha(src / name)
    save(dest / "assembly.json", result)
    print(result["status"])


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
