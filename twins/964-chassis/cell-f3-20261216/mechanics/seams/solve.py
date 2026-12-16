"""Vary the in-plane and bending compliance of narrow edge strips in the F3 ideal tunnel."""
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PINS = {
    "../finite/solve.py": "f4d72c09659adc37fbb7ce2378948ceda7a13c198e4e9c16a731f892687679bc",
    "../finite/result.json": "5abf370dd67bac2a59175d88811e738c1b16ed778c41f4f7ac6edd8c751f8a06",
    "../../interfaces.json": "1fed42b1c0b820faa320653a349fa71bd4c1ba4443f9e730366bddc46fb61520",
}
WIDTH = 30.5


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def preflight():
    for name, digest in PINS.items():
        check(sha256((HERE / name).read_bytes()).hexdigest() == digest, "Reassess F3 inputs")
    authority = json.loads((HERE / "../../interfaces.json").read_bytes())
    check(not authority["functional_geometry_admitted"] and authority["source_to_scan_transform"] is None,
          "Reassess registration")
    spec = importlib.util.spec_from_file_location("finite", HERE / "../finite/solve.py")
    source = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(source)
    old = json.loads((HERE / "../finite/result.json").read_bytes())
    check(old["G_MPa"] == source.parameters() and old["max_relative_residual"] < 1e-5
          and old["image"] == source.IMAGE and not old["strength_evaluated"], "Reassess reference")
    return source, old


def deck(source, case, size, locked, lid, divider):
    """Partition the existing mesh along the aperture Y limits without moving any nodes."""
    check(case in ("opening", "opening_divider", "closed") and 0 < lid <= 1, "Unknown lid")
    check((divider is not None) == (case == "opening_divider") and
          (divider is None or 0 < divider <= 1), "Unknown divider")
    base, n, m, area, bc = source.deck(case, size, source.THETA, locked)
    head, body = base.decode().split("*MATERIAL,NAME=ISO")
    end = body.split("*STEP")[1]
    node_text, element_text = head.split("*ELEMENT,TYPE=S8R,ELSET=ALLE\n")
    points = {}
    for line in node_text.split("*NODE,NSET=ALLN\n")[1].splitlines():
        i, x, y, z = line.split(",")
        points[int(i)] = float(x), float(y), float(z)
    factors = {"PARENT": 1., "LID": lid}
    if divider is not None:
        factors["DIVIDER"] = divider
    groups = {name: [] for name in factors}
    areas = dict.fromkeys(groups, 0.)
    for row in element_text.splitlines():
        e, *ids = map(int, row.split(","))
        a, b, c, d = [points[i] for i in ids[:4]]
        group = "PARENT"
        if a[2] == d[2] and a[2] in (295.5, 462.5):
            check(not any(a[1] < y < d[1] for y in (-133,133)), "Straddled strip edge")
            if a[1] >= 133 or d[1] <= -133:
                group = "LID" if a[2] == 462.5 else "DIVIDER"
        groups[group].append(e)
        areas[group] += math.dist(a,b) * math.dist(a,d)
    check(abs(sum(areas.values()) - area) < 1e-3 and sum(map(len, groups.values())) == m,
          "Incomplete partition")
    lines = []
    for name, factor in factors.items():
        if name != "PARENT":
            check(abs(areas[name] - 2*1369*WIDTH) < 1e-3, "Check edge area")
        ids = groups[name]
        lines.append("*ELSET,ELSET="+name)
        lines.extend(",".join(map(str, ids[i:i+12])) for i in range(0,len(ids),12))
        young = 2*(1+source.NU)*source.parameters()*factor
        lines += ["*MATERIAL,NAME="+name, "*ELASTIC", f"{young:.11g},{source.NU}",
                  f"*SHELL SECTION,ELSET={name},MATERIAL={name}", "3."]
    data = (head + "\n".join(lines) + "\n*STEP" + end).encode()
    return data, n, m, bc, {name: round(v) for name, v in areas.items()}


def evaluate(root, source, case, size, locked, lid, divider, replay=False):
    label = f"{case}_{size}_{'locked' if locked else 'free'}_{lid}_{divider}"
    p = root / label
    data, n, m, bc, areas = deck(source, case, size, locked, lid, divider)
    inp, dat = p / "model.inp", p / "model.dat"
    if not replay:
        p.mkdir(parents=True)
        inp.write_bytes(data)
        source.run(p)
    check(inp.read_bytes() == data, "Input deck changed")
    log = (p / "log.txt").read_text()
    check(all(k in log for k in ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
          and "*ERROR" not in log and "*WARNING" not in log, "Invalid solver log")
    result = source.parse(dat.read_text(), n, bc, source.THETA, locked)
    print(label, result["equivalent_N_m2"], file=sys.stderr, flush=True)
    return {"case":case,"pitch_mm":size,"axially_locked":locked,"lid_ratio":lid,
            "divider_ratio":divider,"nodes":n,"elements":m,"area_mm2":areas,
            **result,"inp_sha256":source.sha(inp),"dat_sha256":source.sha(dat)}


def cases():
    yield ("closed",24,False,.1,None)
    yield ("opening_divider",24,False,1,1)
    for size in (24,15):
        for locked in (False,True):
            for lid, divider in ((.01,1), (1,.01), (.01,.01), (1,1)):
                if (size,locked,lid,divider) == (24,False,1,1):
                    continue
                yield ("opening_divider",size,locked,lid,divider)
            if size == 24:
                for lid, divider in ((.1,1),(1,.1),(.1,.1)):
                    yield ("opening_divider",size,locked,lid,divider)


def study(root, replay=False):
    source, old = preflight()
    check(replay or not root.exists(), "Choose a new raw directory")
    # Thin-wall closed tube with a piecewise-constant shear modulus.
    bredt = old["closed_Bredt_N_m2"] * 1182 / (1182 + 2*WIDTH*(1/.1 - 1))
    records = {}
    for args in cases():
        row = evaluate(root, source, *args, replay=replay)
        case, pitch, locked, lid, divider = args
        value = row["equivalent_N_m2"]
        if case == "closed":
            check(abs(value / bredt - 1) < .01, "Closed heterogeneous control failed")
        elif pitch == 24 and lid == divider == 1:
            mode = "locked" if locked else "free"
            baseline = old["runs"][f"opening_divider_24_{mode}"]
            check(abs(value / baseline["equivalent_N_m2"] - 1) < 1e-5, "Reference changed")
        records[args] = row

    changes = {}
    for locked in (False, True):
        def rigidity(size, lid, divider):
            return records["opening_divider", size, locked, lid, divider]["equivalent_N_m2"]

        mode = "locked" if locked else "free"
        changes[mode] = {}
        for name, lid, divider in (("stiff",1,1), ("lid",.01,1), ("divider",1,.01), ("both",.01,.01)):
            coarse = rigidity(24, lid, divider)
            fine = rigidity(15, lid, divider)
            if name != "stiff":
                middle = rigidity(24, max(.1,lid), max(.1,divider))
                check(coarse < middle < rigidity(24,1,1), "Unexpected trend at intermediate modulus")
            if name in ("lid","divider"):
                for pitch in (24,15):
                    check(rigidity(pitch,.01,.01) < rigidity(pitch,lid,divider) < rigidity(pitch,1,1),
                          "Unexpected stiffness ordering")
            changes[mode][name] = {
                "change_24_to_15_pct": round(100*(fine/coarse - 1), 4),
                "change_vs_stiff_at_15_pct": round(100*(fine/rigidity(15,1,1) - 1), 4)}
    rows = list(records.values())
    return {"scope": "Ideal F3 tunnel. Continuous compliant bands, assumed moduli only.",
            "script_sha256": source.sha(Path(__file__)), "pins": PINS, "inputs_sha256": source.INPUT_SHA,
            "solver": "CalculiX 2.21", "image": source.IMAGE, "G_MPa": source.parameters(),
            "nu": source.NU, "theta_rad": source.THETA, "length_mm": 1369, "band_width_mm": WIDTH,
            "closed_heterogeneous_Bredt_N_m2": bredt, "sensitivity": changes,
            "residual_order": old["residual_order"], "residual_limit": 1e-5,
            "max_relative_residual": max(max(row["relative_residuals"]) for row in rows),
            "vehicle_torsion_Nm_per_degree": None, "strength_evaluated": False,
            "joint_stiffness_measured": False, "manufacturing_authorised": False, "runs": rows}


if __name__ == "__main__":
    if len(sys.argv) not in (2,3) or len(sys.argv) == 3 and sys.argv[2] != "--replay":
        sys.exit("Usage: solve.py FRESH_RAW_DIRECTORY [--replay]")
    print(json.dumps(study(Path(sys.argv[1]), len(sys.argv) == 3), indent=2, allow_nan=False))
