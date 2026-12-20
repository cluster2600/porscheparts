"""Prepare only the frozen G04 synthetic controls, in a new private directory."""
import hashlib
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "fp-chain-20261118"
PINS = {
    "conversion-contract.json": "006fdd018990ea5ab0cb78fe69d049d309e29a10b8e63fa44d9f29223078a9a0",
    "conversion-receipt.json": "ddc09712f2fdebddceb117069e4ff3c40e09e8b93d76870e3616da7820513ca7",
    "runtime-readback-20261118.json": "56aa911ea02677bcf7aa2fa15c7f490a22a4d037d3d1ba5788c8135b3e75a9d2",
    "independent_reader.py": "e25592260eeb27d4ed5f4bd5a5f4424c7f3a04b7e9665d033a4f145da0eda81e",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def header(kind, name):
    return f"FoamFile\n{{\nversion 2.0;\nformat ascii;\nclass {kind};\nobject {name};\n}}\n"


def write_mesh(path, points, faces, owner, neighbour):
    mesh = path / "constant/polyMesh"
    mesh.mkdir(parents=True)
    (path / "system").mkdir()
    (path / "system/controlDict").write_text(header("dictionary", "controlDict") +
        "application checkMesh;\nstartFrom startTime;\nstartTime 0;\nstopAt endTime;\n"
        "endTime 0;\ndeltaT 1;\nwriteControl timeStep;\nwriteInterval 1;\n"
        "writeFormat ascii;\nwritePrecision 16;\nrunTimeModifiable false;\n")
    (path / "system/fvSolution").write_text(header("dictionary", "fvSolution"))
    # checkMesh constructs an fvMesh even though no equations are solved.
    (path / "system/fvSchemes").write_text(header("dictionary", "fvSchemes") +
        "ddtSchemes { default none; }\ngradSchemes { default none; }\n"
        "divSchemes { default none; }\nlaplacianSchemes { default none; }\n"
        "interpolationSchemes { default none; }\nsnGradSchemes { default none; }\n")

    def foam_list(kind, name, items):
        content = "\n".join(map(str, items))
        (mesh / name).write_text(header(kind, name) + f"{len(items)}\n(\n{content}\n)\n")

    foam_list("vectorField", "points", ["(" + " ".join(row) + ")" for row in points])
    foam_list("faceList", "faces", [f"{len(f)}(" + " ".join(map(str, f)) + ")" for f in faces])
    foam_list("labelList", "owner", owner)
    foam_list("labelList", "neighbour", neighbour)
    foam_list("polyBoundaryMesh", "boundary", [
        "outside\n{\ntype patch;\n"
        f"nFaces {len(faces)-len(neighbour)};\nstartFace {len(neighbour)};\n}}"
    ])


def prepare(out):
    for name, expected in PINS.items():
        if digest((BASE / name).read_bytes()) != expected:
            raise ValueError(f"Frozen file changed: {name}")
    sys.path.insert(0, str(BASE))
    import independent_reader as reader

    contract, receipt, runtime = [json.loads((BASE / f).read_text()) for f in PINS if f.endswith(".json")]
    # Intercept exact coordinates before conversion. Reformatting S2 doubles loses the S1 input.
    with patch.object(reader, "read_point", lambda xyz: [reader.decimal16(q)[0] for q in xyz]):
        cells, block, _ = reader.build(contract)

    def bits(points):
        return [[reader.native_read(x)["x"].bits() for x in row] for row in points]

    out.mkdir(mode=0o755)
    for (name, points, faces), ref in zip(cells, receipt["references"]["cells"], strict=True):
        if name != ref["id"] or bits(points) != ref["points_bits"]:
            raise ValueError(f"{name} point mismatch")
        write_mesh(out / name, points, faces, [0] * len(faces), [])
    points, faces, owner, neighbour, _ = block
    ref = receipt["references"]["block"]
    if digest("".join(x for row in bits(points) for x in row).encode()) != ref["points_sha256"]:
        raise ValueError("Block point mismatch")
    write_mesh(out / ref["id"], points, faces, owner, neighbour)
    for group in receipt["witnesses"].values():
        for witness in group:
            token = "1" * 128 if witness["id"] == "text-too-long" else witness["S2"]["text"]
            if reader.native_read(token)["branch"] != witness["S2"]["branch"]:
                raise ValueError(witness["id"])
            (out / (witness["id"] + ".dict")).write_text(f"witness {token};\n")

    readable = [w["S2"]["text"] for group in receipt["witnesses"].values()
                for w in group if w["S2"].get("x_bits") is not None]
    if len(readable) != 28:
        raise ValueError("Expected 28 readable scalar witnesses")
    (out / "values").write_text("\n".join(readable + readable[:4]) + "\n")
    platform = runtime["platform_directory"]
    pins = {f"{platform}/bin/{name}": data["pinned"] for name, data in runtime["pinned_executables"].items()}
    pins[f"{platform}/lib/libOpenFOAM.so"] = runtime["libOpenFOAM"]["sha256"]
    pins["usr/lib/openfoam/openfoam2406/etc/controlDict"] = runtime["etc_controlDict_sha256"]
    pins.update({p: data["sha256"] for p, data in runtime["runtime_libraries"].items()})
    (out / "pins").write_text("".join(f"{sha}  /{path}\n" for path, sha in pins.items()))
    (out / "argument").write_text(receipt["thresholds"]["non_orthogonality_cosine"]["argument_bits"] + "\n")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
