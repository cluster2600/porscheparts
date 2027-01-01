"""Independent OCCT read-back of the carrier assembly. All lengths in STEP mm."""

import csv
import hashlib
import itertools
import json
import math
import re
from pathlib import Path

import OCP
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS

HERE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
CAD = HERE / "CAD"


def load(path):
    r = STEPControl_Reader()
    assert r.ReadFile(str(path)) == IFSelect_RetDone, path
    assert r.TransferRoots() > 0, path
    return r.OneShape()


def parts(shape, kind):
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def volume(s):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, g)
    return g.Mass()


def box(s):
    a = Bnd_Box()
    BRepBndLib.AddOptimal_s(s, a, False, False)
    return a.Get()


def surfaces(s):
    for raw in parts(s, TopAbs_FACE):
        f = TopoDS.Face_s(raw)
        a = BRepAdaptor_Surface(f)
        if a.GetType() == GeomAbs_Cylinder:
            cyl = a.Cylinder()
            ax = cyl.Axis().Direction().Coord()
            ia = max(range(3), key=lambda i: abs(ax[i]))
            if abs(ax[ia]) < 0.999999:
                continue
            bb = box(f)
            ctr = list(cyl.Location().Coord())
            ctr[ia] = (bb[ia] + bb[ia + 3]) * 0.5
            rev = f.Orientation() == TopAbs_REVERSED
            yield {
                "axis": "XYZ"[ia],
                "x": round(ctr[0], 6),
                "y": round(ctr[1], 6),
                "z": round(ctr[2], 6),
                "lo": round(bb[ia], 6),
                "hi": round(bb[ia + 3], 6),
                "diameter": round(2 * cyl.Radius(), 6),
                "kind": "bore" if rev else "outer",
                "arc_deg": round(math.degrees(a.LastUParameter() - a.FirstUParameter()), 4),
            }


def records():
    with (HERE / "solids.csv").open() as fp:
        return list(csv.DictReader(fp))


def solid_table():
    all_rows = records()
    result = {}
    for group, rows in itertools.groupby(all_rows, lambda r: r["group"]):
        shape = load(CAD / (group + "_study.step"))
        for r, s in zip(rows, parts(shape, TopAbs_SOLID), strict=True):
            key = group + "/" + r["name"]
            result[key] = s
    return result


def pairs(table):
    result = []
    bbox = {key: box(s) for key, s in table.items()}
    for (ka, a), (kb, b) in itertools.combinations(table.items(), 2):
        va, vb = bbox[ka], bbox[kb]
        bound = math.sqrt(sum(max(0, va[i] - vb[3 + i], vb[i] - va[3 + i]) ** 2 for i in range(3)))
        d = None
        overlap = 0.0
        if bound <= 1.0e-5:
            op = BRepAlgoAPI_Common(a, b)
            assert op.IsDone(), (ka, kb)
            common = op.Shape()
            assert BRepCheck_Analyzer(common).IsValid()
            overlap = sum(volume(u) for u in parts(common, TopAbs_SOLID))
            if overlap > 1.0e-5:
                d = 0.0
            else:
                dist = BRepExtrema_DistShapeShape(a, b)
                assert dist.IsDone()
                d = dist.Value()
        result.append(
            {
                "a": ka,
                "b": kb,
                "aabb_lower_bound_mm": round(bound, 7),
                "exact_gap_mm": round(d, 7) if d is not None else None,
                "volume_mm3": round(overlap, 8),
                "status": "intersection"
                if overlap > 1.0e-5
                else "touching"
                if d is not None and d <= 1.0e-5
                else "separate",
            }
        )
    return result


def contact(a, b, axis):
    def planes(s):
        for p in parts(s, TopAbs_FACE):
            f = TopoDS.Face_s(p)
            ad = BRepAdaptor_Surface(f)
            if ad.GetType() != GeomAbs_Plane:
                continue
            pl = ad.Plane()
            normal = pl.Axis().Direction().Coord()[axis]
            if abs(normal) < 0.99999999:
                continue
            if f.Orientation() == TopAbs_REVERSED:
                normal = -normal
            yield pl.Location().Coord()[axis], normal, f

    B = list(planes(b))
    results = {}
    for u, n, f in planes(a):
        for v, m, g in B:
            if abs(u - v) > 1.0e-6 or n * m > 0:
                continue
            # Check the trimmed common region rather than the support plane alone.
            op = BRepAlgoAPI_Common(f, g)
            assert op.IsDone()
            prop = GProp_GProps()
            BRepGProp.SurfaceProperties_s(op.Shape(), prop)
            if prop.Mass() > 1.0e-6:
                z = round(u, 6)
                results[z] = results.get(z, 0) + prop.Mass()
    return {x: round(r, 5) for x, r in results.items()}


CONTRACT = HERE.parents[1] / "twins/993-engine-mount-system-f0/interface-contract.json"
EPS = 1e-5


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(name, rows):
    with (HERE / name).open("w", newline="") as fh:
        c = csv.DictWriter(fh, fieldnames=rows[0].keys())
        c.writeheader()
        c.writerows(rows)


def validate_export(table):
    all_path = CAD / "SupportGroup_study.step"
    whole = load(all_path)
    assert BRepCheck_Analyzer(whole).IsValid()
    records_out = []
    paths = [all_path]
    prod = ["993Turbo_STUDY_ONLY"]
    for group, entries in itertools.groupby(records(), lambda r: r["group"]):
        p = CAD / (group + "_study.step")
        paths.append(p)
        expected = [group] + [e["name"] for e in entries]
        prod.extend(expected)
        assert re.findall(r"PRODUCT\('([^']+)'", p.read_text()) == expected, p
    assert re.findall(r"PRODUCT\('([^']+)'", all_path.read_text()) == prod
    for row, (key, s), other in zip(records(), table.items(), parts(whole, TopAbs_SOLID), strict=True):
        assert key == row["group"] + "/" + row["name"]
        vol = volume(s)
        nfaces = len(list(parts(s, TopAbs_FACE)))
        assert int(row["solids"]) == 1 and nfaces == int(row["cad_faces"]) and vol > 0, key
        assert abs(vol - float(row["study_volume_mm3"])) < 0.002, key
        assert BRepCheck_Analyzer(s).IsValid() and BRepCheck_Analyzer(other).IsValid(), key
        assert abs(volume(other) - vol) < EPS and math.dist(box(s), box(other)) < EPS, key
        records_out.append(
            {
                "part": key,
                "valid": True,
                "faces": nfaces,
                "volume_mm3": round(vol, 6),
                "bounds_mm": " ".join(f"{n:.6f}" for n in box(s)),
            }
        )
    write("step_solids.csv", records_out)
    return {p.name: digest(p) for p in paths + [CONTRACT, HERE / "solids.csv"]}


def radial(a, b):
    assert a["axis"] == b["axis"]
    return math.sqrt(sum((a[k] - b[k]) ** 2 for k in "xyz" if k.upper() != a["axis"]))


def main():
    if not __debug__:
        raise SystemExit("Enable assertions before running the STEP checks.")
    (HERE / "step_status.json").unlink(missing_ok=True)
    contract = json.loads(CONTRACT.read_text())
    assert contract["variant"] == "993_Turbo" and not contract["functional_geometry_produced"]
    constraints = contract["interfaces"]
    keys = (
        "centres_mm",
        "axes",
        "bore_diameters_mm",
        "mating_faces",
        "datums",
        "tolerances",
        "measurement_evidence",
    )
    assert len(constraints) == 6 and all(v[k] is None for v in constraints.values() for k in keys), (
        "Review new independent evidence"
    )
    table = solid_table()
    hashes = validate_export(table)
    metrics = pairs(table)
    assert len(metrics) == math.comb(len(table), 2)
    write("step_pairs.csv", metrics)
    collision = [x for x in metrics if x["status"] == "intersection"]
    # Check physical adjacency only. A connected graph cannot establish retention or allow physics.
    seen = {"Carrier17/FoldedCrossmember"}
    while True:
        old = len(seen)
        for pair in metrics:
            if pair["status"] == "touching" and (pair["a"] in seen or pair["b"] in seen):
                seen.update((pair["a"], pair["b"]))
        if len(seen) == old:
            break
    faces = {k: list(surfaces(v)) for k, v in table.items()}
    write("step_cylinders.csv", [dict(part=k, **x) for k, v in faces.items() for x in v])

    def locate(k, axis, kind, diam, n=1, full=True):
        found = [
            x
            for x in faces[k]
            if x["axis"] == axis
            and x["kind"] == kind
            and abs(x["diameter"] - diam) < EPS
            and (not full or x["arc_deg"] > 359.99)
        ]
        assert len(found) == n, (k, axis, kind, diam, n, len(found))
        return found if n > 1 else found[0]

    def mate(k1, k2, axis):
        common = contact(table[k1], table[k2], "XYZ".index(axis))
        assert len(common) == 1, (k1, k2, common)
        position, area = next(iter(common.items()))
        bearing.append({"a": k1, "b": k2, "axis": axis, "plane_mm": position, "shared_planar_area_mm2": area})
        return position, area

    def site(ref, part, feature, hole, shaft=None, contact_at=None, projection=None):
        offset = radial(hole, shaft) if shaft else None
        fit_length = None
        if shaft:
            fit_length = min(hole["hi"], shaft["hi"]) - max(hole["lo"], shaft["lo"])
            assert fit_length > EPS and hole["diameter"] > shaft["diameter"] + 2 * offset, (ref, feature)
            if projection is not None:
                assert projection >= 0, (ref, feature)
        sites.append(
            {
                "interface": ref,
                "component": part,
                "feature": feature,
                "axis": hole["axis"],
                "local_x_mm": hole["x"],
                "local_y_mm": hole["y"],
                "local_z_mm": hole["z"],
                "axial_min_mm": hole["lo"],
                "axial_max_mm": hole["hi"],
                "bore_mm": hole["diameter"],
                "shaft_mm": shaft["diameter"] if shaft else None,
                "axis_offset_mm": round(offset, 6) if shaft else None,
                "radial_allowance_mm": round((hole["diameter"] - shaft["diameter"]) / 2 - offset, 6)
                if shaft
                else None,
                "coaxial_overlap_mm": round(fit_length, 6) if shaft else None,
                "contact_plane_mm": contact_at,
                "shaft_beyond_exit_mm": projection,
                "verified_993_site": False,
            }
        )

    def result(ref, count, screen, limit):
        required = constraints[ref]["attachment_sites"]
        if required is not None:
            assert required == count
        interfaces.append(
            {
                "interface": ref,
                "contract_sites": required,
                "model_candidates": count,
                "step_readback": screen,
                "unresolved": limit,
                "independent_fit_verified": False,
            }
        )

    def flats(k, x, y, min_z, max_z):
        # Parallel flats of the anti-rotation profile. Select narrow vertical faces around the shaft.
        planes = set()
        for raw in parts(table[k], TopAbs_FACE):
            f = TopoDS.Face_s(raw)
            ad = BRepAdaptor_Surface(f)
            if ad.GetType() != GeomAbs_Plane or abs(ad.Plane().Axis().Direction().X()) < 0.9999999:
                continue
            bb = box(f)
            if (
                abs(bb[0] - x) < 10
                and bb[1] < y < bb[4]
                and abs(bb[2] - min_z) < EPS
                and abs(bb[5] - max_z) < EPS
            ):
                planes.add(round(bb[0], 6))
        assert len(planes) == 2, (k, planes)
        return sorted(planes)

    bearing = []
    sites = []
    interfaces = []
    mount_profiles = []
    carrier = "Carrier17/FoldedCrossmember"
    bracket = "Bracket18/SteppedPlate"
    x_face, area = mate(carrier, bracket, "X")
    holes = locate(carrier, "X", "bore", 11.1, 4)
    candidates = locate(bracket, "X", "bore", 11.1, 8)
    pattern = "bracket_to_carrier"
    for idx in range(1, 5):
        k = "Hardware19/M10x20_" + str(idx)
        shank = locate(k, "X", "outer", 10)
        pad = "Hardware19/Washer" + str(idx)
        washer = locate(pad, "X", "bore", 10.6)
        h = min(holes, key=lambda v: radial(v, shank))
        holes.remove(h)
        counter = min(candidates, key=lambda v: radial(v, shank))
        candidates.remove(counter)
        assert max(radial(x, shank) for x in (washer, h, counter)) < EPS
        assert abs((shank["hi"] - shank["lo"]) - 20) < EPS
        assert abs(h["hi"] - counter["lo"]) < EPS and abs(x_face - h["hi"]) < EPS
        mate(carrier, pad, "X")
        mate(pad, k, "X")
        site(pattern, carrier, "carrier bore " + str(idx), h, shank, x_face)
        site(
            pattern,
            bracket,
            "bracket bore " + str(idx),
            counter,
            shank,
            x_face,
            round(shank["hi"] - counter["hi"], 6),
        )
        site(pattern, pad, "washer bore " + str(idx), washer, shank)
    result(
        pattern,
        4,
        f"Four X-axis bolt stacks. Opposed trimmed plane X={x_face:g} mm, common area {area:g} mm2.",
        "Two smooth clearance bores per bolt. No receiving thread or verified retention. Check collision table separately.",
    )
    for a in candidates:
        site("bracket_to_engine", bracket, "unmatched bracket bore, candidate only", a)
    result(
        "bracket_to_engine",
        len(candidates),
        "Unmatched X-axis bracket bores are candidates only.",
        "Actual attachment count, crankcase axes, shoulders, fasteners and mating faces remain unknown.",
    )
    for letter, label in [("L", "left"), ("R", "right")]:
        sign = 1 if letter == "L" else -1
        ref = f"carrier_to_{label}_mount"
        group = "Mount21_" + letter + "/"
        stud = group + "StudAndFoot"
        nut = group + "LowerNut10"
        shank = locate(stud, "Z", "outer", 12)
        n = locate(nut, "Z", "bore", 12.1)
        sleeve = next(x for x in locate(carrier, "Z", "bore", 18.6, 2) if x["y"] * sign > 0)
        neck = locate(stud, "Z", "outer", 17.6, 2, False)[0]
        key = next(x for x in locate(carrier, "Z", "bore", 18.4, 4, False) if x["y"] * sign > 0)
        assert max(radial(sleeve, x) for x in (shank, n, neck, key)) < EPS
        top, _ = mate(carrier, stud, "Z")
        bottom, _ = mate(carrier, nut, "Z")
        site(ref, carrier, "lower cylindrical portion", sleeve, shank, bottom)
        site(ref, carrier, "upper curved key surfaces", key, neck, top)
        site(ref, nut, "smooth nut envelope", n, shank, bottom, round(n["lo"] - shank["lo"], 6))
        ck = flats(carrier, key["x"], key["y"], key["lo"], key["hi"])
        sk = flats(stud, neck["x"], neck["y"], neck["lo"], neck["hi"])
        mount_profiles.append(
            {
                "side": letter,
                "carrier_flat_span_mm": round(ck[1] - ck[0], 6),
                "stud_flat_span_mm": round(sk[1] - sk[0], 6),
                "min_flat_gap_mm": round(min(sk[0] - ck[0], ck[1] - sk[1]), 6),
                "axial_key_overlap_mm": round(min(key["hi"], neck["hi"]) - max(key["lo"], neck["lo"]), 6),
            }
        )
        result(
            ref,
            1,
            f"Stud, sleeve and nut concentric. Shoulder at Z={top:g} and nut bearing at Z={bottom:g} mm.",
            "Thread, compression, force-deflection and factory dimensions unresolved. Smooth nut and stud do not engage.",
        )
        ref = f"{label}_mount_to_body"
        flange = group + "CupFlange"
        body_holes = locate(flange, "Z", "bore", 9.1, 2)
        spacing = radial(*body_holes)
        for which in ("In", "Out"):
            k = group + "M8x40_" + which
            shank = locate(k, "Z", "outer", 8)
            h = min(body_holes, key=lambda v: radial(v, shank))
            body_holes.remove(h)
            assert radial(h, shank) < EPS and abs(shank["hi"] - shank["lo"] - 40) < EPS
            at, _ = mate(flange, k, "Z")
            site(
                ref,
                flange,
                "M8 " + which + " (bolt to flange only)",
                h,
                shank,
                at,
                round(h["lo"] - shank["lo"], 6),
            )
        result(
            ref,
            2,
            f"M8 bolt heads seat on flange. Model hole pitch {spacing:.4f} mm.",
            "No receiver face or threaded body hole in the STEP. P16 and P22 are body references without a verified mating pattern.",
        )
    assert {r["interface"] for r in interfaces} == set(constraints)
    assert all(v["min_flat_gap_mm"] > EPS and v["axial_key_overlap_mm"] > EPS for v in mount_profiles)
    write("step_interfaces.csv", interfaces)
    write("step_seating.csv", bearing)
    write("step_sites.csv", sites)
    write("step_keys.csv", mount_profiles)
    assert all(s["axis_offset_mm"] == 0 for s in sites if s["shaft_mm"] is not None)
    status = {
        "OCCT_binding": OCP.__version__,
        "files_sha256": hashes,
        "solids": len(table),
        "pairs": len(metrics),
        "positive_volume": collision,
        "contacts": sum(m["status"] == "touching" for m in metrics),
        "boolean_tests": sum(m["exact_gap_mm"] is not None for m in metrics),
        "solids_touch_connected_to_carrier": len(seen),
        "contact_planes": len(bearing),
        "contract_interfaces": len(constraints),
        "physical_fit_verified": 0,
        "dynamics_authorized": False,
        "manufacturing_authorized": False,
    }
    (HERE / "step_status.json").write_text(json.dumps(status, indent=2) + "\n")
    print(json.dumps({k: v for k, v in status.items() if k != "files_sha256"}))
    if collision:
        raise SystemExit("STEP interference detected. See step_pairs.csv.")
    if set(table) != seen:
        raise SystemExit("Disconnected from carrier: " + repr(sorted(set(table) - seen)))


if __name__ == "__main__":
    main()
