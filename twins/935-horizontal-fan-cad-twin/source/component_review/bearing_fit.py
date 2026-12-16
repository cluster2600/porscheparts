"""Compare catalogue boundaries against the uncalibrated 935 core in nominal mm."""
import argparse
from itertools import combinations
import json
from math import pi
from pathlib import Path

# NSK d, D, B, da min/max, Da max, ra max. References in BEARING_FIT.md.
OPTIONS = {
    "6811P6": (55., 72., 9., 57., 59., 70., .3),
    "6810": (50., 65., 7., 52., 52.5, 63., .3),
    "6910": (50., 72., 12., 54., 55., 68., .6),
}
ASSEMBLY = "a53b1d153d0af1e69f5da1e8ee40ccf4f4bf28d034c45f1ff778bd40724d5160"


def delta(name):
    d, od, width, lo, hi, max_od, radius = OPTIONS[name]
    # The previous envelope is a clearance solid. Use its surrounding seats.
    return dict(catalogue_mm=list(OPTIONS[name]), journal_radius_change_mm=(d-53.36)/2,
                housing_radius_change_mm=(od-69.60)/2, available_minus_width_mm=9.65-width,
                inner_shoulder_in_range=lo <= 59.5 <= hi, outer_shoulder_below_max=64.6 <= max_od,
                screw_hole_radial_ligament_mm=d/2-23.25-2.26, accepted=False)


def disc(radius):
    import manifold3d as m
    return m.CrossSection.circle(radius, 720)


def tube(inner, outer, low, high):
    if not 0 <= inner < outer or low >= high:
        raise ValueError("invalid envelope")
    profile = disc(outer)
    if inner:
        profile -= disc(inner)
    return profile.extrude(high-low).translate([0, 0, low])


def coverage(part, level, inner, outer):
    ribbon = disc(outer)-disc(inner)
    return (ribbon ^ part.slice(level)).area()/ribbon.area()


def volume(a, b):
    result = a ^ b
    if result.status().name != "NoError":
        raise ValueError("boolean failed")
    return abs(result.volume())


def trial(old):
    """Replace the non-functional journal with a continuous lower-insertion trial.

    Preserve hub bore, four retainer holes and the stud holes. Leave 0.05 mm
    radial stand-off for geometric insertion only. Do not infer a fit class.
    """
    # Start the replacement at r=18, outside the shaft and inside both windows.
    # Preserve the retainer holes by copying the actual section through them.
    hub = old["Hub"]
    holes = (disc(25.8)-hub.slice(18.0)) ^ (disc(25.8)-disc(20.0))
    # Only the four holes are internal contours inside the remaining sectors.
    holes = [s for s in holes.decompose() if 15 < s.area() < 17]
    if len(holes) != 4:
        raise ValueError("cannot isolate the four retainer holes")
    hub -= tube(18, 38, 14.00, 25.7)
    hub += tube(17.1, 25.80, 14.25, 15.3)
    hub += tube(17.1, 27.45, 15., 24.3)
    hub += tube(17.1, 29., 24., 26.)
    for hole in holes:
        hub -= hole.extrude(7.).translate([0., 0., 13.8])
    # Trim only the outer arm radius so A/C can pass the new upper shoulder.
    hub -= tube(33.4, 38, 26., 45.)
    carrier = old["Carrier"]-tube(0, 36.05, -1., 24.)
    carrier -= tube(0, 34., 23., 26.443)
    retainer = old["Retainer"] + tube(26., 29.35, 13.9, 15.)
    retainer = retainer ^ tube(0, 29., 7., 16.)
    # Outer-race keeper needs a separate fastening design.
    cover = tube(34., 35.95, -1., 15.) + tube(34., 43., -2.5, 0.)
    return dict(Carrier=carrier, Hub=hub, Bearing=tube(27.5, 36., 15., 24.),
                Cover=cover, Retainer=retainer)


def route(parts):
    from insertion import approach, surface
    meshes = {}
    for name, body in parts.items():
        mesh = body.to_mesh64()
        meshes[name] = surface(mesh.vert_properties, mesh.tri_verts)
    placed = {}
    rows = {}
    for name, moving in meshes.items():
        rows[name] = approach(moving, placed, -1, .25)
        placed[name] = moving
    return rows, approach(meshes["Hub"], {"Carrier": meshes["Carrier"]}, 1, .25)


def surrounding_parts(root, revised):
    """Recheck every affected interface and the entire axial sequence."""
    import numpy as np
    from assemble import solid
    from check import drive_check
    from insertion import approach, load_case, surface
    placed, bodies, contacts, moves, scan = {}, {}, {}, {}, {}

    def place(name, direction, v, f):
        moving = surface(v, f)
        moves[name] = approach(moving, placed, direction, .25)
        placed[name] = moving

    for name, sign, v, f in load_case(root/"input", root/"corrected", root/"checks/checks.json"):
        if name == "Drive":
            lo, hi = v[f].min(axis=1), v[f].max(axis=1)
            for key, part in revised.items():
                m = part.to_mesh64()
                scan[key] = drive_check(np.ascontiguousarray(m.vert_properties), m.tri_verts.astype(np.int64),
                                        (v, f), lo, hi)
        elif name not in revised:
            bodies[name] = solid(root/"corrected"/(name+".stl"))[0]
        if name in revised:
            m = revised[name].to_mesh64()
            v, f = m.vert_properties, m.tri_verts
        place(name, -1 if name == "Hub" else sign, v, f)
        if name == "Bearing":
            m = revised["Cover"].to_mesh64()
            place("Cover", -1, m.vert_properties, m.tri_verts)
    for key, part in revised.items():
        for name, other in bodies.items():
            bounds = np.array([part.bounding_box(), other.bounding_box()])
            gap = np.max(bounds[:, :3], axis=0)-np.min(bounds[:, 3:], axis=0)
            contacts[key+"_"+name] = 0. if np.any(gap >= 0.) else volume(part, other)
    return dict(cross_pairs_mm3=contacts, drive=scan, sampled_approach=moves,
                offsets=sum(r["offsets"] for r in moves.values()))


def main():
    from assemble import fc, export, solid
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("corrected", type=Path)
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    manifest = a.corrected/"assembly.json"
    if fc.sha256(manifest) != ASSEMBLY:
        raise ValueError("wrong revision")
    rows = json.loads(manifest.read_text())["parts"]
    old = {}
    for name in ("Hub", "Carrier", "Retainer", "Bearing"):
        path = a.corrected/(name+".stl")
        if not rows[name]["mesh_pass"] or fc.sha256(path) != rows[name]["sha256"]:
            raise ValueError("unaudited or changed part")
        old[name] = solid(path)[0]
    a.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    candidates = {}
    for name, dims in OPTIONS.items():
        d, od, width = dims[:3]
        boundary = tube(d/2, od/2, 14.25, 14.25+width)
        candidates[name] = dict(**delta(name), overlap_mm3={
            k: volume(boundary, old[k]) for k in ("Hub", "Carrier", "Retainer")})
        print(name, candidates[name], flush=True)
    revised, assets = {}, {}
    for name, obj in trial(old).items():
        assets[name] = export(a.output, name, obj.simplify(.00005), 0)
        revised[name] = solid(a.output/(name+".stl"))[0]
    common = {one+"_"+two: volume(revised[one], revised[two])
              for one, two in combinations(revised, 2)}
    passes, above = route(revised)
    bands = (("Hub", 18., 26.40, 26.60, 27.20, 27.40),
             ("Hub", 24.50, 27.8, 29., 27.8, 29.),
             ("Retainer", 14., 27.8, 29., 27.8, 29.),
             ("Carrier", 24.50, 34., 35.7, 34., 35.7))
    support = [dict(name=k, nominal_z_mm=z, old_band_mm=[r0, r1], new_band_mm=[r2, r3],
                    old_fraction=coverage(old[k], z, r0, r1),
                    new_fraction=coverage(revised[k], z, r2, r3))
               for k, z, r0, r1, r2, r3 in bands]
    context = surrounding_parts(a.corrected.parent, revised)
    result = dict(surrounding=context, assembly_sha256=ASSEMBLY, source_sha256=fc.sha256(Path(__file__)),
                  candidates=candidates, variant="6811P6 envelope, proposed assembly",
                  trial_assets=assets, trial_overlap_mm3=common, support=support,
                  from_below=passes, negative_control_from_above=above, step_mm=.25,
                  ideal_shoulder_annuli_mm2=dict(inner=pi*(29**2-27.8**2), outer=pi*(35.7**2-34**2)),
                  known_bearing=None, fit_verified=False, manufacturing_authorized=False)
    with (a.output/"bearing-screen.json").open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(context["offsets"], common, support, passes, above)
    if (len(context["cross_pairs_mm3"]) != 195 or max(context["cross_pairs_mm3"].values()) > 1e-8
            or any(q["inside"] or q["intersecting_pairs"] for q in context["drive"].values())
            or any(q["first_hits_mm"] for q in context["sampled_approach"].values())
            or max(common.values()) > 1e-8 or any(r["first_hits_mm"] for r in passes.values())
            or not above["first_hits_mm"] or min(q["new_fraction"] for q in support) < .999):
        raise SystemExit("trial rejected")


if __name__ == "__main__":
    main()
