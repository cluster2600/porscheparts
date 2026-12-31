#!/usr/bin/env python3
"""Tables of the buckling study of the carrier steel concept, by plan.json.

    summarise.py --work WORK/runs --plate WORK/plate/plate-check.json
        copy the run records to results/ and write results/summary.json, RESULTS.md and the list in README.md
    summarise.py --check
        rebuild the summary and the page from results/ and compare them with the committed ones

The run script (buckle_model.py) reads the buckling factors and where the first mode is largest, and
records them per run. This script was written after the plan was frozen. It opens no solver output:
everything it reports follows from the run records and from the flat-plate check, by the rules of the
plan. Neither mode needs a solver or an extra package.

Concept study only. A buckling factor of the ideal elastic model is not a collapse load. No fit,
strength, fatigue or manufacturing claim follows from a number here.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "steel-concept-20261230"
LOADS = BASE / "loads-v2.json"
RESULTS = HERE / "results"
REUSED = ("shellfe.py", "carrier_model.py")
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
BOUNDS = ("nominal", "max")
BOUND_TEXT = {"nominal": "nominal", "max": "highest"}
JOB_SETTINGS = ("name", "variant", "level", "pad_blend", "t", "edge_depth", "size", "load", "modes", "accuracy")
REFERENCE = "t3_d40"            # plan.json, comparisons.candidates
NOT_CONVERGED = "†"
MARKS = ("<!-- in-short:begin -->", "<!-- in-short:end -->")
# The senses of the unit loads. The left mount holds the bar along its length; the right mount is free along it.
UNIT_TEXT = {"FY+": "1 kN down", "FY-": "1 kN up", "FZ+": "1 kN front to back", "FZ-": "1 kN back to front",
             "FX+": "1 kN along the bar, towards the free mount", "FX-": "1 kN along the bar, towards the held mount",
             "MZ+": "1 kN·m about the crank direction, left mount pressed down",
             "MZ-": "1 kN·m about the crank direction, right mount pressed down"}


def sig(x, digits: int = 6):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return float(f"{x:.{digits}g}")


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path: Path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def text_of(data, compact: bool = False) -> str:
    if compact:
        return json.dumps(data, separators=(",", ":"), ensure_ascii=False) + "\n"
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


def fingerprint(job: dict, stamp: dict) -> str:
    """As buckle_model.fingerprint: SHA-256 of the source hashes, the plan, the loads, the tools and the settings of a run."""
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in JOB_SETTINGS}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def runs_file(level: str) -> Path:
    return RESULTS / f"runs-{level}.json"


def lowest(record: dict | None):
    """The factor of a run: the lowest of its six (plan.json, reading.factor)."""
    return min(record["factors"]) if record and record.get("status") == "ok" else None


def change(before: float, after: float) -> float:
    return abs(after - before) / abs(after)


def sign_sets(case: dict) -> list[dict]:
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    return [dict(zip(flips, signs)) for signs in itertools.product((1, -1), repeat=len(flips))]


def tail(sign: dict) -> str:
    return "".join(f"{c}{'+' if s > 0 else '-'}" for c, s in sign.items()) or "as_given"


def lower_bound(cloads: list, alone: dict, unit_value: dict, component_of: dict):
    """One over the sum, over the components, of the component over the load at which the model buckles under that
    component alone in the same sense (plan.json, criteria.combined_loads)."""
    total = 0.0
    for kind, dof, value in cloads:
        c = component_of[(kind, dof)]
        factor = alone.get(f"{c}{'+' if value * unit_value[c] > 0 else '-'}")
        if factor is None:
            return None
        total += abs(value) / (factor * abs(unit_value[c]))
    return 1 / total


def quoted(entry: dict | None, fine: str) -> bool:
    """A factor is quoted when its run ran and, for a load case, does not lie below its lower bound."""
    return bool(entry and entry["factor"][fine] is not None and (entry["kind"] == "unit" or entry["consistent"][fine] is True))


# --- from the committed files alone ------------------------------------------------------------

def runs_block(plan: dict, records: dict, stamp: dict) -> dict:
    rows = []
    for variant in plan["variants"]:
        for level, mesh in plan["mesh"]["levels"].items():
            mine = [r for r in records.values() if r["variant"] == variant and r["level"] == level]
            ok = [r for r in mine if r.get("status") == "ok"]
            row = {"variant": variant, "level": level, "size_mm": mesh["size_mm"], "runs": len(mine), "ok": len(ok)}
            if ok:
                row.update({"nodes": ok[0]["nodes"], "elements": ok[0]["elements"],
                            "min_element_quality_sicn": sig(ok[0]["min_element_quality_sicn"], 3),
                            "same_mesh_in_every_run": len({(r["nodes"], r["elements"]) for r in ok}) == 1,
                            "rigid_nodes": ok[0]["rigid_nodes"], "solve_s": round(sum(r["solve"]["wall_s"] for r in ok), 1)})
            rows.append(row)
    every = list(records.values())
    ok = [r for r in every if r.get("status") == "ok"]
    return {"total": len(every), "ok": len(ok), "failed": [r["name"] for r in every if r.get("status") != "ok"],
            "fingerprints_follow_from_the_stamp": all(fingerprint(r, stamp) == r.get("fingerprint") and r.get("stamp") == stamp
                                                      for r in every),
            "factors_per_run": sorted({len(r["factors"]) for r in ok}),
            "runs_with_a_factor_that_is_not_positive": sum(any(f <= 0 for f in r["factors"]) for r in ok),
            "runs_whose_first_factor_is_not_the_lowest": sum(r["factors"][0] != min(r["factors"]) for r in ok),
            "blocks_in_result_file": sorted({r["first_mode"]["blocks_in_result_file"] for r in ok}),
            "rows": rows}


def plate_block(plate: dict, plan: dict) -> dict:
    """The flat plate against its closed form, for each sheet thickness and both mesh sizes (criteria.flat_plate)."""
    rule, material = plan["criteria"]["flat_plate"], plan["model"]["material"]
    rows, met = [], {}
    for row in plate["rows"]:
        t, b = row["t_mm"], row["width_mm"]
        exact = 4 * math.pi ** 2 * material["E_MPa"] * t ** 3 / (12 * (1 - material["nu"] ** 2)) / b ** 2
        ratio = row["factors"][0] / exact
        rows.append({"t_mm": t, "width_mm": b, "size_mm": row["size_mm"], "level": row["level"], "nodes": row["nodes"],
                     "elements": row["elements"], "edge_load_N_per_mm": sig(row["load_N"] / b, 6),
                     "closed_form_N_per_mm": sig(exact, 6), "first_factor": sig(row["factors"][0], 6),
                     "first_over_closed_form": sig(ratio, 4)})
        if row["level"] == rule["at_level"]:
            met[f"t{t:g}"] = bool(abs(ratio - 1) <= rule["first_factor_within"])
    wanted = sorted({f"t{v['t']:g}" for v in plan["variants"].values()})
    return {"limit": rule["first_factor_within"], "judged_at_level": rule["at_level"],
            "width_over_thickness": plan["flat_plate"]["width_over_thickness"], "rows": rows,
            "met": {key: bool(met.get(key, False)) for key in wanted},
            "same_as_the_verdict_of_the_check": met == plate["met"]}


def case_cell(case: dict, bound: str, rows: dict, values: dict, unit_value: dict, fine: str) -> dict:
    """The factor of a load case at one load level: the smallest over its combinations of signs (reading.load_case_factor).
    A case with one component is the unit load in the same sense, scaled (loads.single_component_cases)."""
    parts = {c: case[COMPONENT[c]][bound] for c in UNIT if case.get(COMPONENT[c], {}).get(bound)}
    out = {"components": list(parts), "run_for_this_case": len(parts) >= 2, "factor": None, "converged": False}
    found = []
    for sign in sign_sets(case):
        if len(parts) >= 2:
            label = f"{case['name']}__{bound}__{tail(sign)}"
            if quoted(rows.get(label), fine):
                found.append((values[label][fine], label))
        elif len(parts) == 1:
            (c, v), = parts.items()
            value = v * sign.get(c, 1)
            label = f"{c}{'+' if value * unit_value[c] > 0 else '-'}"
            if quoted(rows.get(label), fine):
                found.append((values[label][fine] * abs(unit_value[c]) / abs(value), label))
    if found:
        factor, label = min(found, key=lambda item: item[0])
        out.update({"factor": sig(factor, 4), "converged": rows[label]["converged"], "from_run": label})
    return out


def build(plan: dict, loads: dict, docs: dict, plate: dict, hashes: dict) -> dict:
    levels = list(plan["mesh"]["levels"])
    coarse, fine = levels[0], levels[-1]
    stamp = docs[coarse]["stamp"]
    crit = plan["criteria"]
    records, by = {}, {}
    for level in levels:
        for record in docs[level]["runs"]:
            records[record["name"]] = record
            by.setdefault((record["variant"], record["level"]), {})[record["load"]["label"]] = record
    unit_value, component_of = {}, {}
    for record in records.values():
        this = record["load"]
        if this["kind"] == "unit" and this["sense"] == 1:
            kind, dof, value = this["cloads"][0]
            unit_value[this["unit"]], component_of[(kind, dof)] = value, this["unit"]

    factors, raw = {}, {}
    for variant in plan["variants"]:
        pairs = {label: {level: by.get((variant, level), {}).get(label) for level in levels}
                 for label in by.get((variant, coarse), {})}
        values = {label: {level: lowest(pair[level]) for level in levels} for label, pair in pairs.items()}
        rows = {}
        for label, pair in pairs.items():
            this, f = pair[coarse]["load"], values[label]
            both = f[coarse] is not None and f[fine] is not None
            entry = {"kind": this["kind"], "factor": {level: sig(f[level], 5) for level in levels},
                     "change": sig(change(f[coarse], f[fine]), 3) if both else None,
                     "converged": bool(both and change(f[coarse], f[fine]) < crit["convergence"]["factor_change_below"])}
            if this["kind"] == "case":
                entry.update({"case": this["case"], "bound": this["bound"], "signs": this["signs"]})
                bound = {level: lower_bound(this["cloads"], {k: v[level] for k, v in values.items()}, unit_value, component_of)
                         for level in levels}
                known = {level: f[level] is not None and bound[level] is not None for level in levels}
                entry["lower_bound"] = {level: sig(bound[level], 5) for level in levels}
                entry["over_lower_bound"] = {level: sig(f[level] / bound[level], 4) if known[level] else None for level in levels}
                entry["consistent"] = {level: bool(f[level] >= bound[level] * (1 - crit["combined_loads"]["tolerance"]))
                                       if known[level] else None for level in levels}
            else:
                entry.update({"unit": this["unit"], "sense": this["sense"]})
            mode = {level: (pair[level] or {}).get("first_mode") for level in levels}
            entry["first_mode"] = {"part": {level: mode[level]["part"] if mode[level] else None for level in levels},
                                   "at_flat_mm": mode[fine]["at_flat_mm"] if mode[fine] else None}
            rows[label] = entry
        factors[variant], raw[variant] = rows, values
    for variant, rows in factors.items():
        for label, entry in rows.items():
            ours = factors.get(REFERENCE, {}).get(label)
            both = quoted(entry, fine) and entry["converged"] and quoted(ours, fine) and ours["converged"]
            entry["ratio_to_reference"] = sig(raw[variant][label][fine] / raw[REFERENCE][label][fine], 4) if both else None

    convergence = {}
    for variant, rows in factors.items():
        pairs = {label: entry for label, entry in rows.items() if entry["change"] is not None}
        worst = max(pairs, key=lambda label: pairs[label]["change"]) if pairs else None
        convergence[variant] = {
            "factors": len(pairs), "converged": sum(entry["converged"] for entry in pairs.values()),
            "largest_change": pairs[worst]["change"] if worst else None, "largest_change_at": worst,
            "not_converged": [{"load": label, "factor": entry["factor"][fine], "change": entry["change"]}
                              for label, entry in pairs.items() if not entry["converged"]],
            "not_compared": [label for label, entry in rows.items() if entry["change"] is None]}

    checked = [{"variant": variant, "load": label, "level": level, "over_lower_bound": entry["over_lower_bound"][level],
                "consistent": entry["consistent"][level]}
               for variant, rows in factors.items() for label, entry in rows.items() if entry["kind"] == "case"
               for level in levels]
    known = [item for item in checked if item["consistent"] is not None]
    bound_block = {"tolerance": crit["combined_loads"]["tolerance"], "runs_of_a_load_case": len(checked), "checked": len(known),
                   "smallest_factor_over_its_bound": min(known, key=lambda item: item["over_lower_bound"]) if known else None,
                   "largest_factor_over_its_bound": max(known, key=lambda item: item["over_lower_bound"]) if known else None,
                   "inconsistent": [item for item in known if not item["consistent"]],
                   "not_checked": [item for item in checked if item["consistent"] is None]}

    cases, tiers = {}, {}
    for case in loads["cases"]:
        cases[case["name"]] = {"tier": case["tier"], **{
            bound: {variant: case_cell(case, bound, factors[variant], raw[variant], unit_value, fine)
                    for variant in plan["variants"]} for bound in BOUNDS}}
        tiers.setdefault(case["tier"], []).append(case["name"])
    tier_block = {}
    for tier, names in tiers.items():
        tier_block[tier] = {}
        for bound in BOUNDS:
            tier_block[tier][bound] = {}
            for variant in plan["variants"]:
                usable = [(cases[name][bound][variant]["factor"], name) for name in names
                          if cases[name][bound][variant]["converged"] and cases[name][bound][variant]["factor"] is not None]
                best = min(usable, key=lambda item: item[0]) if usable else (None, None)
                tier_block[tier][bound][variant] = {
                    "factor": best[0], "case": best[1],
                    "left_out": [name for name in names if not cases[name][bound][variant]["converged"]]}
    below_one = [{"variant": variant, "case": name, "bound": bound, "factor": row[bound][variant]["factor"],
                  "converged": row[bound][variant]["converged"]}
                 for name, row in cases.items() for bound in BOUNDS for variant in plan["variants"]
                 if row[bound][variant]["factor"] is not None and row[bound][variant]["factor"] < 1]

    parts, same, seen = {}, 0, 0
    for rows in factors.values():
        for entry in rows.values():
            part = entry["first_mode"]["part"]
            if part[fine] is None:
                continue
            seen += 1
            parts[part[fine]] = parts.get(part[fine], 0) + 1
            same += part[coarse] == part[fine]

    return {
        "schema": "993-eng-carrier-steel-concept-buckling-summary/1",
        "generated_by": "parts/993-eng-carrier-0001/source/steel-concept-buckling-20261231/summarise.py",
        "part_id": plan["part_id"], "part_number": plan["part_number"], "safety_class": plan["safety_class"],
        "catalogue_status": plan["catalogue_status"],
        "what_this_is": "Concept study on assumed and photo-estimated interfaces. Buckling factors of the ideal elastic "
                        "model, which are not collapse loads. No fit, strength, fatigue or manufacturing claim",
        "physical_validation": False, "strength_pass": None, "manufacturing_authorized": False,
        "buckling_criterion_registered": False,
        "plan_sha256": stamp["plan_sha256"], "plan_is_the_file_as_it_is": stamp["plan_sha256"] == hashes["plan.json"],
        "loads_sha256": stamp["loads_sha256"], "loads_are_the_file_as_it_is": stamp["loads_sha256"] == hashes["loads"],
        "solver": stamp["solver"], "mesher": stamp["mesher"], "sources_sha256": stamp["sources_sha256"],
        "sources_are_the_files_as_they_are": {name: digest == hashes.get(name)
                                              for name, digest in stamp["sources_sha256"].items()},
        "same_stamp_at_both_levels": all(docs[level]["stamp"] == stamp for level in levels),
        "levels": levels, "unit_loads": unit_value,
        "runs": runs_block(plan, records, stamp), "flat_plate": plate_block(plate, plan),
        "flat_plate_ran_with_the_stamp_of_the_runs": plate["stamp"] == stamp,
        "lower_bound": bound_block, "convergence": convergence, "factors": factors,
        "load_cases": cases, "tiers": tier_block, "below_one": below_one,
        "first_mode": {"runs": seen, "by_part": parts, "same_part_at_both_levels": same},
    }


def current_hashes() -> dict:
    out = {"plan.json": sha256(HERE / "plan.json"), "buckle_model.py": sha256(HERE / "buckle_model.py"), "loads": sha256(LOADS)}
    out.update({name: sha256(BASE / name) for name in REUSED})
    return out


def from_committed() -> tuple[dict, str]:
    """Summary and page rebuilt from the committed files alone."""
    plan, loads = load(HERE / "plan.json"), load(LOADS)
    docs = {level: load(runs_file(level)) for level in plan["mesh"]["levels"]}
    summary = build(plan, loads, docs, load(RESULTS / "plate-check.json"), current_hashes())
    return summary, page(summary, plan, loads)


# --- the page ---------------------------------------------------------------------------------

def short_list(text: str) -> list[str]:
    """The list the page starts with: the items of its section "In short"."""
    lines = text.split("\n")
    start = lines.index("## In short") + 1
    end = next(i for i in range(start, len(lines)) if lines[i].startswith("## "))
    return [line for line in lines[start:end] if line.startswith("- ")]


def readme_with(readme: str, text: str) -> str:
    """README.md with that list between its two marks, so that the README quotes no number of its own."""
    head, rest = readme.split(MARKS[0], 1)
    return head + MARKS[0] + "\n\n" + "\n".join(short_list(text)) + "\n\n" + MARKS[1] + rest.split(MARKS[1], 1)[1]


def num(x, digits: int = 3) -> str:
    if x is None:
        return "—"
    if x == 0:
        return "0"
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    return f"{x:.{digits}g}"


def pct(x, digits: int = 1) -> str:
    return "—" if x is None else f"{100 * x:.{digits}f} %"


def table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows] + [""]


def tag(plan: dict, variant: str) -> str:
    v = plan["variants"][variant]
    return f"{v['t']:g}/{v['edge_depth']:g}"


def case_text(name: str) -> str:
    return name.replace("_", " ")


def load_text(label: str, entry: dict) -> str:
    if entry["kind"] == "unit":
        return UNIT_TEXT[label]
    signs = " ".join(f"{c}{'+' if s > 0 else '−'}" for c, s in entry["signs"].items())
    return f"{case_text(entry['case'])}, {BOUND_TEXT[entry['bound']]} load" + (f", {signs}" if signs else "")


def factor_cell(entry: dict | None, fine: str) -> str:
    if not entry or entry["factor"][fine] is None:
        return "—"
    text = num(entry["factor"][fine]) + ("" if entry["converged"] else " " + NOT_CONVERGED)
    if entry["kind"] == "case" and entry["consistent"][fine] is not True:
        return text + " (not quoted)"
    return text + (f" ({num(entry['ratio_to_reference'])})" if entry["ratio_to_reference"] is not None else "")


def page(summary: dict, plan: dict, loads: dict) -> str:
    runs, plate, conv, bound = summary["runs"], summary["flat_plate"], summary["convergence"], summary["lower_bound"]
    factors, cases, tiers = summary["factors"], summary["load_cases"], summary["tiers"]
    if not all(plate["met"].values()):
        # The plan says that no factor is quoted for such a thickness; the tables below have no layout for that.
        raise SystemExit("the flat plate missed its limit for a thickness: this page is not written for that case")
    variants = list(plan["variants"])
    coarse, fine = summary["levels"][0], summary["levels"][-1]
    rule = plan["criteria"]["convergence"]["factor_change_below"]
    labels = list(next((rows for rows in factors.values() if rows), {}))
    out = ["# Results of the buckling study of the steel concept — 31 December 2026", "",
           "> [!CAUTION]",
           "> Concept study only. No specimen of 993 115 021 53 has been measured, the interfaces are",
           "> assumptions and photo estimates, and sheet thickness and edge depth are choices of the",
           "> concept. A buckling factor here is that of the ideal elastic model: a sheet that is perfectly",
           "> flat and straight and never yields. It is not a collapse load, and no buckling criterion is",
           "> registered for this part. Nothing below supports fit, strength, fatigue life or manufacture.", "",
           "This page is written by [summarise.py](summarise.py) from the run records of the two mesh levels",
           f"([{coarse}](results/runs-{coarse}.json), [{fine}](results/runs-{fine}.json)) and from",
           "[results/plate-check.json](results/plate-check.json).",
           f"The plan was frozen first: [plan.json](plan.json), SHA-256 `{summary['plan_sha256']}`.", "",
           "A candidate is named by its sheet thickness and the depth of its folded edges, in mm: 4/50 is 4 mm sheet",
           "with edges 50 mm deep, measured from the middle of the web. A factor is the multiple of a load at which the",
           "ideal elastic model buckles. Of the six factors computed in a run the lowest is given, at the fine level.",
           "The left mount holds the bar along its length; the right mount is free along it.", "",
           f"- {NOT_CONVERGED} the factor changed by {pct(rule, 0)} or more from the coarse to the fine level: reported, and left "
           "out of the smallest factor of a tier and of every ratio.", ""]

    in_short = len(out)         # the section "In short" is written last and put here

    # What ran
    out += ["## What ran", "",
            f"- {runs['total']} runs with {summary['solver']} on meshes from {summary['mesher']}; {len(runs['failed'])} failed"
            + (f" ({', '.join(runs['failed'])})." if runs["failed"] else "."),
            f"- Factors per run: {', '.join(str(n) for n in runs['factors_per_run'])}. Runs with a factor that is not positive: "
            f"{runs['runs_with_a_factor_that_is_not_positive']}. Runs whose first factor is not the lowest: "
            f"{runs['runs_whose_first_factor_is_not_the_lowest']}.", ""]
    rows = []
    for variant in variants:
        pair = [row for row in runs["rows"] if row["variant"] == variant]
        if not all("nodes" in row for row in pair):
            rows.append([tag(plan, variant)] + ["—"] * 5)
            continue
        rows.append([tag(plan, variant), " / ".join(f"{row['nodes']:,}" for row in pair),
                     " / ".join(f"{row['elements']:,}" for row in pair),
                     " / ".join(num(row["min_element_quality_sicn"], 2) for row in pair),
                     " / ".join(f"{row['ok']} of {row['runs']}" for row in pair),
                     " / ".join(f"{row['solve_s']:.0f}" for row in pair)])
    out += [f"Per candidate, at the {coarse} / the {fine} level ("
            + " and ".join(f"{mesh['size_mm']:g}" for mesh in plan["mesh"]["levels"].values()) + " mm):", ""]
    out += table(["Candidate", "Nodes", "Elements", "Worst element quality", "Runs that ran", "Solver time, s"], rows)

    # Checks
    out += ["## Independent checks", "",
            f"A square plate {plate['width_over_thickness']} thicknesses wide, simply supported on its four edges and pressed "
            "evenly on two opposite edges, against the closed form (four times π² times the bending stiffness over the width "
            "squared):", ""]
    out += table(["Sheet, mm", "Width, mm", "Mesh size, mm", "Level", "Nodes", "Closed form, N/mm", "First factor over the closed form"],
                 [[f"{row['t_mm']:g}", f"{row['width_mm']:g}", f"{row['size_mm']:g}", row["level"], f"{row['nodes']:,}",
                   num(row["closed_form_N_per_mm"], 4), f"{row['first_over_closed_form']:.3f}"] for row in plate["rows"]])
    out += [f"The limit of the plan is {pct(plate['limit'], 0)} at the {plate['judged_at_level']} level. "
            + " ".join(f"{float(key[1:]):g} mm sheet: {'met' if ok else 'not met'}." for key, ok in plate["met"].items()), "",
            "Lower bound for combined loads. The loads at which a linear model buckles enclose a convex region, so the factor of "
            "a load case with several components cannot be below one over the sum, over its components, of the component over "
            "the load at which the model buckles under that component alone, in the same sense.", ""]
    least, most = bound["smallest_factor_over_its_bound"], bound["largest_factor_over_its_bound"]
    out += [f"- {bound['checked']} of {bound['runs_of_a_load_case']} runs of a load case were set against that bound, at both levels."
            + (f" Factor over bound: from {num(least['over_lower_bound'], 4)} ({tag(plan, least['variant'])}, "
               f"{load_text(least['load'], factors[least['variant']][least['load']])}, {least['level']} level) to "
               f"{num(most['over_lower_bound'], 4)}." if least else ""),
            f"- Below the bound by more than {pct(bound['tolerance'], 0)}, and so not quoted: "
            + ("; ".join(f"{tag(plan, item['variant'])}, {load_text(item['load'], factors[item['variant']][item['load']])}, "
                         f"{item['level']} level ({num(item['over_lower_bound'], 4)})" for item in bound["inconsistent"]) + "."
               if bound["inconsistent"] else "none."), ""]

    # Convergence
    total = sum(state["factors"] for state in conv.values())
    good = sum(state["converged"] for state in conv.values())
    out += ["## Convergence from the coarse to the fine level", ""]
    out += table(["Candidate", "Factors", f"Changed by less than {pct(rule, 0)}", "Largest change", "Under"],
                 [[tag(plan, variant), str(state["factors"]), str(state["converged"]), pct(state["largest_change"], 2),
                   load_text(state["largest_change_at"], factors[variant][state["largest_change_at"]])
                   if state["largest_change_at"] else "—"] for variant, state in conv.items()])
    missed = [f"{tag(plan, variant)}, {load_text(item['load'], factors[variant][item['load']])} ({pct(item['change'])})"
              for variant, state in conv.items() for item in state["not_converged"]]
    out += ["- Not converged: " + ("; ".join(missed) + "." if missed else "none."), ""]

    # Unit loads
    out += ["## Unit loads", "",
            f"Factor on each unit load in each sense and, in brackets, its ratio to that of {tag(plan, REFERENCE)}. "
            "A ratio is given when both factors are converged. A factor of 30 on 1 kN is a load of 30 kN.", ""]
    out += table(["Unit load"] + [tag(plan, variant) for variant in variants],
                 [[UNIT_TEXT[label]] + [factor_cell(factors[variant].get(label), fine) for variant in variants]
                  for label in labels if label in UNIT_TEXT])

    # Load cases
    out += ["## Load cases", "",
            "The load cases of the study of 30 December ([loads-v2.json](../steel-concept-20261230/loads-v2.json)). "
            "The factor of a case is the smallest over the combinations of signs the case asks for. "
            "A case with one component is not run: its factor is that of the unit load in the same sense, scaled. "
            "A factor below 1 is in bold: the ideal model buckles before the load of the case is reached.", ""]
    for level in BOUNDS:
        rows = []
        for name, row in cases.items():
            line = [case_text(name), row["tier"], "run" if next(iter(row[level].values()))["run_for_this_case"] else "scaled"]
            for variant in variants:
                cell = row[level][variant]
                if cell["factor"] is None:
                    line.append("—")
                    continue
                text = num(cell["factor"]) + ("" if cell["converged"] else " " + NOT_CONVERGED)
                line.append(f"**{text}**" if cell["factor"] < 1 else text)
            rows.append(line)
        out += [f"### {BOUND_TEXT[level].capitalize()} load", ""]
        out += table(["Case", "Tier", "Run or scaled"] + [tag(plan, variant) for variant in variants], rows)
    out += ["Smallest factor of each tier, with its case. A factor that is not converged is left out:", ""]
    rows = []
    for tier, block in tiers.items():
        for level in BOUNDS:
            rows.append([tier, BOUND_TEXT[level]] + [
                f"{num(block[level][variant]['factor'])} ({case_text(block[level][variant]['case'])})"
                if block[level][variant]["factor"] is not None else "—" for variant in variants])
    out += table(["Tier", "Load"] + [tag(plan, variant) for variant in variants], rows)
    below = summary["below_one"]
    out += ["- Load cases with a factor below 1: "
            + ("; ".join(f"{tag(plan, item['variant'])}, {case_text(item['case'])}, {BOUND_TEXT[item['bound']]} load "
                         f"({num(item['factor'])}{'' if item['converged'] else ' ' + NOT_CONVERGED})" for item in below) + "."
               if below else "none."), ""]

    # Every run of a load case
    out += ["## Every run of a load case", "",
            f"Factor of every run and, in brackets, its ratio to that of {tag(plan, REFERENCE)}. After the load level, the "
            "components the case runs in both senses: + is the sense the case gives, − the opposite one.", ""]
    out += table(["Run"] + [tag(plan, variant) for variant in variants],
                 [[load_text(label, next(rows[label] for rows in factors.values() if label in rows))]
                  + [factor_cell(factors[variant].get(label), fine) for variant in variants]
                  for label in labels if label not in UNIT_TEXT])

    # Where
    first = summary["first_mode"]
    out += ["## Where the first mode is largest", "",
            f"By the position before the bar is bent. Over the {first['runs']} runs at the fine level the first mode is largest "
            + ", ".join(f"in the {part} in {count}" for part, count in sorted(first["by_part"].items())) + ". "
            f"The coarse level gives the same part of the sheet in {first['same_part_at_both_levels']} of them.",
            "Under the unit loads, with the distance from the middle of the bar in mm and the side:", ""]
    rows = []
    for label in labels:
        if label not in UNIT_TEXT:
            continue
        line = [UNIT_TEXT[label]]
        for variant in variants:
            entry = factors[variant].get(label)
            at = entry and entry["first_mode"]["at_flat_mm"]
            line.append(f"{entry['first_mode']['part'][fine]}, {abs(at[0]):.0f} {'left' if at[0] < 0 else 'right'}" if at else "—")
        rows.append(line)
    out += table(["Unit load"] + [tag(plan, variant) for variant in variants], rows)

    out += ["## What this does not show", "", plan["limits"], ""]

    # In short
    short = ["## In short", "",
             f"- {runs['ok']} of {runs['total']} planned runs ran. The flat plate comes to "
             f"{min(row['first_over_closed_form'] for row in plate['rows']):.3f} to "
             f"{max(row['first_over_closed_form'] for row in plate['rows']):.3f} of its closed form "
             f"(limit {pct(plate['limit'], 0)} either way): met for every sheet thickness."
             + (f" {len(bound['inconsistent'])} of {bound['checked']} runs of a load case lie below their lower bound from the "
                f"unit loads by more than {pct(bound['tolerance'], 0)}; the lowest is at {num(least['over_lower_bound'], 4)} "
                "times its bound." if least else ""),
             f"- {good} of {total} factors changed by less than {pct(rule, 0)} from the coarse to the fine level"
             + (f"; the largest change is {pct(max(state['largest_change'] for state in conv.values() if state['factors']), 2)}."
                if total else ".")]
    for tier in tiers:
        if tier == "reference":
            continue
        cells = {variant: tiers[tier]["max"][variant] for variant in variants if tiers[tier]["max"][variant]["factor"] is not None}
        if cells:
            low = min(cells, key=lambda variant: cells[variant]["factor"])
            high = max(cells, key=lambda variant: cells[variant]["factor"])
            short.append(f"- Smallest factor of a{'n' if tier[0] in 'aeiou' else ''} {tier} case at the highest load: from "
                         f"{num(cells[low]['factor'])} for {tag(plan, low)} ({case_text(cells[low]['case'])}) to "
                         f"{num(cells[high]['factor'])} for {tag(plan, high)} ({case_text(cells[high]['case'])}).")
    short.append("- Load cases with a factor below 1: "
                 + (f"{len(below)}, listed under the load cases." if below else "none, at the nominal or at the highest load."))
    reference = plan["variants"][REFERENCE]
    for other, what in ((f"t{max(v['t'] for v in plan['variants'].values()):g}_d{reference['edge_depth']:g}",
                         "the thickest sheet with the edges of the reference"),
                        (f"t{reference['t']:g}_d{max(v['edge_depth'] for v in plan['variants'].values()):g}",
                         "the deepest edges with the sheet of the reference")):
        ratios = {label: factors[other][label]["ratio_to_reference"] for label in labels
                  if label in UNIT_TEXT and factors[other].get(label) and factors[other][label]["ratio_to_reference"] is not None}
        if ratios:
            low, high = min(ratios, key=ratios.get), max(ratios, key=ratios.get)
            short.append(f"- Factors of {tag(plan, other)} ({what}) under the unit loads, as a multiple of those of "
                         f"{tag(plan, REFERENCE)}: from {num(ratios[low])} ({UNIT_TEXT[low]}) to {num(ratios[high])} "
                         f"({UNIT_TEXT[high]}).")
    edges = sum(count for part, count in first["by_part"].items() if part != "web")
    short += [f"- The first mode is largest in a folded edge in {edges} of {first['runs']} runs at the fine level, and in the web "
              f"in {first['by_part'].get('web', 0)}.",
              "- No buckling criterion is registered for this part: the factors are reported with no limit. A factor of the "
              "ideal elastic model is not a collapse load.", ""]
    out[in_short:in_short] = short
    return "\n".join(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, help="private run area of buckle_model.py, with its runs.json")
    parser.add_argument("--plate", type=Path, help="plate-check.json written by buckle_model.py --plate")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    plan = load(HERE / "plan.json")
    if args.check:
        summary, text = from_committed()
        problems = []
        if text_of(summary) != (RESULTS / "summary.json").read_text(encoding="utf-8"):
            problems.append("results/summary.json does not follow from the committed run records")
        if text != (HERE / "RESULTS.md").read_text(encoding="utf-8"):
            problems.append("RESULTS.md does not follow from the summary")
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        if readme_with(readme, text) != readme:
            problems.append("README.md does not carry the list RESULTS.md starts with")
        if not summary["plan_is_the_file_as_it_is"] or not summary["loads_are_the_file_as_it_is"]:
            problems.append("plan.json or loads-v2.json changed after the runs")
        if not all(summary["sources_are_the_files_as_they_are"].values()):
            problems.append("a source changed after the runs")
        if problems:
            raise SystemExit("; ".join(problems))
        print("summary, page and the list in the README follow from the committed run records")
        return
    if not args.work or not args.plate:
        parser.error("--work with --plate, or --check, is required")
    runs_doc = load(args.work / "runs.json")
    if runs_doc["stamp"]["plan_sha256"] != sha256(HERE / "plan.json"):
        raise SystemExit("the runs were not made from plan.json as it is")
    RESULTS.mkdir(exist_ok=True)
    for level in plan["mesh"]["levels"]:
        doc = {"stamp": runs_doc["stamp"], "level": level,
               "runs": [record for record in runs_doc["runs"] if record["level"] == level]}
        runs_file(level).write_text(text_of(doc, compact=True), encoding="utf-8")
    (RESULTS / "plate-check.json").write_text(text_of(load(args.plate)), encoding="utf-8")
    summary, text = from_committed()
    (RESULTS / "summary.json").write_text(text_of(summary), encoding="utf-8")
    (HERE / "RESULTS.md").write_text(text, encoding="utf-8")
    if (HERE / "README.md").exists():
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        (HERE / "README.md").write_text(readme_with(readme, text), encoding="utf-8")
    print(f"runs {summary['runs']['total']} ok {summary['runs']['ok']} failed {len(summary['runs']['failed'])}")
    for path in sorted(RESULTS.iterdir()):
        print(path.name, path.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
