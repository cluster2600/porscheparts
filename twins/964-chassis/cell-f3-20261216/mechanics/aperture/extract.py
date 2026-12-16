"""Export bounded, verified section inputs from existing local USD display buffers."""
import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
F3 = HERE.parents[1]


def rim(record, axis, value):
    """Intersect triangle edges with one mid-plane, retaining unique transverse limits."""
    pts, idx = record["points"], record["indices"]
    hits = set()
    for n in range(0, len(idx), 3):
        tri = [pts[i] for i in idx[n:n+3]]
        for a, b in zip(tri, tri[1:]+tri[:1]):
            if (a[axis]-value)*(b[axis]-value) < 0:
                t = (value-a[axis])/(b[axis]-a[axis])
                hits.add(tuple(round(v + t*(w-v), 6) for v, w in zip(a,b)))
    return hits


def span(mesh):
    return [[round(min(v), 3), round(max(v), 3)] for v in zip(*mesh["points"])]


def export(buffers):
    data = json.loads(buffers.read_bytes())
    meta = json.loads((F3 / "stage.json").read_bytes())
    ref = json.loads((F3 / "mechanics/fea/result.json").read_bytes())
    if data["stage"] != meta["sha256"] or sha256((F3 / "F3.usdc").read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("USD digest mismatch")
    mesh = data["meshes"]
    cover = mesh["/F3/C2/Cover"]
    # Vertical lips at intermediate height avoid the top and bottom triangulation.
    xz = rim(cover, 1, 0)
    yz = rim(cover, 0, 980)
    x = sorted(set(p[0] for p in xz if 446 < p[2] < 464))
    y = sorted(set(p[1] for p in yz if 446 < p[2] < 464))
    if x != [449, 860, 1100, 1818] or y != [-165, -133, 133, 165]:
        raise ValueError((x, y))
    names = ["C2/Cover", "C2/Side_L", "C2/Side_R", "Gearshift/Tower", "Gearshift/Rod",
             "Tooling/Mandrel", "Transmission/Guide", "Transmission/Tube"]
    return {
        "scope": "Assumed F3 geometry, no vehicle registration",
        "F3_usdc_sha256": data["stage"], "buffers_sha256": sha256(buffers.read_bytes()).hexdigest(),
        "station_x_mm": 980, "lid_edges_at_y0_mm": x, "lid_edges_at_x980_mm": y,
        "mesh_extents_XYZ_mm": {k:span(mesh["/F3/"+k]) for k in names},
        "reference": {k:ref[k] for k in ("G_MPa","lower_GJ_N_m2","upper_GJ_N_m2")},
        "thickness_mm": json.loads((F3/"mechanics/result.json").read_text())["effective_wall_mm"],
    }


if __name__ == "__main__":
    print(json.dumps(export(Path(sys.argv[1])), indent=2, allow_nan=False))
