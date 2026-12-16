"""Restore mating planes rounded by independent voxel extraction. Units are nominal mm."""
import argparse
import json
from pathlib import Path
import numpy as np

import manifold3d as m

from assemble import audit, binary_triangles, fc, stl


def project(name, xyz, case):
    """Project only the wrong side of a specified planar contact back to its datum."""
    z = xyz[:, 2]
    r = np.hypot(*xyz[:, :2].T)
    def plane(value, mask, top):
        # Both sides of a mating plane must use the same STL precision.
        level = float(np.float32(value))
        dz = z-level
        # Simplification can connect a point on a rounded corner to a distant flat.
        # Include the endpoint, even if it lies just beyond the nominal mating patch.
        contact = (mask | ((r<59) & (abs(dz)<.0081))) & (abs(dz)<.25) & ((dz>0) if top else (dz<0))
        z[contact] = level
    if name=="Wheel":
        plane(5.35, r<57.97, False)
        plane(16.25, r<57.97, True)
    if name=="Carrier":
        plane(5.35, r>44.64, True)
        plane(23.90, r<34.66, False)
    if name=="Hub":
        plane(14.25, r>17.65, False)
        plane(26.27, r<18.2, True)
    if name.startswith("Screw"):
        theta = np.radians(-8+(int(name[5:])-1)*90)
        xy = 23.25*np.array([np.cos(theta),np.sin(theta)])
        plane(9.35, np.linalg.norm(xyz[:, :2]-xy,axis=1)>2.10, True)
    if name=="StrapAC":
        t = np.radians(case["b_deg"]-90)
        plane(51.82, abs(xyz[:, :2] @ [np.cos(t),np.sin(t)])>20.4, True)
    if name.startswith("Cap"):
        plane(51.82, r>0, False)
    if name.startswith("Bolt"):
        theta = np.radians(case["outer_deg"]+(int(name[4:])-1)*45)
        xy = case["outer_radius"]*np.array([np.cos(theta),np.sin(theta)])
        plane(0, np.linalg.norm(xyz[:, :2]-xy,axis=1)>2.95, True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("inputs","raw","out"):
        cli.add_argument(arg,type=Path)
    a = cli.parse_args()
    case = json.loads(a.inputs.read_text())
    data = json.loads((a.raw/"assembly.json").read_text())
    if data["trace"]["case"]!=fc.sha256(a.inputs) or len(data["parts"])!=43:
        raise ValueError("changed assembly")
    a.out.mkdir(mode=0o700,parents=True,exist_ok=False)
    data["trace"].update(projection_sha256=fc.sha256(Path(__file__)),
                         before_sha256=fc.sha256(a.raw/"assembly.json"))
    for name, row in data["parts"].items():
        path = a.raw/(name+".stl")
        if not row["mesh_pass"] or fc.sha256(path)!=row["sha256"]:
            raise ValueError("unaudited mesh")
        target = a.out/path.name
        v = binary_triangles(path.read_bytes()).reshape(-1,3).copy()
        old = v[:,2].copy()
        project(name,v,case)
        delta = abs(old-v[:,2])
        change = float(delta.max())
        if change>0:
            if change>.15:
                raise ValueError("beyond local correction")
            xyz,index = np.unique(v,axis=0,return_inverse=True)
            f = index.reshape(-1,3)
            keep = np.all(f!=np.roll(f,-1,axis=1),axis=1)
            if name=="Wheel":
                # Re-triangulate collinear edges on the planar counterbores.
                part = m.Manifold(m.Mesh64(xyz, f[keep].astype(np.uint64)))
                mesh = part.simplify(.000002).to_mesh64()
                stl(target, mesh.vert_properties, mesh.tri_verts)
            else:
                stl(target, xyz, f[keep])
            row.update(audit(binary_triangles(target.read_bytes())))
            print(name,change,row["mesh_pass"],row["errors"],flush=True)
            if not row["mesh_pass"] or row["bodies"] != 1:
                raise ValueError("rejected projection "+name)
        else:
            target.write_bytes(path.read_bytes())
        row.update(sha256=fc.sha256(target),max_projection_mm=change)
        (a.out/(name+".json")).write_text(json.dumps(row,indent=2,allow_nan=False))
    (a.out/"assembly.json").write_text(json.dumps(data,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
