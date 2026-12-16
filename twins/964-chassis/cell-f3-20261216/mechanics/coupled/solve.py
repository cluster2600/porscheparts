"""Soft edge bands on the F3 lower cell under prescribed sill twist."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/"lower_cell"
CELL_SHA = "aead9fcce6ff321bfeb93a317b3ebdb593735f0cdd45e5f9ffe6d22f1a2f2dda"
BASELINE_SHA = "f18ddf86a860228da67e76234f92cd42c873ac1c7316b245de20b26900cee67c"


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def load():
    path = PARENT/"cell.py"
    check(sha256(path.read_bytes()).hexdigest() == CELL_SHA, "Review lower cell changes")
    spec = importlib.util.spec_from_file_location("cell", path)
    cell = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cell)
    return cell


def cases():
    # Recover the divided reference after material repartition before perturbing any modulus.
    yield 38, False, 1, 1
    for pitch, locked in ((38,False), (38,True), (30,False)):
        for lid, divider in ((.01,1), (1,.01), (.01,.01)):
            yield pitch, locked, lid, divider
        if not locked:
            yield pitch, False, .01, None


def key(pitch, locked, divider):
    return f"ported_opening_{int(divider is not None)}_{pitch}_{'fixed' if locked else 'free'}"


def deck(cell, pitch, locked, lid, divider):
    check(lid in (1,.01) and divider in (None,1,.01), "Unsupported band modulus")
    base, points, elements, panels, fixed = cell.deck(pitch, "opening", divider is not None, "ported", locked)
    coordinates = {v:k for k,v in points.items()}
    factors = {"lid": lid}
    if divider is not None:
        factors["divider"] = divider
    parent = set(range(1,len(elements)+1))
    groups = {}
    for name in factors:
        start, stop, _ = panels[name]
        bands, area = [], 0
        for i in range(start,stop+1):
            a, _, c = (coordinates[j] for j in elements[i-1][:3])
            check(not any(a[1] < y < c[1] for y in (-133,133)), "Mesh crosses a band boundary")
            if a[1] >= 133 or c[1] <= -133:
                parent.remove(i)
                bands.append(i)
                area += (c[0]-a[0])*(c[1]-a[1])
        check(abs(area-61*1369) < 1e-4, "Check band area")
        groups[name] = bands
    groups["parent"] = sorted(parent)
    before, rest = base.decode().split("*MATERIAL,NAME=ISO")
    lines = []
    for name, ids in groups.items():
        young = 2.6*cell.G*factors.get(name, 1)
        lines.append("*ELSET,ELSET="+name.upper())
        lines.extend(",".join(map(str,ids[i:i+12])) for i in range(0,len(ids),12))
        lines.extend(["*MATERIAL,NAME="+name.upper(), "*ELASTIC", f"{young:.11g},0.30",
                      f"*SHELL SECTION,ELSET={name.upper()},MATERIAL={name.upper()}", "3."])
    data = (before + "\n".join(lines) + "\n*STEP" + rest.split("*STEP")[1]).encode()
    return data, len(points), fixed, {k:len(v) for k,v in groups.items()}, sha256(base).hexdigest()


def run(root, cell, pitch, locked, lid, divider, replay=False):
    ref = key(pitch,locked,divider)
    path = root/f"{ref}_{lid}_{divider}"
    data, nodes, fixed, groups, digest = deck(cell,pitch,locked,lid,divider)
    inp, dat = path/"model.inp", path/"model.dat"
    if not replay:
        path.mkdir(parents=True)
        inp.write_bytes(data)
        cell.base.run(path)
    check(inp.read_bytes() == data, "Deck mismatch")
    log = (path/"log.txt").read_text()
    check(all(t in log for t in ("CalculiX Version 2.21","Job finished","Using up to 1 cpu"))
          and "*ERROR" not in log and "*WARNING" not in log, "Inspect solver log")
    result = cell.base.parse(dat.read_text(), nodes, fixed, .001, locked)
    # Use the same sill arm for force closure as the baseline.
    result["relative_residuals"][2] = round(result["relative_residuals"][2]*784/163.5, 12)
    check(max(result["relative_residuals"]) < 1e-5, "Check force closure at sill arm")
    print(path.name, result["equivalent_N_m2"], file=sys.stderr, flush=True)
    return {"baseline":ref, "baseline_inp_sha256":digest, "lid_ratio":lid, "divider_ratio":divider,
            "pitch_mm":pitch, "grips_locked":locked, "nodes":nodes, "grips":len(fixed),
            "elements":groups, **result, "inp_sha256":cell.sha(inp), "dat_sha256":cell.sha(dat)}


def change(value, reference):
    return round(100*(value/reference-1), 5)


def study(root, replay=False):
    check(replay or not root.exists(), "Choose a fresh directory")
    cell = load()
    source = PARENT/"result.json"
    check(cell.sha(source) == BASELINE_SHA, "Review reference results")
    baseline = json.loads(source.read_bytes())
    check(baseline["script_sha256"] == CELL_SHA and baseline["image"] == cell.base.IMAGE,
          "Reference provenance changed")
    rows, values = [], {}
    for args in cases():
        row = run(root,cell,*args,replay=replay)
        old = baseline["runs"][row["baseline"]]
        check(old["inp_sha256"] == row["baseline_inp_sha256"] and old["grips"] == row["grips"]
              and old["nodes"] == row["nodes"] and old["elements"] == sum(row["elements"].values()),
              "Changed base mesh or grip locations")
        value = row["equivalent_N_m2"]
        row["change_vs_uniform_pct"] = change(value, old["equivalent_N_m2"])
        if args[2:] == (1,1):
            check(abs(row["change_vs_uniform_pct"]) < .001, "Repartition changed control stiffness")
        else:
            check(row["change_vs_uniform_pct"] < 0, "Unexpected softening result")
        rows.append(row)
        values[args] = value

    gains, refinement = {}, {}
    for pitch in (38,30):
        no_divider = values[pitch,False,.01,None]
        gains[str(pitch)] = {
            "uniform": change(baseline["runs"][key(pitch,False,1)]["equivalent_N_m2"],
                              baseline["runs"][key(pitch,False,None)]["equivalent_N_m2"]),
            "soft_divider": change(values[pitch,False,1,.01],
                                   baseline["runs"][key(pitch,False,None)]["equivalent_N_m2"]),
            "soft_lid": change(values[pitch,False,.01,1], no_divider),
            "soft_lid_and_divider": change(values[pitch,False,.01,.01], no_divider)}
    for label, lid, divider in (("lid",.01,1), ("divider",1,.01), ("both",.01,.01),
                                 ("lid_without_divider",.01,None)):
        refinement[label] = change(values[30,False,lid,divider], values[38,False,lid,divider])
    return {"scope":"Integrated twist of a synthetic C2 lower cell with continuous shell bands.",
            "script_sha256":cell.sha(Path(__file__)), "baseline_script_sha256":CELL_SHA,
            "baseline_result_sha256":BASELINE_SHA, "solver":"CalculiX 2.21", "image":cell.base.IMAGE,
            "theta_rad":.001, "band_width_mm":30.5, "length_mm":cell.LENGTH, "G_MPa":cell.G,
            "nu":.30, "thickness_mm":3, "residual_order":["energy","torque","force"],
            "max_relative_residual":max(max(row["relative_residuals"]) for row in rows),
            "vehicle_stiffness_admitted":False, "joint_stiffness_measured":False,
            "strength_evaluated":False, "manufacturing_authorised":False,
            "divider_gain_free_pct":gains, "change_38_to_30_free_pct":refinement, "runs":rows}


if __name__ == "__main__":
    if len(sys.argv) not in (2,3) or len(sys.argv) == 3 and sys.argv[2] != "--replay":
        sys.exit("Usage: solve.py FRESH_RAW_DIRECTORY [--replay]")
    print(json.dumps(study(Path(sys.argv[1]), len(sys.argv) == 3), indent=2, allow_nan=False))
