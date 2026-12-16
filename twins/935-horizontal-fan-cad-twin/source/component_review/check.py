"""Independent checks on the delivered meshes. Existing opposed pads are replaced."""
import argparse
from itertools import combinations
import json
from pathlib import Path

import igl
from igl.copyleft.cgal import intersect_other
import numpy as np
from assemble import fc, solid


def box_overlap(a, b):
    return np.minimum(a[1], b[1]) - np.maximum(a[0], b[0])


def overlap(first, second):
    """Boundary contact has zero volume. Never merge either part into its mate."""
    common = first ^ second
    if common.status().name != "NoError":
        raise ValueError("intersection error")
    return float(common.volume())


def drive_check(v, f, scan, tri_min, tri_max):
    """CGAL surface intersection and libigl point containment for an open drive."""
    bounds = v.min(axis=0), v.max(axis=0)
    keep = ((tri_max >= bounds[0]) & (tri_min <= bounds[1])).all(axis=1)
    d, df = scan
    if not keep.any():
        return dict(intersecting_pairs=0, inside=0, queried_faces=0)
    ids, local = np.unique(df[keep], return_inverse=True)
    xyz = np.ascontiguousarray(d[ids])
    local = np.ascontiguousarray(local.reshape(-1, 3),dtype=np.int64)
    # Also reject a drive facet wholly inside the part without crossing its boundary.
    pairs = intersect_other(v, f, xyz, local, detect_only=True)[0]
    signed = igl.signed_distance(xyz, v, f, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    if not np.isfinite(signed).all():
        raise ValueError("missing distances")
    return dict(intersecting_pairs=len(pairs), inside=int((signed < 0).sum()),
                queried_faces=len(local), min_sample_mm=float(signed.min()))


def shaft_check(v, f, drive):
    r = np.hypot(*drive[:, :2].T)
    z = drive[:, 2]
    points = drive[(r>8)&(r<15)&(z>=1)&(z<19)]
    if len(points)!=12226:
        raise ValueError("shaft comparison set changed")
    results = []
    for angle in [0, .25, -.25, .5, -.5, 1, -1, 180/22, 360/22]:
        t = np.radians(angle)
        c,s = np.cos(t),np.sin(t)
        d = points @ np.array([[c,s,0],[-s,c,0],[0,0,1]])
        y = igl.signed_distance(d,v,f,igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
        results.append(dict(angle_deg=angle, n=len(d), inside=int((y<0).sum()),
                            over_0p2=int((y<-.2).sum()), signed_mm=np.percentile(y,[0,5,50,95,100]).tolist()))
    return results


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs","folder","output"):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    case = json.loads((a.inputs/"inputs.json").read_text())
    assembly = json.loads((a.folder/"assembly.json").read_text())
    if (assembly["trace"]["case"] != fc.sha256(a.inputs/"inputs.json")
            or fc.sha256(a.inputs/"drive.npz") != case["drive_frame_sha256"]
            or len(assembly["parts"]) != 43):
        raise ValueError("inconsistent case or count")
    scan = np.load(a.inputs/"drive.npz")
    d,df = scan["v"],scan["f"]
    low,high = d[df].min(axis=1),d[df].max(axis=1)
    a.output.mkdir(mode=0o700,parents=True,exist_ok=False)
    objects, boxes, drive = {}, {}, {}
    for name,entry in assembly["parts"].items():
        file = a.folder/(name+".stl")
        if not entry["mesh_pass"] or fc.sha256(file)!=entry["sha256"]:
            raise ValueError("unaudited mesh")
        obj,_ = solid(file)
        objects[name] = obj
        mesh = obj.to_mesh64()
        v,f = np.ascontiguousarray(mesh.vert_properties),mesh.tri_verts.astype(np.int64)
        boxes[name] = np.array([v.min(axis=0),v.max(axis=0)])
        drive[name] = drive_check(v,f,(d,df),low,high)
        if name=="Hub":
            shaft = shaft_check(v,f,d)
        print(name,drive[name],flush=True)
    pairs = []
    for one,two in combinations(objects,2):
        box = box_overlap(boxes[one],boxes[two])
        row = dict(a=one,b=two)
        if box.min() < 0:
            row.update(state="separated_boxes", lower_gap_mm=float(-box.min()))
        elif box.min() == 0:
            row.update(state="boundary_or_separated", volume_mm3=0.)
        else:
            vol = overlap(objects[one],objects[two])
            row.update(state="overlap" if abs(vol)>1e-8 else "zero_volume",volume_mm3=vol)
            if abs(vol)>1e-8:
                print(row,flush=True)
        pairs.append(row)
    results = dict(assembly_sha256=fc.sha256(a.folder/"assembly.json"),
                   source_sha256=fc.sha256(Path(__file__)),shaft=shaft,drive=drive,pairs=pairs,
                   interference_pairs=sum(i["state"]=="overlap" for i in pairs),
                   drive_crossings=sum(i["intersecting_pairs"] for i in drive.values()),
                   drive_inside=sum(i["inside"] for i in drive.values()),
                   physical_fit=False,manufacturing_authorized=False)
    with (a.output/"checks.json").open("x") as stream:
        json.dump(results,stream,indent=2,allow_nan=False)
    print({k:v for k,v in results.items() if k not in ("shaft","drive","pairs")})
    if results["interference_pairs"] or results["drive_crossings"] or results["drive_inside"]:
        raise SystemExit("conflicts found")


if __name__ == "__main__":
    main()
