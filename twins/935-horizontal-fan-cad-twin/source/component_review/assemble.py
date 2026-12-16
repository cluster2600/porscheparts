"""Weld exact PicoGK samples, cut only the inner wheel interface, audit each STL."""
import argparse
import json
from pathlib import Path
import sys

import manifold3d as m
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import fan_common as fc
    from check_rotor_mesh import binary_triangles, audit
    from compare_joint import checked_rotor
    from mount_trial import stl
finally:
    sys.path.pop(0)


def solid(path):
    raw = binary_triangles(path.read_bytes())
    xyz = np.ascontiguousarray(raw.reshape(-1, 3), dtype="<f4")
    xyz[xyz == 0] = 0
    keys, index = np.unique(xyz.view("V12"), return_inverse=True)
    v = keys.view("<f4").reshape(-1, 3).astype(float)
    f = index.reshape(-1, 3)
    keep = (f[:, 0]!=f[:, 1]) & (f[:, 1]!=f[:, 2]) & (f[:, 2]!=f[:, 0])
    part = m.Manifold(m.Mesh64(v, f[keep].astype(np.uint64)))
    if part.status() != m.Error.NoError or part.is_empty():
        raise ValueError(f"{path.name} is not a solid")
    return part, int((~keep).sum())


def export(root, name, part, removed):
    mesh = part.to_mesh64()
    tri = mesh.vert_properties[mesh.tri_verts]
    if np.any(np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)==0):
        mesh = part.simplify(.00005).to_mesh64()
    path = root/(name+".stl")
    stl(path, mesh.vert_properties[:, :3], mesh.tri_verts)
    report = audit(binary_triangles(path.read_bytes()))
    report.update(name=name, sha256=fc.sha256(path), collapsed_input_faces=removed)
    (root/(name+".json")).write_text(json.dumps(report, indent=2, allow_nan=False))
    print(name,report["faces"],report["bodies"],report["mesh_pass"],report["errors"],flush=True)
    if not report["mesh_pass"] or report["bodies"] != 1:
        raise ValueError("rejected export "+name)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("inputs", "trial", "raw", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--resume", action="store_true")
    a = cli.parse_args()
    inputs = json.loads(a.inputs.read_text())
    manifest = a.raw/"parts.json"
    rows = json.loads(manifest.read_text())
    if (rows["input_sha256"] != fc.sha256(a.inputs) or len(rows["parts"]) != 43
            or inputs["wheel_sha256"] != fc.sha256(a.trial/"rotor.stl")):
        raise ValueError("mismatched assembly sources")
    trace = dict(case=fc.sha256(a.inputs), raw=fc.sha256(manifest), source=fc.sha256(Path(__file__)),
                 simplification_mm=.001 if rows["pitch_mm"] < .15 else .008, pitch_mm=rows["pitch_mm"], fit_verified=False,
                 manufacturing_authorized=False)
    a.output.mkdir(mode=0o700,parents=True,exist_ok=a.resume)
    run = a.output/"source.json"
    if run.exists():
        if json.loads(run.read_text()) != trace:
            raise ValueError("changed study")
    else:
        with run.open("x") as stream:
            json.dump(trace,stream,indent=2)
    reports = {}
    for row in sorted(rows["parts"],key=lambda r:r["name"]!="WheelTool"):
        label = row["name"]
        name = "Wheel" if label=="WheelTool" else label
        source = a.raw/(label+".stl")
        if fc.sha256(source)!=row["sha256"]:
            raise ValueError("changed PicoGK output")
        receipt = a.output/(name+".json")
        if a.resume and receipt.exists():
            rep = json.loads(receipt.read_text())
            if not rep["mesh_pass"] or fc.sha256(a.output/(name+".stl"))!=rep["sha256"]:
                raise ValueError("failed or changed export")
            reports[name] = rep
            continue
        part, removed = solid(source)
        tolerance = trace["simplification_mm"]
        if label == "WheelTool":
            tolerance = .008
        elif label == "Carrier" and rows["pitch_mm"] < .15:
            tolerance = .0001
        part = part.simplify(tolerance)
        if label == "WheelTool":
            v,f = checked_rotor(a.trial)
            wheel = m.Manifold(m.Mesh64(v, f.astype(np.uint64)))
            part = (wheel-part).simplify(.00005)
        reports[name] = export(a.output, name, part, removed)
    (a.output/"assembly.json").write_text(json.dumps(dict(trace=trace,parts=reports),indent=2))


if __name__ == "__main__":
    main()
