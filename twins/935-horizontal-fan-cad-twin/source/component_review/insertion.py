"""Check sampled axial approaches against already placed, stationary mesh surfaces."""
import argparse
import json
from pathlib import Path

import fcl
import numpy as np

from assemble import fc, solid


def sequence():
    bolts = tuple(str(i) for i in range(1, 9))
    return [
        ("Carrier", 0), ("Wheel", 1), ("ClampRing", 1),
        *(("Bolt"+i, -1) for i in bolts), *(("Lock"+i, 1) for i in bolts),
        ("Hub", 1), ("Bearing", -1), ("Retainer", -1),
        *(("Screw"+i, -1) for i in "1234"),
        ("Drive", -1), ("Washer", 1), ("Nut", 1),
        *(("Stud"+i, 1) for i in "ABCD"),
        *(("Sleeve"+i, 1) for i in "ABCD"),
        ("Coupling", 1), ("StrapBD", 1), ("StrapAC", 1),
        *(("Cap"+i, 1) for i in "ABCD"),
    ]


def surface(v, f):
    model = fcl.BVHModel()
    model.beginModel(len(f), len(v))
    model.addSubModel(np.ascontiguousarray(v, float), np.ascontiguousarray(f, np.int32))
    model.endModel()
    return fcl.CollisionObject(model), np.array([v.min(axis=0), v.max(axis=0)])


def approach(moving, placed, sign, step):
    """Start with separated Z bounds. The seated endpoint is volume-tested separately."""
    obj, box = moving
    tests = 0
    hits = {}
    count = 0
    req = fcl.CollisionRequest(num_max_contacts=1)
    for name, (other, bounds) in placed.items():
        if np.any(box[1,:2] < bounds[0,:2]) or np.any(box[0,:2] > bounds[1,:2]):
            continue
        near, far = sorted(sign*np.array([bounds[0,2]-box[1,2], bounds[1,2]-box[0,2]]))
        if far <= 0:
            continue
        count = max(count, int(np.floor(far/step))+1)
        for i in range(int(np.floor(far/step)), max(1, int(np.ceil(near/step)))-1, -1):
            dz = sign*i*step
            obj.setTranslation(np.array([0., 0., dz]))
            tests += 1
            if fcl.collide(obj, other, req, fcl.CollisionResult()):
                hits[name] = dz
                break
    obj.setTranslation(np.zeros(3))
    return dict(start_mm=sign*count*step, offsets=count, pair_queries=tests, first_hits_mm=hits)


def load_case(inputs, folder, checks):
    data = json.loads((folder/"assembly.json").read_text())
    case = json.loads((inputs/"inputs.json").read_text())
    static = json.loads(checks.read_text())
    if (static["assembly_sha256"] != fc.sha256(folder/"assembly.json")
            or any(static[k] != 0 for k in ("interference_pairs","drive_inside","drive_crossings"))
            or data["trace"]["case"] != fc.sha256(inputs/"inputs.json")
            or case["drive_frame_sha256"] != fc.sha256(inputs/"drive.npz")
            or sorted(data["parts"]) != sorted(k for k, _ in sequence() if k != "Drive")):
        raise ValueError("wrong assembly or failed static check")
    for name, sign in sequence():
        if name == "Drive":
            with np.load(inputs/"drive.npz") as raw:
                yield name, sign, raw["v"], raw["f"]
        else:
            path = folder/(name+".stl")
            if fc.sha256(path) != data["parts"][name]["sha256"]:
                raise ValueError("changed part "+name)
            part = solid(path)[0].to_mesh64()
            yield name, sign, part.vert_properties[:, :3], part.tri_verts


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("inputs","folder","checks","output"):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    step = .25
    placed, route = {}, []
    for name, sign, v, f in load_case(a.inputs, a.folder, a.checks):
        moving = surface(v, f)
        row = dict(name=name, **approach(moving, placed, sign, step))
        print(row, flush=True)
        route.append(row)
        placed[name] = moving
    result = dict(checks_sha256=fc.sha256(a.checks), source_sha256=fc.sha256(Path(__file__)),
                  step_mm=step, route=route, sampled_offsets=sum(r["offsets"] for r in route),
                  pair_queries=sum(r["pair_queries"] for r in route),
                  blocked=sum(bool(r["first_hits_mm"]) for r in route), continuous=False,
                  physical_fit=False, manufacturing_authorized=False)
    with a.output.open("x") as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    if result["blocked"]:
        raise SystemExit("blocked approach")


if __name__ == "__main__":
    main()
