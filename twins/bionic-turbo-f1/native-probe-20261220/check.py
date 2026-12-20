"""Compare a private console log or the published observations with frozen G04 controls."""
import base64
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "fp-chain-20261118"
# points, faces, internal faces, cells. No geometry or solver controls are inferred.
COUNTS = {
    "RC1-offset-cube": [8, 6, 0, 1],
    "RC2-rotated-cube": [8, 6, 0, 1],
    "RC3-warped-hex": [8, 6, 0, 1],
    "RC4-rotated-prism": [6, 5, 0, 1],
    "RB-rotated-block-2x2x2": [27, 36, 12, 8],
}


def checked_output(path, executable, expected_hash):
    raw = path.read_bytes()
    log = raw.decode()
    pins = (path.parent / "synthetic/pins").read_text().splitlines()
    verified = [row.split()[1] + ": OK" for row in pins]
    if (len(verified) != 11 or log.splitlines()[:11] != verified
            or not log.splitlines()[11].startswith(expected_hash + "  /")
            or not log.splitlines()[11].endswith("/bin/" + executable)):
        raise ValueError("Incomplete runtime verification")
    return log, hashlib.sha256(raw).hexdigest()


def read_conversion(path):
    log, sha = checked_output(path, "foamFormatConvert",
                              "64bd8a1e7345cc610ee03e9e936d802b78fa8953ccb137f19c2ac40828a79278")
    fields = {"S2": [], "S3": [], "S4": []}
    if log.splitlines().count("End") != 3 or "FOAM FATAL" in log:
        raise ValueError("Incomplete conversion")
    for stage, index, data in re.findall(r"^FIELD (S[234]) (\d+) (\S+)$", log, re.M):
        field = base64.b64decode(data, validate=True)
        fmt = b"ascii" if stage == "S3" else b"binary"
        if (len(fields[stage]) != 8 * int(index) or not re.search(rb"format\s+" + fmt + b";", field)
                or not re.search(rb"object\s+test" + index.encode() + b";", field)):
            raise ValueError(f"Unexpected field at {stage} {index}")
        internal = re.search(rb"internalField\s+nonuniform List<scalar>\s+8\s*\((.*?)\);", field, re.S)
        if not internal:
            raise ValueError("Expected eight nonuniform scalars")
        if stage == "S3":
            fields[stage].extend(internal[1].decode().split())
        else:
            if b'"LSB;label=32;scalar=64"' not in field:
                raise ValueError("Unexpected scalar representation")
            fields[stage].extend(f"0x{bits:016x}" for bits in struct.unpack("<8Q", internal[1]))
    return {"log_sha256": sha, **fields}


def read_log(path):
    log, sha = checked_output(path, "foamDictionary",
                              "4e85c1852c5f0a41232e322aa33fcee25558a63750981ef06e75a006295bbe0c")
    controls = path.parent / "synthetic"
    tokens, meshes = {}, {}
    for kind, name, output, code in re.findall(r"^(TOKEN|MESH) (\S+)\n(.*?)^EXIT (\d+)$", log, re.M | re.S):
        if kind == "TOKEN":
            key = name.removesuffix(".dict")
            if key in tokens or (code != "0" and (code != "1" or "FOAM FATAL IO ERROR" not in output)):
                raise ValueError(name)
            tokens[key] = output.splitlines()[-1] if code == "0" else "IO refusal"
            continue
        if (name in meshes or code != "0" or "Mesh OK." not in output.splitlines()
                or not output.rstrip().endswith("End") or "Failed " in output
                or "_be01ca78-20240625" not in output or "label=32;scalar=64" not in output):
            raise ValueError(name)
        meshes[name] = {
            "counts": [int(re.search(rf"^ +{key}: +(\d+)$", output, re.M)[1])
                       for key in ("points", "faces", "internal faces", "cells")],
            "boundary_openness": list(map(float, re.search(r"Boundary openness \(([^)]+)\) OK\.", output)[1].split())),
            "max_cell_openness": float(re.search(r"Max cell openness = (\S+) OK\.", output)[1]),
        }
    libm = re.search(r"^LIBM (\S+) (\S+)$", log, re.M)
    return {
        "log_sha256": sha,
        "inputs": input_digest(controls),
        "libm_observation": list(libm.groups()) if libm else None,
        "dictionary_output": tokens,
        "mesh_checks": meshes,
    }


def input_digest(root):
    rows = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}\n"
            for p in sorted(root.rglob("*")) if p.is_file()]
    return hashlib.sha256("".join(rows).encode()).hexdigest()


def verify(observed):
    if observed["inputs"] != "85eb5e719d2433cf9daf2402944b12d25a3b8904046ae090d56a0d6d4a78481c":
        raise ValueError("Synthetic controls changed")
    expected = json.loads((BASE / "conversion-receipt.json").read_text())
    tokens = {}
    for group in expected["witnesses"].values():
        for witness in group:
            result = witness["S2"]
            if result["branch"] in ("range-refusal", "length-refusal"):
                rendered = "IO refusal"
            else:
                bits = bytes.fromhex(result["x_bits"][2:])
                rendered = format(struct.unpack(">d", bits)[0], ".6g")
            tokens[witness["id"]] = rendered
    if observed["dictionary_output"] != tokens:
        raise ValueError("Unexpected token output or missing witness")
    readable = [w for group in expected["witnesses"].values() for w in group if w["S2"].get("x_bits")]
    for stage in ("S2", "S3", "S4"):
        expected_values = [w[stage] if stage == "S3" else w[stage]["x_bits"]
                           for w in readable + readable[:4]]
        if observed["roundtrip"][stage] != expected_values:
            raise ValueError(f"Conversion mismatch at {stage}")
    if observed["mesh_checks"].keys() != COUNTS.keys():
        raise ValueError("Unexpected or missing synthetic mesh")
    for name, mesh in observed["mesh_checks"].items():
        vector = mesh["boundary_openness"]
        if (mesh["counts"] != COUNTS[name] or len(vector) != 3
                or not math.hypot(*vector) < 1e-6 or not 0 <= mesh["max_cell_openness"] < 1e-6):
            raise ValueError(name)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        data = read_log(Path(sys.argv[1]))
        data["roundtrip"] = read_conversion(Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        data = json.loads((HERE / "observations.json").read_text())
    else:
        sys.exit("usage: check.py [mesh.log conversion.log]")
    verify(data)
    print(json.dumps(data, indent=2, allow_nan=False) if len(sys.argv) > 1 else "Synthetic controls match")
