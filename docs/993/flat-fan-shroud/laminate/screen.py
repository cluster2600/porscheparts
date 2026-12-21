"""Conditional material take-off for the 993 stationary shroud, with a flat-strip stiffness check."""
import hashlib
from itertools import permutations
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "twins/964-chassis/fea"))
sys.path.insert(0, str(ROOT / "scripts"))
import laminate as ud
from laminate_failure import abd

# Trial UD tapes. A letter followed by an angle denotes one cured ply, here 0.20 mm.
PLY_MM = 0.20
BASE = [("carbon", a) for a in (45, -45, 0, 90)]
ZONES = ("field", "inlet", "wells", "tunnel")


def strip(half, pressure_pa):
    stack = half + half[::-1]
    plies = [dict(stiffness=ud.LAMINA[name], angle_deg=a, thickness=PLY_MM) for name, a in stack]
    A, B, D = abd(plies)
    assert np.min(np.linalg.eigvalsh(D)) > 0 and np.max(np.abs(B)) < 1e-8
    assert np.max(np.abs(A[:2, 2])) < 1e-8
    thickness = len(stack)*PLY_MM
    if len(half)==4:
        ref = ud.quasi_isotropic(ud.reduced_stiffness(**ud.LAMINA["carbon"]))
        assert np.isclose(1/np.linalg.inv(A)[0, 0]/thickness, ref["E"])
    # Free transverse bending and twist. Unit moment vector in global axes.
    angle = np.deg2rad(np.arange(180))
    c, s = np.cos(angle), np.sin(angle)
    axes = np.stack((c*c, s*s, c*s), axis=1)
    d = 1/np.sum((axes @ np.linalg.inv(D))*axes, axis=1)
    # Simply supported one-way strip under a uniform assumed differential pressure.
    def movement(span):
        return 5*(pressure_pa*1e-6)*span**4/(384*d.min())
    return dict(half_stack=half, thickness_mm=thickness,
                areal_kg_m2=sum(ud.LAMINA[m]["rho"]*PLY_MM for m, _ in stack),
                D_min_N_mm=float(d.min()), D_max_N_mm=float(d.max()),
                weakest_angle_deg=int(np.argmin(d)),
                deflection_over_thickness_120_mm=movement(120)/thickness,
                deflection_over_thickness_240_mm=movement(240)/thickness)


def zones(x, y, z, top, split):
    """Mutually exclusive material zones in the local PicoGK frame in mm."""
    collar = (z >= top-36) & (np.hypot(x, y) >= 140)
    offset, pitch = (215, 118) if split else (292, 120)
    nearest = np.minimum(np.abs(y), np.abs(np.abs(y)-pitch))
    radius = np.hypot(np.abs(x)-offset, nearest)
    wells = (z > 6) & (radius <= 44)
    tunnel = (z > 6) & (np.hypot(x, z) <= 54) & (y < (-87 if split else -62))
    if split:
        wells |= radius <= 34  # Include the 8 mm annular feet inside the cooling outlets.
        tunnel |= (np.abs(x) <= 97) & (y < -149) & (z > 6) & (z <= 86)
    return np.select((collar, wells, tunnel), [1, 2, 3], default=0)


def areas(path, receipt, split):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != receipt["checked_sha256"]:
            raise ValueError("Unrecognised STL or wrong resolution")
    assert receipt["regions"] == 1 and receipt["open_or_nonmanifold"] == 0
    count = receipt["triangles"]
    assert path.stat().st_size == 84+50*count
    records = np.memmap(path, mode="r", offset=84,
                        dtype=[("normal", "<f4", 3), ("v", "<f4", (3, 3)), ("attr", "<u2")])
    result = np.zeros(len(ZONES))
    volume = 0.
    for idx in range(0, count, 100000):
        p = records["v"][idx:idx+100000].astype(float)
        a, b, c = p.transpose(1, 0, 2)
        cross = np.cross(b-a, c-a)
        twice = np.linalg.norm(cross, axis=1)
        assert np.all(twice > 0)
        volume += np.sum(a*cross)/6
        labels = zones(*p.mean(axis=1).T, receipt["bounds"][5], split)
        # shortcut: half closed boundary approximates laminate area until a mould surface exists.
        result += np.bincount(labels, weights=twice/4e6, minlength=len(ZONES))
    assert np.isclose(volume, receipt["volume_mm3"], rtol=1e-7)
    assert np.all(result > 0)
    return dict(zip(ZONES, result))


def main(directory):
    evidence = json.loads((HERE.parent/"checks.json").read_text())
    stage = json.loads((HERE.parents[1]/"flat-fan-study/results.json").read_text())
    pressure = stage["300"]["model"]["points"][1]["pressure_pa"]
    def best(halves):
        return max((strip(h, pressure) for h in halves), key=lambda row: round(row["D_min_N_mm"], 6))
    stacks = {"C8": best(permutations(BASE))}
    for key, material in (("C12","carbon"), ("C8A4","aramid")):
        candidates = []
        # Retain the outer carbon ply and all four base plies in order.
        for i, j in permutations(range(1, 6), 2):
            half = list(stacks["C8"]["half_stack"])
            for pos, angle in sorted(((i, 45), (j, -45))):
                half.insert(pos, (material, angle))
            candidates.append(half)
        stacks[key] = best(candidates)

    report = {"basis": "generic UD elastic scenarios only", "strength_qualified": False,
              "manufacturing_authorized": False, "assumed_pressure_pa": pressure, "ply_mm": PLY_MM,
              "cards": ud.LAMINA, "stacks": stacks, "cases": {}}
    layouts = ("low", "tall", "oval", "split", "tuned")
    for case in (layout+suffix for layout in layouts for suffix in ("-1", "-1.5")):
        alias = {"tall-1": "r3", "tall-1.5": "r3coarse"}.get(case, case)
        folder = directory/case
        if not folder.exists():
            folder = directory/alias
        ref = evidence[case]["shroud"]
        area = areas(folder/"shroud-checked.stl", ref, case.startswith(("split-", "tuned-")))
        mass = {key: sum(area.values())*data["areal_kg_m2"] for key, data in stacks.items() if key != "C8A4"}
        for key, local in (("zoned_carbon", "C12"), ("zoned_hybrid", "C8A4")):
            mass[key] = sum(area[z]*stacks[k]["areal_kg_m2"]
                            for z, k in zip(ZONES, ("C8", "C12", local, local)))
        assert mass["C8"] < mass["zoned_hybrid"] < mass["zoned_carbon"] < mass["C12"]
        report["cases"][case] = dict(checked_sha256=ref["checked_sha256"], area_m2=area,
                                     total_m2=sum(area.values()), net_laminate_kg=mass)
    for layout in layouts:
        m1, m2 = (report["cases"][layout+suffix]["net_laminate_kg"] for suffix in ("-1", "-1.5"))
        assert max(abs(m2[k]/m1[k]-1) for k in m1) < .01
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
