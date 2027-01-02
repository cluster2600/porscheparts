"""Guard the frozen plan, the receipts and the generated pages of the pad-height study of 1 January 2027.

What these tests cannot see. The stress fields stay outside Git. The six files results/readings-JOINT-LEVEL.json
hold what summarise.py --work read from them, and are tied to the committed runs only this far:
- by the SHA-256 of the result file and of the node positions each run of the readings names;
- every reading sits where the plan allows one: in the strip of its station or in the pad, outside the zone
  around the bolted joint and the ends, in the region its position gives, and its mark for a poor element
  follows the record; the two distances given with a pad value follow from its position;
- the readings agree with each other: a station value is the largest of the values of its three parts, at the
  same node; no value exceeds the largest value of its field; a node has one position and one region wherever
  it is read in a run; the three runs of a candidate at a level leave out the same number of nodes;
- a load case with one component is the unit load scaled, at the same node; a load case with several
  components lies between two bounds from the unit loads.
That a reading is the largest value of its strip, of the pad or of its region is confirmed only by
summarise.py --work, with the fields. So is the number of bend nodes the zone holds, which decides whether the
bends of a candidate are clear of it: here it is held against the drawing, which gives the same three candidates.

Also outside these tests:
- what the run script wrote into results/runs.json is taken as written: the travel of the bracket, the balance
  of forces, the volumes and the mesh figures. The tests check what ties them together: the three runs of a
  candidate at a level have one mesh and one drawn solid, each joint holds the nodes of the joint before it and
  more, and the bracket travels no further under a joint that holds more;
- the finite-element values of results/strip-check.json are taken as the run script wrote them; the tests
  check the exact solution, the rows the plan asks for and the verdict drawn from them;
- of README.md, the list it shares with RESULTS.md is compared with the results, and so are the numbers and the
  verdicts named in the six points above that list, with those of items 10 and 11 and of "Run it again" that
  the committed files hold; what the three agents of item 11 reported is not in those files, and the rest of
  its prose is not compared;
- of RESULTS.md, the tests work out again the list it starts with and every table, with the items listed
  under the verdicts and under convergence. The sentences between the tables, the two marks and the line on
  rounding under "What ran" are compared only as a whole, with what the committed reader writes again from
  the committed files. Where the page and the tests print a number in the same way, both can be wrong in the
  same way: the tests take the values from the runs, the readings and the summary, not from the page writer;
- the reader takes its functions from the readers of the bend-radius study and of the sizing study, and their
  rules are tested there. The summary records the SHA-256 of both files: when one changes,
  summarise.py --check fails until the summary is rebuilt, and the change then shows in results/summary.json.
"""
import ast
import hashlib
import importlib.util
import itertools
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PART = ROOT / "parts/993-eng-carrier-0001"
STUDY = PART / "source/steel-concept-pad-height-20270101"
SIZING = PART / "source/steel-concept-sizing-20261231"
BEND = PART / "source/steel-concept-bend-radius-20261231"
BASE = PART / "source/steel-concept-20261230"
INPUTS = json.loads((PART / "source/web-geometry-20261223/study-inputs.json").read_text(encoding="utf-8"))
PLAN_SHA256 = "611e168fd23989dcc88c27da0e7415821f041420402d2536474c95a51b05e65f"
RUN_SCRIPT_SHA256 = "121436457add0a1ed86eb374280454b296f6a0ac5b11e1a44bc7a1d891e41f25"
# What the verdicts were drawn with: the load cases of 30 December and the screening limits of the criteria file.
LOADS_SHA256 = "cbb37be7ff5fd3d10f088123a69a94f3de9955112c3c172e052ce8d113594b62"
LIMITS_MPA = {"service": 140.0, "abuse": 350.0}
TRAVEL_LIMIT_MM = 1.5
NAMES = {
    "bolt_upper": ("bolt_pattern", "upper_pair_apart"), "bolt_lower": ("bolt_pattern", "lower_pair_apart"),
    "bolt_rows": ("bolt_pattern", "rows_apart"), "group_up": ("bolt_pattern", "group_above_tube_middle"),
    "group_side": ("bolt_pattern", "group_sideways"), "bow": ("bend", "middle_to_tube_line"),
    "lean_from": ("bend", "arms_lean_from_centre"),
}
REUSED = {"bend_model.py": BEND, "strip_check.py": BEND, "shellfe.py": BASE, "carrier_model.py": BASE, "solid_check.py": BASE}
UNIT = ("FY", "FZ", "FX", "MZ")
COMPONENT = {"FY": "FY_N", "FZ": "FZ_N", "FX": "FX_N", "MZ": "MZ_Nmm"}
REGIONS = ("web", "bend", "edge")
BOUNDS = ("nominal", "max")
JOINTS = ("hole", "washer", "face")
LEVELS = ("coarse", "fine")
STATIONS = {"pad_edge": 100.0, "lean_start": 130.0, "arm_mid": 244.0, "arm_outer": 318.0}
PAD = "pad"
# Where a pad value or the largest value of a field sits: what the readings give with it.
PLACE = ("at_flat_mm", "from_the_nearest_bolt_centre_mm", "from_the_zone_mm", "below_the_floor_of_the_zone")
CLEAR_BY_THE_DRAWING = {"t4_h115", "t4_h125", "t5_h125"}
ROUNDING = 0.006            # mm: positions in the readings are rounded to 0.01 mm
NEAR = 0.015                # mm: a distance to 0.01 mm against the same distance from a rounded position
KEPT = 9                    # figures the summary keeps of a value it derives


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(name: str, study: Path = STUDY):
    return json.loads((study / name).read_text(encoding="utf-8"))


def readings() -> dict:
    """The readings of the three joints at the two mesh levels as one table of runs, with the rules they name."""
    runs, rules = {}, []
    for level in LEVELS:
        for joint in JOINTS:
            doc = read(f"results/readings-{joint}-{level}.json")
            assert (doc["joint"], doc["level"]) == (joint, level)
            assert all(name.endswith(f"__{joint}__{level}") for name in doc["runs"])
            runs.update(doc["runs"])
            rules.append(doc["rules"])
    assert all(rule == rules[0] for rule in rules)
    return {"runs": runs, "rules": rules[0]}


def summarise():
    spec = importlib.util.spec_from_file_location("pad_height_summarise", STUDY / "summarise.py")
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def constant(script: str, name: str, folder: Path = STUDY):
    """A table written as a literal at the top of a script, without importing the script."""
    for node in ast.parse((folder / script).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == name:
            return ast.literal_eval(node.value)
    raise AssertionError(f"{script} has no {name}")


def planned_jobs(plan: dict) -> list:
    """The runs plan.json asks for, in its order: the coarse level first, and the three joints of a candidate together."""
    jobs = []
    for level, mesh in plan["mesh"]["levels"].items():
        for variant, v in plan["variants"].items():
            for joint in plan["joints"]:
                jobs.append({"name": f"{variant}__{joint}__{level}", "variant": variant, "joint": joint, "level": level,
                             "pad_blend": v["pad_blend"], "t": v["t"], "edge_depth": v["edge_depth"],
                             "inside_radius": v["inside_radius"], "pad_height": v["pad_height"], "size": mesh["size_mm"],
                             "bend_size": round(v["t"] / mesh["elements_through_the_sheet_in_a_bend"], 3),
                             "memory_kb": mesh.get("solver_memory_kb")})
    return jobs


def fingerprint(job: dict, stamp: dict) -> str:
    payload = {"stamp": stamp, "job": {key: job.get(key) for key in constant("pad_model.py", "JOB_SETTINGS")}}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def golovin(a: float, b: float, r: float, m: float) -> float:
    """Hoop stress at radius r of a curved bar (inside radius a, outside radius b) under the couple m per width."""
    n = (b * b - a * a) ** 2 - 4 * a * a * b * b * math.log(b / a) ** 2
    return -(4 * m / n) * (-(a * a * b * b / (r * r)) * math.log(b / a) + b * b * math.log(r / b)
                           + a * a * math.log(a / r) + b * b - a * a)


def change(before: float, after: float) -> float:
    return abs(after - before) / abs(after)


def rounded(value: float, digits: int) -> float:
    return float(f"{value:.{digits}g}")


def readings_of(run: dict):
    """Every reading of one run: (what it is, station or None, the reading)."""
    for c, state in run["unit"].items():
        for station, at in state["stations"].items():
            yield (c, "value"), station, at["value"]
            for region, part in at["regions"].items():
                yield (c, region), station, part
        yield (c, "field"), None, state["field_peak"]
    for name, case in run["cases"].items():
        for bound, combinations in case.items():
            for k, combination in enumerate(combinations):
                for station, at in combination["stations"].items():
                    yield (name, bound, k), station, at
                yield (name, bound, k, "field"), None, combination["field_peak"]


def case_values(coarse: dict, fine: dict, name: str, bound: str, rule: float) -> tuple[dict, dict]:
    """Per station and for the pad, under a load case: the value of the combination of signs that is largest at the
    fine level, for the readings that met the frozen rule and for all of them."""
    good, every = {}, {}
    for station in fine[name][bound][0]["stations"]:
        k = max(range(len(fine[name][bound])), key=lambda i: fine[name][bound][i]["stations"][station]["von_mises_MPa"])
        a = coarse[name][bound][k]["stations"][station]["von_mises_MPa"]
        b = fine[name][bound][k]["stations"][station]["von_mises_MPa"]
        every[station] = b
        if change(a, b) < rule:
            good[station] = b
    return good, every


def case_strays(coarse: dict, fine: dict, name: str, bound: str, rule: float) -> dict:
    """Per station and for the pad, under a load case: the readings that missed the frozen rule, with both levels, for
    the combination of signs that is largest at the fine level. Marked as read at a poor element when either level is."""
    out = {}
    for station in fine[name][bound][0]["stations"]:
        k = max(range(len(fine[name][bound])), key=lambda i: fine[name][bound][i]["stations"][station]["von_mises_MPa"])
        a, b = coarse[name][bound][k]["stations"][station], fine[name][bound][k]["stations"][station]
        if not change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule:
            out[station] = {"coarse_MPa": a["von_mises_MPa"], "fine_MPa": b["von_mises_MPa"], "region": b["region"],
                            "at_poor_element": bool(a.get("at_poor_element") or b.get("at_poor_element"))}
    return out


def bracket_travel(case: dict, bound: str, record: dict) -> float:
    """The travel of the bracket under a load case, from its travel under the unit loads of one run, not rounded:
    the largest over the combinations of signs the load case asks for."""
    value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
    flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
    travel = 0.0
    for signs in itertools.product((1, -1), repeat=len(flips)):
        sign = dict(zip(flips, signs))
        u = [sum(value[c] * sign.get(c, 1) / record["cases"][c]["load"]["value"] * record["cases"][c]["bracket_u_mm"][k]
                 for c in UNIT if value[c]) for k in range(3)]
        travel = max(travel, math.sqrt(sum(x * x for x in u)))
    return travel


def bolt_centres(p: dict) -> list:
    """Upper left, upper right, lower left, lower right."""
    return [(p["group_side"] + sx * span / 2, p["group_up"] + sy * p["bolt_rows"] / 2)
            for sy, span in ((1, p["bolt_upper"]), (-1, p["bolt_lower"])) for sx in (-1, 1)]


def from_the_bolt_field(p: dict, x: float, y: float) -> float:
    """Distance in plan from a point to the quadrilateral through the four bolt centres; zero inside it."""
    upper_left, upper_right, lower_left, lower_right = bolt_centres(p)
    ring = [upper_left, upper_right, lower_right, lower_left]
    inside, away = True, math.inf
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        sx, sy, rx, ry = bx - ax, by - ay, x - ax, y - ay
        inside = inside and sx * ry - sy * rx <= 0.0
        along = min(1.0, max(0.0, (rx * sx + ry * sy) / (sx * sx + sy * sy)))
        away = min(away, math.hypot(rx - along * sx, ry - along * sy))
    return 0.0 if inside else away


def flat_web_at_a_bolt(v: dict, rows: float) -> float:
    """Flat web between a bolt centre and where the nearest bend begins, by the drawing (plan.json, reading.flat_seat)."""
    return (v["pad_height"] - rows) / 2 - (v["t"] / 2 + v["inside_radius"])


# --- the page, as a reader meets it -----------------------------------------------------------

JOINT_TEXT = {"hole": "hole walls", "washer": "washers", "face": "bracket face"}
BOUND_TEXT = {"nominal": "nominal", "max": "highest"}
REGION_TEXT = {"web": "flat web", "bend": "bend", "edge": "folded edge"}
REPEATS = {"t4_h95": "t4_d40", "t5_h95": "t5_d40"}       # the two candidates the sizing study ran too
UNIT_TEXT = {"FY": "1 kN down", "FZ": "1 kN front to back", "FX": "1 kN along the bar",
             "MZ": "1 kN·m about the crank direction"}


def gap_words(x) -> str:
    """A relative difference between two values that should agree, as the page prints it."""
    return "—" if x is None else "none" if x == 0 else f"{100 * x:.4f} %"


def printed(x, digits: int = 3) -> str:
    """A number as the page prints it: that many figures, and a separator of thousands from 1,000 on."""
    if x is None:
        return "—"
    if x == 0:
        return "0"
    return f"{x:,.0f}" if abs(x) >= 1000 else f"{x:.{digits}g}"


def factor(x) -> str:
    """A ratio as the page prints it: three decimals, or as many more as tell it from one when it is not one."""
    if x is None:
        return "—"
    digits = 3
    while x != 1 and round(x, digits) == 1 and digits < KEPT:
        digits += 1
    return f"{x:.{digits}f}"


def words(name: str) -> str:
    return name.replace("_", " ")


def strip_words(station: str) -> str:
    return "pad" if station == PAD else words(station)


def page_section(page: str, title: str) -> list:
    """The lines of one section of the page."""
    lines = page.split("\n")
    start = lines.index(f"## {title}") + 1
    return lines[start:next((i for i in range(start, len(lines)) if lines[i].startswith("## ")), len(lines))]


def page_tables(lines: list) -> list:
    """The tables among those lines, each as its head and its rows of cells."""
    tables, rows = [], None
    for line in lines:
        if not line.startswith("|"):
            rows = None
        elif rows is None:
            rows = []
            tables.append(([cell.strip() for cell in line.strip("|").split("|")], rows))
        elif set(line) - set("|-"):
            rows.append([cell.strip() for cell in line.strip("|").split("|")])
    return tables


def bullets(lines: list) -> list:
    return [line for line in lines if line.startswith("- ")]


def governing(cases: dict, key: str, bound: str) -> tuple:
    """The largest converged stress over its limit of one candidate under one joint, and the load cases that give it."""
    found = [(rounded(cell["von_mises_MPa"] / case["limit_MPa"], KEPT), name) for name, case in cases.items()
             if case["limit_MPa"] is not None and (cell := case[bound][key]) and cell["von_mises_MPa"] is not None]
    top = max((over for over, _ in found), default=None)
    return top, [name for over, name in found if over == top]


def pad_place(run: dict, name: str, bound: str) -> dict:
    """The pad value of a load case in one run: that of the combination of signs that gives the largest one."""
    return max((combination["stations"][PAD] for combination in run["cases"][name][bound]),
               key=lambda at: at["von_mises_MPa"])


def rim_words(at: dict) -> str:
    if at["below_the_floor_of_the_zone"]:
        return f"below the floor of the zone, {abs(at['from_the_zone_mm']):g} mm inside its rim"
    return f"{abs(at['from_the_zone_mm']):g} mm outside the zone"


def over_the_limits(table: dict, loads: dict, key: str, bound: str, rule: float) -> tuple:
    """Largest converged stress over its limit at the eight stations alone and in the pad, from the readings."""
    coarse, fine = (table["runs"][f"{key}__{level}"]["cases"] for level in LEVELS)
    at_stations = in_pad = None
    for case in loads["cases"]:
        limit = LIMITS_MPA.get(case["tier"])
        if limit is None:
            continue
        for station, value in case_values(coarse, fine, case["name"], bound, rule)[0].items():
            if station == PAD:
                in_pad = max(in_pad or 0.0, value / limit)
            else:
                at_stations = max(at_stations or 0.0, value / limit)
    return at_stations, in_pad


class CarrierPadHeight(unittest.TestCase):
    def test_plan_is_the_frozen_one_and_claims_nothing(self):
        self.assertEqual(sha256(STUDY / "plan.json"), PLAN_SHA256)
        plan = read("plan.json")
        self.assertEqual(plan["part_number"], "993 115 021 53")
        self.assertEqual((plan["safety_class"], plan["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(plan["manufacturing_authorized"], False)
        self.assertEqual(plan["fills_measurement_plan_dimensions"], [])
        for key in ("candidates_tag", "inside_radius_tag", "joints_tag"):
            self.assertIn("ASSUMPTION", plan[key])
        # The plan stands on the sizing study as it is committed: its plan and the sources it reuses.
        self.assertEqual(plan["follows"]["plan_sha256"], sha256(SIZING / "plan.json"))
        self.assertEqual(set(plan["reused_sources_sha256"]), set(REUSED))
        for name, digest in plan["reused_sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256(REUSED[name] / name), digest)
        # Eight candidates: two thicknesses by four pad heights, edges 40 mm deep, the inside radius at one and a half
        # thicknesses; three joints, from the one that holds the least to the one that holds the most.
        self.assertEqual({(v["t"], v["pad_height"]) for v in plan["variants"].values()},
                         set(itertools.product((4.0, 5.0), (95.0, 105.0, 115.0, 125.0))))
        for name, v in plan["variants"].items():
            self.assertEqual(name, f"t{v['t']:g}_h{v['pad_height']:g}")
            self.assertEqual((v["inside_radius"], v["pad_blend"], v["edge_depth"]), (1.5 * v["t"], 30.0, 40.0))
        self.assertEqual(tuple(plan["joints"]), JOINTS)
        self.assertEqual(tuple(plan["mesh"]["levels"]), LEVELS)
        module = summarise()
        self.assertEqual(module.SAME_AS, {"t4_h95": "t4_d40", "t5_h95": "t5_d40"})
        self.assertIn("t4_h95 and t5_h95 under the washer joint are built with the settings of t4_d40 and t5_d40",
                      plan["comparisons"]["sizing_study"])
        self.assertIn("within 5 % of its limit", plan["comparisons"]["close"])
        self.assertIn("A value exactly on its limit counts as below it", plan["comparisons"]["limits"])
        self.assertEqual(plan["criteria"]["convergence"]["station_stress_change_below"], 0.05)
        self.assertEqual(plan["criteria"]["joints_order"]["within"], 1e-6)

    def test_runs_come_from_the_committed_plan_and_sources(self):
        plan, runs = read("plan.json"), read("results/runs.json")
        stamp = runs["stamp"]
        self.assertEqual(sha256(STUDY / "pad_model.py"), RUN_SCRIPT_SHA256)
        self.assertEqual(stamp["plan_sha256"], PLAN_SHA256)
        self.assertEqual(set(stamp["sources_sha256"]), {"pad_model.py", *REUSED})
        for name, digest in stamp["sources_sha256"].items():
            with self.subTest(source=name):
                self.assertEqual(sha256((STUDY if name == "pad_model.py" else REUSED[name]) / name), digest)
        self.assertEqual(constant("pad_model.py", "JOB_SETTINGS"), constant("summarise.py", "JOB_SETTINGS"))
        self.assertEqual(constant("pad_model.py", "JOINTS"), JOINTS)
        # Every run of the plan is there, in the order of the plan, run or failed: none can be dropped quietly.
        jobs = planned_jobs(plan)
        self.assertEqual([record["name"] for record in runs["runs"]], [job["name"] for job in jobs])
        self.assertEqual(len(jobs), len(LEVELS) * len(JOINTS) * len(plan["variants"]))
        for job, record in zip(jobs, runs["runs"]):
            with self.subTest(run=job["name"]):
                # The fingerprint of a record is that of the committed sources, the plan, the tools and its settings.
                self.assertEqual(record["fingerprint"], fingerprint(job, stamp))
                self.assertEqual({key: record[key] for key in job}, job)
                self.assertEqual(record["stamp"], stamp)
                self.assertIs(record["trial"], False)
                self.assertEqual(record["status"], "ok")
                self.assertEqual(list(record["cases"]), list(UNIT))
                self.assertEqual(record["sheet"], {"t_mm": job["t"], "edge_depth_mm": job["edge_depth"],
                                                   "pad_blend_mm": job["pad_blend"], "inside_radius_mm": job["inside_radius"],
                                                   "pad_height_mm": job["pad_height"]})
        summary = read("results/summary.json")
        self.assertEqual((summary["runs"]["total"], summary["runs"]["ok"], summary["runs"]["failed"],
                          summary["runs"]["count_as_failed"]), (len(jobs), len(jobs), [], []))
        self.assertEqual({row["fingerprint_follows_from_the_stamp"] for row in summary["runs"]["rows"]}, {True})

    def test_criteria_on_every_run_are_the_frozen_ones(self):
        plan, runs, summary = read("plan.json"), read("results/runs.json"), read("results/summary.json")
        crit = plan["criteria"]
        rows = {row["name"]: row for row in summary["runs"]["rows"]}
        records = {record["name"]: record for record in runs["runs"]}
        for record in runs["runs"]:
            with self.subTest(run=record["name"]):
                balance = max(max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                              for case in record["cases"].values())
                volume = abs(record["volume_flat_mesh_mm3"] / record["volume_drawn_mm3"] - 1)
                row = rows[record["name"]]
                self.assertEqual(row["balance_within"], balance <= crit["equilibrium_relative_residual_at_most"])
                self.assertEqual(row["mesh_volume_within"], volume <= crit["mesh_volume_within"])
                self.assertLessEqual(balance, crit["equilibrium_relative_residual_at_most"])
                self.assertLessEqual(volume, crit["mesh_volume_within"])
                # The quality the plan asks to record: the worst element, and the nodes of every element below 0.1.
                self.assertEqual(record["elements_below_quality"], len(record["poor_elements"]))
                self.assertTrue(all(element["quality"] < 0.1 and len(element["nodes"]) == 10 for element in record["poor_elements"]))
                self.assertEqual(record["min_element_quality_sicn"] < 0.1, bool(record["poor_elements"]))
                # The travel per unit load is what the bracket moved in the direction of the load, over the load.
                for c, case in record["cases"].items():
                    moved = case["bracket_u_mm"] if case["load"]["kind"].startswith("force") else case["bracket_rot_rad"]
                    self.assertAlmostEqual(case["compliance"] / (moved[case["load"]["dof"] - 1] / case["load"]["value"]), 1.0,
                                           places=6, msg=c)
                    self.assertGreater(case["compliance"], 0.0)
                # The bracket holds the nodes of the joint of the run; each joint holds more than the one before it.
                held = record["held_nodes"]
                self.assertEqual(record["rigid_nodes"]["bracket"], held[record["joint"]])
                self.assertEqual((row["held_nodes"], row["held_nodes_as_counted"]), (held[record["joint"]], True))
                self.assertTrue(0 < held["hole"] < held["washer"] < held["face"])
        self.assertIs(summary["runs"]["equilibrium"]["ok"], True)
        self.assertIs(summary["runs"]["mesh_volume"]["ok"], True)
        for row in summary["runs"]["statics"]:
            with self.subTest(quantity=row["quantity"]):
                self.assertEqual(row["runs"], len(runs["runs"]))
                self.assertLess(row["largest_relative_gap"], 1e-5)
        # One mesh and one drawn solid for the three runs of a candidate at a level, and one drawn solid for its two
        # levels; on that mesh the bracket travels no further under a joint that holds more (criteria.joints_order).
        within = crit["joints_order"]["within"]
        density = plan["model"]["material"]["density_kg_m3"]
        for variant in plan["variants"]:
            order = summary["joints_order"][variant]
            drawn = set()
            for level in LEVELS:
                three = [records[f"{variant}__{joint}__{level}"] for joint in JOINTS]
                with self.subTest(candidate=variant, level=level):
                    for key in ("nodes", "elements", "volume_drawn_mm3", "volume_flat_mesh_mm3", "held_nodes", "poor_elements"):
                        self.assertTrue(all(record[key] == three[0][key] for record in three), key)
                    self.assertEqual(len({record["kept"]["flat_positions_sha256"] for record in three}), 1)
                    self.assertEqual(len({record["solve"]["deck_sha256"] for record in three}), len(JOINTS))
                    self.assertEqual(len({record["kept"]["result_file_sha256"] for record in three}), len(JOINTS))
                    state = order["levels"][level]
                    self.assertEqual((state["runs_that_did_not_fail"], state["one_mesh"]), (list(JOINTS), True))
                    worst = 0.0
                    for c in UNIT:
                        travel = [record["cases"][c]["compliance"] for record in three]
                        self.assertEqual(state["travel_per_unit_load"][c], dict(zip(JOINTS, travel)))
                        for less, more in zip(travel, travel[1:]):
                            self.assertLessEqual(more, less * (1 + within), c)
                            worst = max(worst, more / less)
                    self.assertEqual(state["largest_ratio_to_the_joint_that_holds_less"], rounded(worst, KEPT))
                    self.assertIs(state["in_order"], True)
                drawn.add(three[0]["volume_drawn_mm3"])
            self.assertEqual((order["same_mesh"], order["in_order"]), (True, True), variant)
            self.assertEqual(len(drawn), 1, variant)
            self.assertEqual(summary["candidates"][variant]["mass_kg"], rounded(drawn.pop() * density * 1e-9, KEPT), variant)
        # A taller pad and a thicker sheet are more steel.
        masses = {(v["t"], v["pad_height"]): summary["candidates"][name]["mass_kg"] for name, v in plan["variants"].items()}
        for (t, h), mass in masses.items():
            self.assertTrue(all(mass < other for (t2, h2), other in masses.items() if (t2 == t and h2 > h) or (h2 == h and t2 > t)))

    def test_interfaces_are_the_registered_study_inputs(self):
        plan, table = read("plan.json"), readings()
        estimates = INPUTS["photo_estimates"]
        for name, run in table["runs"].items():
            p = run["parameters"]
            with self.subTest(run=name):
                self.assertEqual(p["span"], INPUTS["span"]["study_value_mm"])
                for key, (group, field) in NAMES.items():
                    self.assertEqual(p[key], estimates[group]["values_mm"][field]["study"], key)
                variant = plan["variants"][name.split("__")[0]]
                # Every parameter is the one the frozen model of 30 December declares; the candidate sets the sheet
                # thickness, the edge depth and the height of the pad, and the rounding of the outline is that of the plan.
                expected = dict(constant("carrier_model.py", "INTERFACE", BASE), **constant("carrier_model.py", "DESIGN", BASE))
                expected.update({"t": variant["t"], "flange": variant["edge_depth"], "pad_blend": variant["pad_blend"],
                                 "pad_height": variant["pad_height"]})
                expected["x_tube"] = expected["span"] / 2
                expected["x_end"] = expected["x_tube"] - expected["joint_radius"]
                self.assertEqual(p, expected)
                self.assertEqual(run["inside_radius_mm"], variant["inside_radius"])

    def test_every_reading_sits_where_the_plan_allows(self):
        plan, runs, table = read("plan.json"), read("results/runs.json"), readings()
        records = {record["name"]: record for record in runs["runs"]}
        self.assertEqual(set(table["runs"]), set(records))
        module = summarise()
        strip, line = table["rules"]["strip_mm_either_side"], table["rules"]["on_a_line_mm"]
        # The rules the readings name are those of the reader, and the strip and the pad are those the plan words.
        self.assertEqual((strip, line), (module.B.STRIP, module.B.ON_A_LINE))
        self.assertEqual(strip, 4.0)
        self.assertIn("strips of 4 mm either side", plan["reading"]["stations"])
        self.assertIn("100, 130, 244 and 318 mm", plan["reading"]["stations"])
        self.assertIn("every node less than 96 mm from the middle of the bar", plan["reading"]["pad"])
        self.assertIn("half a washer plus two sheet thicknesses (18 and 20 mm for 4 and 5 mm sheet)", plan["reading"]["left_out"])
        seen = 0
        for name, run in table["runs"].items():
            record, p = records[name], run["parameters"]
            self.assertEqual(run["result_file_sha256"], record["kept"]["result_file_sha256"])
            self.assertEqual(run["flat_positions_sha256"], record["kept"]["flat_positions_sha256"])
            self.assertEqual(run["nodes"], record["nodes"])
            # The counts of a run are those of its record, so that the readings of another candidate do not fit it.
            self.assertEqual((list(run["nodes_by_region"]), sum(run["nodes_by_region"].values())), (list(REGIONS), record["nodes"]))
            self.assertLess(run["positions_agree_within_mm"], 0.01)
            self.assertLess(max(run["regions_off_the_drawn_solid_mm"].values()), 0.05)
            t, r_i = p["t"], record["inside_radius"]
            axis, reach = t / 2 + r_i, p["washer"] / 2 + 2 * t
            self.assertEqual(reach, {4.0: 18.0, 5.0: 20.0}[t])
            stations = {"pad_edge": p["pad_half_length"], "lean_start": p["lean_from"],
                        "arm_mid": 0.5 * (p["lean_from"] + p["x_end"]), "arm_outer": p["x_end"] - 40.0}
            self.assertEqual(stations, STATIONS)
            self.assertEqual(run["pad_bound_mm"], STATIONS["pad_edge"] - strip)
            bolts = bolt_centres(p)
            poor = {node for element in record["poor_elements"] for node in element["nodes"]}
            self.assertEqual(run["nodes_of_poor_elements"], len(poor), name)
            for what, station, at in readings_of(run):
                with self.subTest(run=name, what=what, station=station):
                    self.assertIsNotNone(at)
                    x, y, z = at["at_flat_mm"]
                    across = at["across_mm"]
                    # Inside the sheet of this candidate: no higher than the upper face of its web, no deeper than its edges.
                    self.assertTrue(-p["flange"] <= z <= t / 2)
                    # Left out: the zone around the bolted joint, down to one sheet thickness, and the last 18 mm of the
                    # sheet at each end.
                    self.assertLess(abs(x), p["x_end"] - p["joint_strip"] - 10.0 + ROUNDING)
                    away = from_the_bolt_field(p, x, y)
                    self.assertFalse(away <= reach - ROUNDING and z >= -t + ROUNDING)
                    if station == PAD:
                        self.assertLess(abs(x), STATIONS["pad_edge"] - strip + ROUNDING)
                    elif station:
                        side = -1 if station.endswith("_left") else 1
                        self.assertLessEqual(abs(x - side * stations[station.rsplit("_", 1)[0]]), strip + ROUNDING)
                    # A pad value and the largest value of a field come with their distance from the nearest bolt centre
                    # and from the rim of the zone, and with whether they lie below the floor of the zone: inside its rim
                    # in plan and deeper than one sheet thickness. A value that is not below the floor lies outside the rim.
                    self.assertEqual("from_the_zone_mm" in at, station in (PAD, None))
                    self.assertEqual("below_the_floor_of_the_zone" in at, station in (PAD, None))
                    if station in (PAD, None):
                        self.assertAlmostEqual(at["from_the_zone_mm"], away - reach, delta=NEAR)
                        self.assertAlmostEqual(at["from_the_nearest_bolt_centre_mm"],
                                               min(math.hypot(x - cx, y - cy) for cx, cy in bolts), delta=NEAR)
                        self.assertIsInstance(at["below_the_floor_of_the_zone"], bool)
                        if at["below_the_floor_of_the_zone"]:
                            self.assertLessEqual(at["from_the_zone_mm"], 0)
                            self.assertLess(z, -t + ROUNDING)
                        else:
                            self.assertGreaterEqual(at["from_the_zone_mm"], 0)
                        if at["from_the_zone_mm"] < 0:
                            self.assertTrue(at["below_the_floor_of_the_zone"])
                    # The region is the one the position gives; a node on a bounding line is in the bend.
                    if z < -axis - line - ROUNDING:
                        expected = {"edge"}
                    elif z <= -axis - line + ROUNDING:
                        expected = {"edge", "bend"}
                    elif across > axis + line + ROUNDING:
                        expected = {"web"}
                    elif across >= axis + line - ROUNDING:
                        expected = {"web", "bend"}
                    else:
                        expected = {"bend"}
                    self.assertIn(at["region"], expected)
                    if len(what) == 2 and what[1] in REGIONS:
                        self.assertEqual(at["region"], what[1])
                    self.assertEqual("bend_depth" in at, at["region"] == "bend")
                    if at["region"] == "bend":
                        self.assertTrue(-0.02 <= at["bend_depth"] <= 1.02 and -0.5 <= at["bend_angle_deg"] <= 90.5)
                    self.assertEqual(bool(at.get("at_poor_element")), at["node"] in poor)
                    self.assertTrue(1 <= at["node"] <= record["nodes"])
                    seen += 1
        self.assertGreater(seen, 20000)

    def test_readings_agree_with_each_other(self):
        plan, table = read("plan.json"), readings()
        stations = fields = 0
        for name, run in table["runs"].items():
            # A node has one position and one region wherever it is read in a run.
            places = {}
            for what, station, at in readings_of(run):
                here = (at["at_flat_mm"], at["region"], at["across_mm"])
                self.assertEqual(places.setdefault(at["node"], here), here, (name, what, station))
            for c, state in run["unit"].items():
                top = state["field_peak"]["von_mises_MPa"]
                self.assertEqual(list(state["stations"]), [f"{key}_{side}" for key in STATIONS for side in ("left", "right")] + [PAD])
                for station, at in state["stations"].items():
                    with self.subTest(run=name, unit_load=c, station=station):
                        parts = [part for part in at["regions"].values() if part]
                        largest = max(parts, key=lambda part: part["von_mises_MPa"])
                        # The value of a strip or of the pad is the largest of the values of its parts, at the same node.
                        self.assertEqual(at["value"], largest)
                        self.assertEqual(at["regions"][at["value"]["region"]], at["value"])
                        # Nothing read in a strip or in the pad exceeds the largest value of the field.
                        self.assertTrue(all(part["von_mises_MPa"] <= top for part in parts))
                        stations += 1
            for case_name, case in run["cases"].items():
                for bound, combinations in case.items():
                    for combination in combinations:
                        top = combination["field_peak"]["von_mises_MPa"]
                        with self.subTest(run=name, case=case_name, bound=bound, signs=combination["signs"]):
                            self.assertTrue(all(at["von_mises_MPa"] <= top for at in combination["stations"].values()))
                            fields += 1
        self.assertEqual(stations, len(table["runs"]) * len(UNIT) * 9)
        self.assertGreater(fields, 1200)
        # The zone is the same under the three joints: the three runs of a candidate at a level leave out the same
        # number of nodes, and the regions of their nodes are the same.
        for variant in plan["variants"]:
            for level in LEVELS:
                three = [table["runs"][f"{variant}__{joint}__{level}"] for joint in JOINTS]
                for key in ("nodes_left_out", "bend_nodes_in_the_zone", "nodes_by_region", "nodes", "flat_positions_sha256"):
                    self.assertTrue(all(run[key] == three[0][key] for run in three), (variant, level, key))
                self.assertGreater(three[0]["nodes_left_out"]["around_the_bolted_joint"], 0)

    def test_combined_load_cases_are_tied_to_the_unit_loads(self):
        runs, table = read("results/runs.json"), readings()
        loads = read("loads-v2.json", BASE)
        records = {record["name"]: record for record in runs["runs"]}
        exact = bounded = 0
        for name, run in table["runs"].items():
            unit_load = {c: records[name]["cases"][c]["load"]["value"] for c in UNIT}
            self.assertEqual(list(run["cases"]), [case["name"] for case in loads["cases"]])
            for case in loads["cases"]:
                flips = [c for c in UNIT if c in case.get("run_both_signs_of", [])]
                signs = [dict(zip(flips, s)) for s in itertools.product((1, -1), repeat=len(flips))]
                for bound in BOUNDS:
                    combinations = run["cases"][case["name"]][bound]
                    self.assertEqual([c["signs"] for c in combinations], signs)
                    factor = {c: abs(case[key][bound] / unit_load[c]) for c, key in COMPONENT.items() if case.get(key, {}).get(bound)}
                    for combination in combinations:
                        for station, at in combination["stations"].items():
                            unit = {c: run["unit"][c]["stations"][station]["value"] for c in factor}
                            with self.subTest(run=name, case=case["name"], bound=bound, station=station):
                                if len(factor) == 1:
                                    (c, f), = factor.items()
                                    self.assertEqual(at["node"], unit[c]["node"])
                                    self.assertAlmostEqual(at["von_mises_MPa"] / (f * unit[c]["von_mises_MPa"]), 1.0, delta=2e-5)
                                    exact += 1
                                else:
                                    parts = {c: f * unit[c]["von_mises_MPa"] for c, f in factor.items()}
                                    upper = sum(parts.values())
                                    lower = max(2 * part - upper for part in parts.values())
                                    self.assertLessEqual(at["von_mises_MPa"], upper * (1 + 2e-5))
                                    self.assertGreaterEqual(at["von_mises_MPa"], lower * (1 - 2e-5))
                                    bounded += 1
        self.assertGreater(exact, 2500)
        self.assertGreater(bounded, 2500)

    def test_convergence_follows_the_frozen_rules(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]
        missed_in_all = 0
        for variant, joint in itertools.product(plan["variants"], JOINTS):
            key = f"{variant}__{joint}"
            coarse, fine = (f"{key}__{level}" for level in LEVELS)
            state = summary["convergence"][key]
            self.assertIs(state["complete"], True)
            self.assertEqual(state["nodes"], [records[coarse]["nodes"], records[fine]["nodes"]])
            good = total = good_parts = parts = 0
            missed = []
            for c in UNIT:
                recorded = [records[name]["cases"][c]["compliance"] for name in (coarse, fine)]
                travel = change(*recorded)
                self.assertEqual(state["travel"][c]["converged"], travel < rule["compliance_change_below"], (key, c))
                # The travel is the one the runs recorded, and its change is rounded once.
                self.assertEqual((state["travel"][c]["per_unit_load"], state["travel"][c]["change"]),
                                 (recorded, rounded(travel, KEPT)), (key, c))
                for station, after in table["runs"][fine]["unit"][c]["stations"].items():
                    before = table["runs"][coarse]["unit"][c]["stations"][station]
                    moved = change(before["value"]["von_mises_MPa"], after["value"]["von_mises_MPa"])
                    total += 1
                    good += moved < rule["station_stress_change_below"]
                    if not moved < rule["station_stress_change_below"]:
                        missed.append((c, station, after["value"]["von_mises_MPa"]))
                    for region in REGIONS:
                        a, b = before["regions"][region], after["regions"][region]
                        if a and b:
                            parts += 1
                            good_parts += change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule["station_stress_change_below"]
            self.assertEqual((state["station_values"], state["station_values_converged"]), (total, good), key)
            self.assertEqual(total, len(UNIT) * 9)
            self.assertEqual((state["region_values"], state["region_values_converged"]), (parts, good_parts), key)
            self.assertEqual([(item["unit_load"], item["station"], item["fine_MPa"]) for item in state["not_converged"]], missed)
            missed_in_all += len(missed)
        # The page names every station and pad value per unit load that did not converge.
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        self.assertEqual(sum(text.startswith("- Not converged: ") for text in page.split("\n")), missed_in_all)

    def test_verdicts_follow_the_plan(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        loads = read("loads-v2.json", BASE)
        criteria = json.loads((PART / "evidence/acceptance-criteria.json").read_text(encoding="utf-8"))
        limits = {"service": criteria["criteria"]["allowable_static_stress_mpa"]["value"],
                  "abuse": criteria["material_placeholder"]["yield_mpa"]["value"]}
        travel_limit = criteria["criteria"]["max_displacement_mm"]["value"]
        # The verdicts were drawn with these loads and limits: a change to either file must show here first.
        self.assertEqual(sha256(BASE / "loads-v2.json"), LOADS_SHA256)
        self.assertEqual((limits, travel_limit), (LIMITS_MPA, TRAVEL_LIMIT_MM))
        cases = summary["load_cases"]
        self.assertEqual((cases["limits_MPa"], cases["displacement_limit_mm"]), (limits, travel_limit))
        self.assertEqual(list(cases["cases"]), [case["name"] for case in loads["cases"]])
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        module = summarise()
        on_a_limit = 0
        verdicts = {}
        for variant, v in plan["variants"].items():
            # Rule Two: the bends are clear of the zone when no node of a bend is left out around the joint at the fine level.
            clear = table["runs"][f"{variant}__washer__fine"]["bend_nodes_in_the_zone"] == 0
            self.assertIs(summary["bent_strip"]["met"][f"t{v['t']:g}"], True)
            for joint, bound in itertools.product(JOINTS, BOUNDS):
                key = f"{variant}__{joint}"
                coarse, fine = (table["runs"][f"{key}__{level}"]["cases"] for level in LEVELS)
                record = records[f"{key}__fine"]
                above = undecided = False
                close, worst, loose, reasons = [], None, [], []
                for case in loads["cases"]:
                    name, tier = case["name"], case["tier"]
                    cell = cases["cases"][name][bound][key]
                    with self.subTest(candidate=variant, joint=joint, case=name, bound=bound):
                        self.assertEqual((cases["cases"][name]["tier"], cases["cases"][name]["limit_MPa"]), (tier, limits.get(tier)))
                        # The largest value of the case among the stations and the pad that met the frozen rule.
                        good, every = case_values(coarse, fine, name, bound, rule)
                        self.assertEqual(len(every), 9)
                        top = max(good, key=good.get) if good else None
                        self.assertEqual((cell["von_mises_MPa"], cell["station"]), (good[top], top) if good else (None, None))
                        self.assertEqual(sorted(set(every) - set(good)), cell["stations_not_converged"])
                        larger = not good or max(every.values()) > good[top]
                        self.assertEqual("larger_value_not_compared" in cell, larger)
                        # The travel of the bracket, from the travel under the unit loads of the fine run.
                        value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
                        travel = bracket_travel(case, bound, record)
                        self.assertEqual(cell["bracket_travel_mm"], rounded(travel, KEPT))
                        travel_ok = all(summary["convergence"][key]["travel"][c]["converged"] for c in UNIT if value[c])
                        if tier in limits:
                            # A value exactly on its limit counts as below it (comparisons.limits).
                            expected = "not compared" if not good else "below" if good[top] <= limits[tier] else "above"
                            self.assertEqual(cell["verdict"], expected)
                            above |= expected == "above"
                            undecided |= not good or (larger and max(every.values()) > limits[tier])
                            # What leaves the case open, in the words of the plan: the pad is not a station.
                            if not good:
                                reasons.append((name, "no station value and no pad value of the case is converged"))
                            if larger and max(every.values()) > limits[tier]:
                                place = "the pad value" if max(every, key=every.get) == PAD else "a station value"
                                reasons.append((name, f"{place} is not converged and lies above its limit"))
                            if good and abs(good[top] / limits[tier] - 1) < rule:
                                close.append((name, "stress"))
                            if good:
                                on_a_limit += good[top] == limits[tier]
                                if worst is None or good[top] / limits[tier] > worst[0]:
                                    worst = (good[top] / limits[tier], name, top, good[top], limits[tier])
                            if set(every) - set(good):
                                loose.append({"case": name, "values": sorted(set(every) - set(good))})
                        else:
                            self.assertIsNone(cell["verdict"])
                        if tier == "service":
                            on_a_limit += travel == travel_limit
                            expected = "not compared" if not travel_ok else "below" if travel <= travel_limit else "above"
                            self.assertEqual(cell["travel_verdict"], expected)
                            above |= expected == "above"
                            undecided |= expected == "not compared"
                            if expected == "not compared":
                                reasons.append((name, "the travel of the bracket is not converged"))
                            if travel_ok and abs(travel / travel_limit - 1) < rule:
                                close.append((name, "travel"))
                        else:
                            self.assertIsNone(cell["travel_verdict"])
                # The first of the three rules that applies (comparisons.under_a_joint).
                expected = "does not meet" if above else "undecided" if (not clear or undecided) else "meets"
                verdicts[variant, bound, joint] = expected
                got = summary["candidates"][variant][bound]["joints"][joint]
                self.assertEqual(got["verdict"], expected, (variant, joint, bound))
                self.assertEqual(sorted((item["case"], item["what"]) for item in got["close"]), sorted(close), (variant, joint, bound))
                self.assertEqual(bool(got["above"]), above)
                self.assertEqual(sorted((item["case"], item["what"]) for item in got["not_decided"]), sorted(reasons),
                                 (variant, joint, bound))
                if expected == "undecided":
                    self.assertEqual(got["why"].startswith(module.NOT_CLEAR), not clear, (variant, joint, bound))
                self.assertEqual(got["not_converged_below_its_limit"], loose if expected == "meets" else [])
                # The stress nearest to its limit, or furthest above it: the ratio is rounded once, from the two values.
                nearest = got["largest_stress_over_its_limit"]
                self.assertEqual((nearest["over_its_limit"], nearest["case"], nearest["station"], nearest["von_mises_MPa"],
                                  nearest["limit_MPa"]), (rounded(worst[0], KEPT), *worst[1:]), (variant, joint, bound))
                # Read at a node of an element of poor quality, at either level: the mark the page puts on it.
                signs = fine[nearest["case"]][bound]
                k = max(range(len(signs)), key=lambda i: signs[i]["stations"][nearest["station"]]["von_mises_MPa"])
                both = [level[nearest["case"]][bound][k]["stations"][nearest["station"]] for level in (coarse, fine)]
                self.assertEqual(nearest["at_poor_element"], any(at.get("at_poor_element") for at in both))
                self.assertEqual(nearest["at_poor_element"], cases["cases"][nearest["case"]][bound][key]["at_poor_element"])
                if nearest["station"] == PAD:
                    # Where the pad value sits: the reading of the combination of signs that gives it at the fine level.
                    found = max(fine[nearest["case"]][bound], key=lambda combination: combination["stations"][PAD]["von_mises_MPa"])
                    at = found["stations"][PAD]
                    self.assertEqual((at["von_mises_MPa"], at["region"]), (nearest["von_mises_MPa"], nearest["region"]))
                    for place in PLACE:
                        self.assertEqual(nearest[place], at[place])
                else:
                    self.assertNotIn("from_the_zone_mm", nearest)
                    self.assertNotIn("below_the_floor_of_the_zone", nearest)
        # No compared value lies on its limit.
        self.assertEqual(on_a_limit, 0)
        # Across the joints: the common verdict, or "depends on the joint" (comparisons.across_the_joints).
        together = {}
        for variant, bound in itertools.product(plan["variants"], BOUNDS):
            three = {verdicts[variant, bound, joint] for joint in JOINTS}
            together[variant, bound] = three.pop() if len(three) == 1 else "depends on the joint"
            self.assertEqual(summary["candidates"][variant][bound]["verdict"], together[variant, bound], (variant, bound))
            # Only a candidate whose bends are clear of the zone can meet the screening (comparisons.what_can_come_out).
            if together[variant, bound] == "meets":
                self.assertIn(variant, CLEAR_BY_THE_DRAWING)
        # The lightest candidate that meets the screening under each joint, per load level, and the others beside it.
        masses = {variant: summary["candidates"][variant]["mass_kg"] for variant in plan["variants"]}
        for bound in BOUNDS:
            best = summary["lightest"][bound]
            named = {verdict: [variant for variant in plan["variants"] if together[variant, bound] == verdict]
                     for verdict in ("meets", "does not meet", "undecided", "depends on the joint")}
            self.assertEqual(sorted(best["meets"]), sorted(named["meets"]))
            self.assertEqual((best["does_not_meet"], best["undecided"], best["depends_on_the_joint"]),
                             (named["does not meet"], named["undecided"], named["depends on the joint"]))
            if named["meets"]:
                self.assertEqual(masses[best["lightest"]], min(masses[variant] for variant in named["meets"]))
                self.assertEqual(best["mass_kg"], masses[best["lightest"]])
            else:
                self.assertEqual((best["lightest"], best["mass_kg"]), (None, None))
            self.assertEqual(best["meets_with_a_close_comparison"],
                             [variant for variant in best["meets"]
                              if any(state["close"] for state in summary["candidates"][variant][bound]["joints"].values())])

    def test_zone_and_flat_seat_follow_from_the_drawing(self):
        plan, table, summary = read("plan.json"), readings(), read("results/summary.json")
        rows = constant("carrier_model.py", "INTERFACE", BASE)["bolt_rows"]
        washer = constant("carrier_model.py", "DESIGN", BASE)["washer"]
        seats = {}
        for variant, v in plan["variants"].items():
            zone = summary["zone"][variant]
            flat, reach = flat_web_at_a_bolt(v, rows), washer / 2 + 2 * v["t"]
            seats[variant] = flat
            with self.subTest(candidate=variant):
                self.assertEqual((zone["flat_web_at_a_bolt_mm"], zone["washer_radius_mm"], zone["zone_reach_mm"]),
                                 (flat, washer / 2, reach))
                self.assertEqual(zone["washer_seats_on_flat_web"], flat >= washer / 2)
                self.assertEqual(zone["clear_by_the_drawing"], flat > reach + 0.01)
                self.assertEqual(zone["clear_by_the_drawing"], variant in CLEAR_BY_THE_DRAWING)
                counts = {level: table["runs"][f"{variant}__washer__{level}"]["bend_nodes_in_the_zone"] for level in LEVELS}
                self.assertEqual(zone["bend_nodes_in_the_zone"], counts)
                # What the fields gave is what the drawing gave (reading.clear).
                self.assertEqual(zone["clear"], counts["fine"] == 0)
                self.assertEqual(zone["clear"], zone["clear_by_the_drawing"])
                self.assertEqual(counts["coarse"] == 0, counts["fine"] == 0)
        # The numbers the plan words (reading.flat_seat): every candidate but t5_h95 seats a washer on flat web.
        self.assertEqual([seats[name] for name in plan["variants"]], [10.25, 15.25, 20.25, 25.25, 8.25, 13.25, 18.25, 23.25])
        self.assertIn("10.25, 15.25, 20.25 and 25.25 mm in 4 mm sheet and 8.25, 13.25, 18.25 and 23.25 mm in 5 mm sheet",
                      plan["reading"]["flat_seat"])
        self.assertEqual([name for name in plan["variants"] if not summary["zone"][name]["washer_seats_on_flat_web"]], ["t5_h95"])

    def test_comparisons_follow_from_the_readings(self):
        plan, runs, table = read("plan.json"), read("results/runs.json"), readings()
        summary, comparisons = read("results/summary.json"), read("results/comparisons.json")
        loads = read("loads-v2.json", BASE)
        records = {record["name"]: record for record in runs["runs"]}
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        self.assertEqual(comparisons["plan_sha256"], PLAN_SHA256)
        self.assertEqual(comparisons["by_joint"]["order"], list(JOINTS))

        def unit_value(variant, joint, c, station):
            """The value per unit load at the fine level, and whether it met the frozen rule."""
            before, after = (table["runs"][f"{variant}__{joint}__{level}"]["unit"][c]["stations"][station]["value"] for level in LEVELS)
            return after, change(before["von_mises_MPa"], after["von_mises_MPa"]) < rule

        def poor_at(variant, joint, c, station):
            return any(table["runs"][f"{variant}__{joint}__{level}"]["unit"][c]["stations"][station]["value"]
                       .get("at_poor_element") for level in LEVELS)

        lowest = {variant: f"t{v['t']:g}_h95" for variant, v in plan["variants"].items()}
        ratios = 0
        for joint, c in itertools.product(JOINTS, UNIT):
            block = comparisons["pad_height"][joint][c]
            self.assertEqual(list(block["stations"]), [f"{key}_{side}" for key in STATIONS for side in ("left", "right")] + [PAD])
            for station, cells in block["stations"].items():
                for variant, cell in cells.items():
                    with self.subTest(joint=joint, unit_load=c, station=station, candidate=variant):
                        at, good = unit_value(variant, joint, c, station)
                        base, base_good = unit_value(lowest[variant], joint, c, station)
                        self.assertEqual((cell["fine_MPa"], cell["converged"], cell["region"]), (at["von_mises_MPa"], good, at["region"]))
                        expected = rounded(at["von_mises_MPa"] / base["von_mises_MPa"], KEPT) if good and base_good else None
                        self.assertEqual(cell["over_the_lowest_pad"], expected)
                        if station == PAD:
                            for place in PLACE:
                                self.assertEqual(cell[place], at[place])
                        # Read at a node of an element of poor quality, at either level.
                        self.assertEqual(cell["at_poor_element"], poor_at(variant, joint, c, station))
                        ratios += expected is not None
            for variant, cell in block["largest_station_value"].items():
                # The largest converged value of the eight stations; the pad is not a station.
                good = {station: unit_value(variant, joint, c, station)[0]["von_mises_MPa"] for station in block["stations"]
                        if station != PAD and unit_value(variant, joint, c, station)[1]}
                self.assertEqual((cell["fine_MPa"], cell["station"]), (max(good.values()), max(good, key=good.get)))
                self.assertEqual(cell["at_poor_element"], poor_at(variant, joint, c, cell["station"]))
                # Against the largest converged station value of the lowest pad of the same sheet, wherever that one sits.
                ref = block["largest_station_value"].get(lowest[variant])
                self.assertEqual(cell["over_the_lowest_pad"], rounded(cell["fine_MPa"] / ref["fine_MPa"], KEPT) if ref else None)
            for variant, cell in block["travel"].items():
                moved = records[f"{variant}__{joint}__fine"]["cases"][c]["compliance"]
                base = records[f"{lowest[variant]}__{joint}__fine"]["cases"][c]["compliance"]
                self.assertEqual(cell["per_unit_load"], moved)
                both = cell["converged"] and summary["convergence"][f"{lowest[variant]}__{joint}"]["travel"][c]["converged"]
                self.assertEqual(cell["over_the_lowest_pad"], rounded(moved / base, KEPT) if both else None)
        self.assertGreater(ratios, 600)
        # By joint: the values under the three joints and the largest over the smallest, on converged values.
        spreads = unsettled = 0
        for variant in plan["variants"]:
            for c in UNIT:
                block = comparisons["by_joint"]["unit"][variant][c]
                for station, row in block["stations"].items():
                    found = [unit_value(variant, joint, c, station) for joint in JOINTS]
                    values = [at["von_mises_MPa"] if good else None for at, good in found]
                    self.assertEqual(row["fine_MPa"], values, (variant, c, station))
                    kept = [value for value in values if value is not None]
                    self.assertEqual(row["largest_over_smallest"], rounded(max(kept) / min(kept), KEPT) if len(kept) > 1 else None)
                travel = [records[f"{variant}__{joint}__fine"]["cases"][c]["compliance"]
                          if summary["convergence"][f"{variant}__{joint}"]["travel"][c]["converged"] else None for joint in JOINTS]
                self.assertEqual(block["travel_per_unit_load"], travel)
                moving = [moved for moved in travel if moved is not None]
                self.assertEqual(block["travel_largest_over_smallest"],
                                 rounded(max(moving) / min(moving), KEPT) if len(moving) > 1 else None, (variant, c))
            for case, bound in itertools.product(loads["cases"], BOUNDS):
                row = comparisons["by_joint"]["load_cases"][variant][case["name"]][bound]
                tops, places, moved, strays = [], [], [], []
                value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
                for j, joint in enumerate(JOINTS):
                    coarse, fine = (table["runs"][f"{variant}__{joint}__{level}"]["cases"] for level in LEVELS)
                    good, every = case_values(coarse, fine, case["name"], bound, rule)
                    strays.append(case_strays(coarse, fine, case["name"], bound, rule))
                    # A value counts or is reported as not converged, never both and never neither.
                    self.assertEqual(sorted(list(good) + list(strays[-1])), sorted(every), (variant, joint, case["name"]))
                    unsettled += len(strays[-1])
                    for station in every:
                        self.assertEqual(row["stations"][station]["fine_MPa"][j], good.get(station), (variant, case["name"], station))
                    tops.append(max(good.values()) if good else None)
                    places.append(max(good, key=good.get) if good else None)
                    # The travel of the bracket counts when the travel under every unit load of the case is converged.
                    travel_ok = all(summary["convergence"][f"{variant}__{joint}"]["travel"][c]["converged"] for c in UNIT if value[c])
                    moved.append(rounded(bracket_travel(case, bound, records[f"{variant}__{joint}__fine"]), KEPT)
                                 if travel_ok else None)
                    cell = summary["load_cases"]["cases"][case["name"]][bound][f"{variant}__{joint}"]
                    self.assertEqual(row["at_poor_element"][j], bool(good) and cell["at_poor_element"])
                self.assertEqual(row["largest_converged_MPa"], tops)
                # Where each joint has its largest converged value, and which joint has none: the page marks both.
                self.assertEqual((row["read_at"], row["no_converged_value"]), (places, [top is None for top in tops]))
                # The values that are not converged under each joint, with both levels: the page lists them.
                self.assertEqual(row["not_converged"], strays, (variant, case["name"], bound))
                self.assertEqual((row["bracket_travel_mm"], row["travel_not_converged"]), (moved, [m is None for m in moved]))
                kept = [value for value in tops if value is not None]
                self.assertEqual(row["largest_over_smallest"], rounded(max(kept) / min(kept), KEPT) if len(kept) > 1 else None)
                for station, at in row["stations"].items():
                    kept = [value for value in at["fine_MPa"] if value is not None]
                    self.assertEqual(at["largest_over_smallest"], rounded(max(kept) / min(kept), KEPT) if len(kept) > 1 else None)
                kept = [value for value in moved if value is not None]
                self.assertEqual(row["travel_largest_over_smallest"],
                                 rounded(max(kept) / min(kept), KEPT) if len(kept) > 1 else None)
                spreads += 1
        self.assertEqual(spreads, len(plan["variants"]) * len(loads["cases"]) * len(BOUNDS))
        # What the fine level gave: one pad value under one load case missed the rule, at both load levels.
        self.assertEqual(unsettled, 2)
        self.assertEqual(comparisons["by_joint"]["load_cases"]["t5_h95"]["cornering_1g"]["nominal"]["not_converged"],
                         [{}, {"pad": {"coarse_MPa": 19.5622, "fine_MPa": 20.686, "region": "bend", "at_poor_element": False}}, {}])

    def test_two_candidates_repeat_the_sizing_study(self):
        plan, runs, table, summary = read("plan.json"), read("results/runs.json"), readings(), read("results/summary.json")
        records = {record["name"]: record for record in runs["runs"]}
        theirs = {record["name"]: record for record in read("results/runs.json", SIZING)["runs"]}
        module = summarise()
        self.assertEqual(summary["reader_of_the_sizing_study_sha256"], sha256(SIZING / "summarise.py"))
        self.assertEqual(summary["sizing_study_files_sha256"],
                         {"sizing_runs": sha256(SIZING / "results/runs.json"),
                          "sizing_readings_coarse": sha256(SIZING / "results/readings-coarse.json"),
                          "sizing_readings_fine": sha256(SIZING / "results/readings-fine.json")})
        for variant, other in module.SAME_AS.items():
            v, w = plan["variants"][variant], read("plan.json", SIZING)["variants"][other]
            self.assertEqual({key: v[key] for key in w}, w)
            self.assertEqual(v["pad_height"], constant("carrier_model.py", "DESIGN", BASE)["pad_height"])
            self.assertEqual(summary["sizing_study"][variant]["repeats"], other)
            for level in LEVELS:
                mine, old = records[f"{variant}__washer__{level}"], theirs[f"{other}__{level}"]
                state = summary["sizing_study"][variant]["levels"][level]
                old_read = read(f"results/readings-{level}.json", SIZING)["runs"][f"{other}__{level}"]
                read_here = table["runs"][f"{variant}__washer__{level}"]
                with self.subTest(candidate=variant, level=level):
                    # The same mesh, by the counts and by the SHA-256 of the node positions that study recorded.
                    self.assertEqual((mine["nodes"], mine["elements"]), (old["nodes"], old["elements"]))
                    self.assertEqual(mine["kept"]["flat_positions_sha256"], old["kept"]["flat_positions_sha256"])
                    self.assertEqual((state["same_node_and_element_counts"], state["same_node_positions"]), (True, True))
                    self.assertEqual(state["same_deck"], mine["solve"]["deck_sha256"] == old["solve"]["deck_sha256"])
                    travel = {c: [mine["cases"][c]["compliance"], old["cases"][c]["compliance"]] for c in UNIT}
                    self.assertEqual(state["travel_per_unit_load_here_and_there"], travel)
                    self.assertEqual(state["largest_difference_of_the_travel_per_unit_load"],
                                     rounded(max(abs(a / b - 1) for a, b in travel.values()), KEPT))
                    worst, same_node, count = 0.0, 0, 0
                    for c in UNIT:
                        for station, at in old_read["unit"][c]["stations"].items():
                            here = read_here["unit"][c]["stations"][station]["value"]
                            self.assertEqual(state["station_values_MPa_here_and_there"][c][station],
                                             [here["von_mises_MPa"], at["value"]["von_mises_MPa"]])
                            worst = max(worst, abs(here["von_mises_MPa"] / at["value"]["von_mises_MPa"] - 1))
                            same_node += here["node"] == at["value"]["node"]
                            count += 1
                    self.assertEqual((state["station_values_per_unit_load"], state["read_at_the_same_nodes"]), (count, same_node))
                    self.assertEqual(count, len(UNIT) * 8)
                    self.assertEqual(state["largest_difference_of_a_station_value"], rounded(worst, KEPT))

    def test_summary_and_page_follow_from_the_committed_files(self):
        module = summarise()
        summary, comparisons, page = module.from_committed()
        self.assertEqual(module.summary_text(summary), (STUDY / "results/summary.json").read_text(encoding="utf-8"))
        self.assertEqual(module.summary_text(comparisons), (STUDY / "results/comparisons.json").read_text(encoding="utf-8"))
        self.assertEqual(page, (STUDY / "RESULTS.md").read_text(encoding="utf-8"))
        # The README quotes the list the page starts with, word for word, and nothing else from the results.
        readme = (STUDY / "README.md").read_text(encoding="utf-8")
        items = module.B.short_list(page)
        self.assertGreaterEqual(len(items), 8)
        self.assertEqual(module.B.readme_with(readme, page), readme)
        quoted = readme.split(module.B.MARKS[0], 1)[1].split(module.B.MARKS[1], 1)[0]
        self.assertEqual([line for line in quoted.split("\n") if line], items)
        self.assertIs(summary["plan_is_the_file_as_it_is"], True)
        self.assertEqual(set(summary["sources_are_the_files_as_they_are"].values()), {True})
        self.assertEqual({row["stress_file_is_the_recorded_one"] for row in summary["runs"]["rows"]}, {True})
        self.assertEqual(summary["reader_of_the_bend_radius_study_sha256"], sha256(BEND / "summarise.py"))
        # The page gives the limits of the study as the frozen plan words them.
        self.assertIn(read("plan.json")["limits"], page)

    def test_page_prints_what_the_results_hold(self):
        """What a reader meets first on the page, worked out here again: the list it starts with, the candidates, the
        verdicts with the value behind each, the stations against the pad, the runs and the tables of the load cases."""
        plan, runs, table = read("plan.json"), read("results/runs.json"), readings()
        summary, loads = read("results/summary.json"), read("loads-v2.json", BASE)
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        variants = list(plan["variants"])
        tag = {variant: f"{v['t']:g}/{v['pad_height']:g}" for variant, v in plan["variants"].items()}
        candidates, cases, zone = summary["candidates"], summary["load_cases"]["cases"], summary["zone"]
        records = {record["name"]: record for record in runs["runs"]}
        crit = plan["criteria"]
        rule = crit["convergence"]["station_stress_change_below"]
        top_load = BOUNDS[-1]

        def names(found) -> str:
            return ", ".join(tag[variant] for variant in variants if variant in found) or "none"

        # --- Screening: the two tables of verdicts, the comparisons named under them, the stations against the pad.
        screening = page_section(page, "Screening")
        self.assertIn(f"Limits: {printed(LIMITS_MPA['service'])} MPa for the service cases, {printed(LIMITS_MPA['abuse'])} "
                      f"MPa for the abuse cases, {TRAVEL_LIMIT_MM:g} mm of travel of the bracket for the service cases.",
                      "\n".join(screening))
        at_nominal, at_highest, against_the_pad = page_tables(screening)
        ruling = {}
        for bound, (head, rows) in zip(BOUNDS, (at_nominal, at_highest)):
            self.assertEqual(head, ["Candidate", *JOINT_TEXT.values(), "The three together"])
            self.assertIn(f"At the {BOUND_TEXT[bound]} load (in brackets the largest converged stress over its limit, with "
                          "its load case and where it was read):", screening)
            wanted = []
            for variant in variants:
                cells = []
                for joint in JOINTS:
                    key, state = f"{variant}__{joint}", candidates[variant][bound]["joints"][joint]
                    top, tied = governing(cases, key, bound)
                    text = state["verdict"]
                    if tied:
                        name = state["largest_stress_over_its_limit"]["case"]
                        self.assertIn(name, tied, (key, bound))
                        cell = cases[name][bound][key]
                        ruling[key, bound] = (name, cell)
                        rim = ""
                        if cell["station"] == PAD:
                            rim = ", " + rim_words(pad_place(table["runs"][f"{key}__fine"], name, bound))
                        text += (f" ({factor(top)}{' ‡' if cell['at_poor_element'] else ''}: {words(name)}, "
                                 f"{strip_words(cell['station'])}, {REGION_TEXT[cell['region']]}{rim})")
                    cells.append(text)
                verdicts = {candidates[variant][bound]["joints"][joint]["verdict"] for joint in JOINTS}
                together = verdicts.pop() if len(verdicts) == 1 else "depends on the joint"
                self.assertEqual(candidates[variant][bound]["verdict"], together, (variant, bound))
                wanted.append([tag[variant], *cells, together])
            self.assertEqual(rows, wanted, bound)
        notes = []
        for variant in variants:
            for bound, joint in itertools.product(BOUNDS, JOINTS):
                key, state = f"{variant}__{joint}", candidates[variant][bound]["joints"][joint]
                where = f"{tag[variant]}, {JOINT_TEXT[joint]}, {BOUND_TEXT[bound]} load"
                for kind, items in (("Above a limit", state["above"]), ("Within 5 % of a limit", state["close"])):
                    for item in items:
                        cell = cases[item["case"]][bound][key]
                        if item["what"] == "stress":
                            self.assertEqual((item["value"], item["limit"]), (cell["von_mises_MPa"], cases[item["case"]]["limit_MPa"]))
                            against = f"stress {item['value']:g} MPa against {item['limit']:g}"
                        else:
                            self.assertEqual((item["value"], item["limit"]), (cell["bracket_travel_mm"], TRAVEL_LIMIT_MM))
                            against = f"travel {printed(item['value'], 5)} mm against {item['limit']:g}"
                        notes.append(f"- {kind}: {where}: {against} ({words(item['case'])}).")
                for item in state["not_converged_below_its_limit"]:
                    notes.append(f"- Meets with a value that is not converged and below its limit: {where}: "
                                 f"{words(item['case'])} ({', '.join(strip_words(station) for station in item['values'])}).")
        self.assertEqual(bullets(screening), notes or ["- No comparison is above a limit or within 5 % of one."])
        head, rows = against_the_pad
        self.assertEqual(head, ["Candidate", *(f"{what}, {JOINT_TEXT[joint]}" for joint in JOINTS for what in ("Stations", "Pad"))])
        wanted = []
        for variant in variants:
            cells = []
            for joint in JOINTS:
                both = [over_the_limits(table, loads, f"{variant}__{joint}", bound, rule) for bound in BOUNDS]
                cells += [" / ".join(factor(at_stations) for at_stations, _ in both),
                          " / ".join(factor(in_pad) for _, in_pad in both)]
            wanted.append([tag[variant], *cells])
        self.assertEqual(rows, wanted)

        # --- In short: every item of the list.
        short = bullets(page_section(page, "In short"))
        solved = [record["name"] for record in runs["runs"] if record["status"] == "ok"]
        expected = [f"- {len(solved)} of {len(planned_jobs(plan))} runs solved and passed the checks on the balance of forces "
                    "and on the volume of the mesh."]
        in_zone = {variant: table["runs"][f"{variant}__washer__fine"]["bend_nodes_in_the_zone"] for variant in variants}
        clear = [variant for variant in variants if in_zone[variant] == 0]
        hidden = [variant for variant in variants if in_zone[variant] > 0]
        held = [in_zone[variant] for variant in hidden]
        expected.append(
            f"- Bends clear of the zone that is left out around the bolted joint: {names(clear)}."
            + (f" Not clear: {names(hidden)}, where {min(held):,} to {max(held):,} nodes of a bend lie in the zone at the "
               "fine level, so that the sheet beside the bolts is not read in full." if hidden else "")
            + (" By the drawing the same candidates are clear." if set(clear) == CLEAR_BY_THE_DRAWING
               else f" By the drawing: {names(CLEAR_BY_THE_DRAWING)}."))
        loose = [variant for variant in variants if zone[variant]["washer_seats_on_flat_web"] is False]
        seats = ", ".join(f"{zone[variant]['flat_web_at_a_bolt_mm']:g}" for variant in loose)
        expected.append("- By the drawing a washer of 20 mm seats on flat web in every candidate"
                        + (f" but {names(loose)} (flat web between a bolt centre and the nearest bend: {seats} mm)."
                           if loose else "."))
        for bound in BOUNDS:
            together = {variant: candidates[variant][bound]["verdict"] for variant in variants}
            groups = [f"{verdict}: {names([variant for variant in variants if together[variant] == verdict])}"
                      for verdict in ("meets", "does not meet", "undecided", "depends on the joint")
                      if verdict in together.values()]
            meets = sorted((variant for variant in variants if together[variant] == "meets"),
                           key=lambda variant: candidates[variant]["mass_kg"])
            near = [variant for variant in meets if any(candidates[variant][bound]["joints"][joint]["close"] for joint in JOINTS)]
            expected.append(
                f"- Screening at the {BOUND_TEXT[bound]} load, the three joints taken together: {'; '.join(groups)}. "
                + (f"The lightest that meets it under each joint is {tag[meets[0]]}, "
                   f"{printed(candidates[meets[0]]['mass_kg'])} kg." if meets
                   else "No candidate meets it under each of the three joints.")
                + (f" Meets it with a comparison within 5 % of a limit: {names(near)}." if near else ""))
        reasons = {}
        for variant in variants:
            for bound, joint in itertools.product(BOUNDS, JOINTS):
                state = candidates[variant][bound]["joints"][joint]
                if state["verdict"] == "undecided":
                    reasons.setdefault(state["why"], {}).setdefault(variant, []).append((bound, joint))
        for why, found in reasons.items():
            # Named with its joints when the reason holds under some of the three only, and with the load level when
            # it holds at one of the two only (or under other joints at one level than at the other).
            named = []
            for variant in (variant for variant in variants if variant in found):
                said = {}
                for bound in BOUNDS:
                    held = [joint for joint in JOINTS if (bound, joint) in found[variant]]
                    if held:
                        said[bound] = "" if len(held) == len(JOINTS) else " under the " + " and the ".join(
                            JOINT_TEXT[joint] for joint in held)
                if len(said) == len(BOUNDS) and len(set(said.values())) == 1:
                    named.append(tag[variant] + said[BOUNDS[0]])
                else:
                    named.append(tag[variant] + " and".join(f"{text} at the {BOUND_TEXT[bound]} load"
                                                            for bound, text in said.items()))
            expected.append(f"- Undecided because {why}: {', '.join(named)}.")
        # Between the joints: a converged value in one strip or in the pad, and the converged travel per unit load.
        spreads = {}
        for variant in variants:
            for case, bound in itertools.product(loads["cases"], BOUNDS):
                good = [case_values(*(table["runs"][f"{variant}__{joint}__{level}"]["cases"] for level in LEVELS),
                                    case["name"], bound, rule)[0] for joint in JOINTS]
                for station in set().union(*good):
                    values = [found[station] for found in good if station in found]
                    if len(values) > 1 and min(values) > 0:
                        spreads[variant, case["name"], bound, station] = rounded(max(values) / min(values), KEPT)
        moved = []
        for variant in variants:
            for c in UNIT:
                travel = [records[f"{variant}__{joint}__fine"]["cases"][c]["compliance"] for joint in JOINTS
                          if summary["convergence"][f"{variant}__{joint}"]["travel"][c]["converged"]]
                if len(travel) > 1 and min(travel) > 0:
                    moved.append(rounded(max(travel) / min(travel), KEPT))
        between = [line for line in short if line.startswith("- Between the three joints, ")]
        self.assertEqual(len(between), 1)
        said = re.fullmatch(r"- Between the three joints, a converged value read in one strip or in the pad under a load "
                            r"case differs by a factor of up to (\S+) \((.+)\), and the converged travel of the bracket per "
                            r"unit load by a factor of (\S+) to (\S+)\.", between[0])
        self.assertIsNotNone(said)
        widest = max(spreads.values())
        self.assertEqual((said[1], said[3], said[4]), (factor(widest), factor(min(moved)), factor(max(moved))))
        self.assertIn(said[2], {f"{tag[variant]}, {words(name)}, {BOUND_TEXT[bound]} load, {strip_words(station)}"
                                for (variant, name, bound, station), value in spreads.items() if value == widest})
        expected.append(between[0])
        # The height of the pad under 1 kN down, washer joint: against the lowest pad of the same sheet.
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            same = [variant for variant in variants if plan["variants"][variant]["t"] == t]
            lowest = min(same, key=lambda variant: plan["variants"][variant]["pad_height"])
            good = {}
            for variant in same:
                coarse, fine = (table["runs"][f"{variant}__washer__{level}"]["unit"]["FY"]["stations"] for level in LEVELS)
                good[variant] = {station: at["value"]["von_mises_MPa"] for station, at in fine.items()
                                 if change(coarse[station]["value"]["von_mises_MPa"], at["value"]["von_mises_MPa"]) < rule}
            tops = {variant: max((value for station, value in good[variant].items() if station != PAD), default=None)
                    for variant in same}
            if all(tops.values()):
                at_stations = ", ".join(factor(rounded(tops[variant] / tops[lowest], KEPT)) for variant in same)
                in_pad = ", ".join(factor(rounded(good[variant][PAD] / good[lowest][PAD], KEPT)
                                          if PAD in good[variant] and PAD in good[lowest] else None) for variant in same)
                tall = ", ".join(f"{plan['variants'][variant]['pad_height']:g}" for variant in same)
                expected.append(f"- {t:g} mm sheet under 1 kN down, washer joint, pads of {tall} mm: the largest converged "
                                f"station value is {at_stations} times that of the lowest pad (not always at the same "
                                f"station), and the pad value {in_pad} times (the pad of a candidate whose bends are not "
                                "clear is read in part only).")
        for variant in REPEATS:
            at_stations, in_pad = over_the_limits(table, loads, f"{variant}__washer", top_load, rule)
            if at_stations is not None and in_pad is not None:
                expected.append(f"- {tag[variant]} under the washer joint at the highest load: compared at the eight "
                                "stations alone, as the verdicts of the earlier studies were, the largest converged stress "
                                f"comes to {factor(at_stations)} of its limit; the pad value, which enters a verdict here "
                                f"for the first time, comes to {factor(in_pad)}.")
        # Where the value that governs sits, at the highest load.
        highest = {key: found for (key, bound), found in ruling.items() if bound == top_load}
        in_the_pad = {key: name for key, (name, cell) in highest.items() if cell["station"] == PAD}
        if highest:
            in_a_bend = sum(highest[key][1]["region"] == "bend" for key in in_the_pad)
            expected.append(f"- At the highest load the largest converged stress over its limit is the pad value for "
                            f"{len(in_the_pad)} of {len(highest)} candidates and joints"
                            + (f", read in a bend in {in_a_bend} of them." if in_the_pad else "."))
        if in_the_pad:
            places = [pad_place(table["runs"][f"{key}__fine"], name, top_load) for key, name in in_the_pad.items()]
            below = [at for at in places if at["below_the_floor_of_the_zone"]]
            beside = [at["from_the_zone_mm"] for at in places if not at["below_the_floor_of_the_zone"]]
            expected.append(f"- Of those {len(in_the_pad)} pad values, {len(below)} lie below the floor of the zone around "
                            "the bolted joint, inside its rim in plan"
                            + (f"; the others lie {min(beside):g} to {max(beside):g} mm outside the rim." if beside else "."))
        again = [(variant, other, summary["sizing_study"][variant]["levels"]["fine"]) for variant, other in REPEATS.items()]
        if all(state for _, _, state in again):
            parts = []
            for variant, other, state in again:
                gap = state["largest_difference_of_a_station_value"]
                parts.append(f"{tag[variant]} under the washer joint repeats {other[1:].replace('_d', '/')} of the sizing "
                             f"study on {'the same mesh' if state['same_node_positions'] else 'another mesh'}; largest "
                             "difference of a station value per unit load: "
                             + ("—" if gap is None else "none" if gap == 0 else f"{100 * gap:.4f} %"))
            expected.append("- " + "; ".join(parts) + ".")
        done = [state for state in summary["convergence"].values() if state["complete"]]
        self.assertEqual(len(done), len(variants) * len(JOINTS))
        expected.append(f"- {sum(state['station_values_converged'] for state in done)} of "
                        f"{sum(state['station_values'] for state in done)} station and pad values per unit load changed by "
                        "less than 5 % from the coarse to the fine level.")
        # Under a load case every value is judged again; the ones that missed the rule are named.
        adrift = {}
        for variant in variants:
            for case, bound in itertools.product(loads["cases"], BOUNDS):
                for joint in JOINTS:
                    for station in case_strays(*(table["runs"][f"{variant}__{joint}__{level}"]["cases"] for level in LEVELS),
                                               case["name"], bound, rule):
                        adrift.setdefault((variant, joint, case["name"], station), []).append(bound)
        expected.append(
            f"- Under the load cases {len(adrift)} station or pad value{'' if len(adrift) == 1 else 's'} "
            f"{'is' if len(adrift) == 1 else 'are'} not converged, and compared with nothing: "
            + "; ".join(f"{tag[variant]}, {JOINT_TEXT[joint]}, {words(name)}, {strip_words(station)}"
                        for variant, joint, name, station in adrift) + "."
            if adrift else "- Under the load cases every station and pad value is converged.")
        self.assertEqual(short, expected)

        # --- The candidates.
        (head, rows), = page_tables(page_section(page, "The candidates"))
        self.assertEqual(len(head), 8)
        wanted = []
        for variant in variants:
            v, state = plan["variants"][variant], zone[variant]
            nodes = [table["runs"][f"{variant}__washer__{level}"]["bend_nodes_in_the_zone"] for level in LEVELS]
            wanted.append([tag[variant], f"{v['t']:g}", f"{v['pad_height']:g}", printed(candidates[variant]["mass_kg"]),
                           printed(state["flat_web_at_a_bolt_mm"], 4), "yes" if state["washer_seats_on_flat_web"] else "no",
                           " / ".join(f"{count:,}" for count in nodes), "yes" if nodes[-1] == 0 else "no"])
        self.assertEqual(rows, wanted)

        # --- What ran.
        ran = page_section(page, "What ran")
        (head, rows), = page_tables(ran)
        self.assertEqual(len(head), 8)
        wanted, balance, volume = [], 0.0, 0.0
        for variant in variants:
            for level in LEVELS:
                three = [records[f"{variant}__{joint}__{level}"] for joint in JOINTS]
                gap = max(abs(record["volume_flat_mesh_mm3"] / record["volume_drawn_mm3"] - 1) for record in three)
                volume = max(volume, gap)
                balance = max([balance] + [max(case["equilibrium"]["relative_force"], case["equilibrium"]["relative_moment"])
                                           for record in three for case in record["cases"].values()])
                first = three[0]
                wanted.append([tag[variant], level, f"{first['nodes']:,}", f"{first['elements']:,}",
                               printed(first["min_element_quality_sicn"]), str(first["elements_below_quality"]),
                               " / ".join(f"{first['held_nodes'][joint]:,}" for joint in JOINTS),
                               f"{100 * rounded(gap, KEPT):.3f} %"])
        self.assertEqual(rows, wanted)
        self.assertIn(f"{len(runs['runs'])} runs: each candidate is meshed once per level", "\n".join(ran))
        self.assertIn(f"- Balance of forces: at most {printed(rounded(balance, KEPT))} against a limit of "
                      f"{crit['equilibrium_relative_residual_at_most']:g}. Mesh volume before the bar is bent: within "
                      f"{100 * rounded(volume, KEPT):.3f} % of the drawn solid, against {100 * crit['mesh_volume_within']:.1f} %.",
                      ran)

        # --- Under the load cases: the largest converged value and the largest converged travel of the three joints.
        under = page_section(page, "Under the load cases")
        at_nominal, at_highest, travels = page_tables(under)
        for bound, (head, rows) in zip(BOUNDS, (at_nominal, at_highest)):
            self.assertEqual(head, ["Load case", "Limit, MPa", *tag.values()])
            self.assertIn(f"At the {BOUND_TEXT[bound]} load:", under)
            wanted = []
            for case in loads["cases"]:
                cells = []
                for variant in variants:
                    three = [cases[case["name"]][bound][f"{variant}__{joint}"] for joint in JOINTS]
                    values = [(cell["von_mises_MPa"], j) for j, cell in enumerate(three)
                              if cell and cell["von_mises_MPa"] is not None]
                    # Marked when a joint has no converged value, or when a value under one of the joints is left out.
                    left_out = any(case_strays(*(table["runs"][f"{variant}__{joint}__{level}"]["cases"] for level in LEVELS),
                                               case["name"], bound, rule) for joint in JOINTS)
                    gone = " †" if left_out or any(cell and cell["von_mises_MPa"] is None for cell in three) else ""
                    if not values:
                        cells.append(gone.strip() or "—")
                        continue
                    top, j = max(values)
                    kept = [value for value, _ in values]
                    apart = rounded(max(kept) / min(kept), KEPT) if len(kept) > 1 and min(kept) > 0 else None
                    cells.append(printed(top) + gone + (" ‡" if three[j]["at_poor_element"] else "") + f" ({factor(apart)})")
                limit = LIMITS_MPA.get(case["tier"])
                wanted.append([words(case["name"]), "—" if limit is None else printed(limit), *cells])
            self.assertEqual(rows, wanted, bound)
        head, rows = travels
        self.assertEqual(head, ["Candidate", "Nominal load", "Highest load"])
        wanted, dropped = [], {}
        for variant in variants:
            cells = []
            for bound in BOUNDS:
                largest, gone = [], ""
                for case in loads["cases"]:
                    if case["tier"] != "service":
                        continue
                    value = {c: case.get(COMPONENT[c], {}).get(bound, 0.0) for c in UNIT}
                    under_the_joints = []
                    for joint in JOINTS:
                        key = f"{variant}__{joint}"
                        cell = cases[case["name"]][bound][key]
                        if cell is None:
                            continue
                        if all(summary["convergence"][key]["travel"][c]["converged"] for c in UNIT if value[c]):
                            under_the_joints.append(cell["bracket_travel_mm"])
                        else:
                            gone = " †"
                            dropped.setdefault((variant, case["name"], joint), []).append(
                                f"{printed(cell['bracket_travel_mm'])} mm at the {BOUND_TEXT[bound]} load")
                    if under_the_joints:
                        largest.append((max(under_the_joints), case["name"]))
                cells.append(gone.strip() or "—" if not largest
                             else f"{printed(max(largest)[0])}{gone} ({words(max(largest)[1])})")
            wanted.append([tag[variant], *cells])
        self.assertEqual(rows, wanted)
        # A travel that is left out of that table because it is not converged is named under it, with its value.
        self.assertEqual(bullets(under), [
            f"- † {tag[variant]}: the travel under {words(name)} under the {JOINT_TEXT[joint]} is not converged and is "
            f"left out: {' and '.join(found)}." for (variant, name, joint), found in dropped.items()])
        self.assertEqual(sorted(dropped), [("t4_h115", "launch_first_gear", "washer")])

    def test_page_prints_its_other_tables(self):
        """The tables further down the page, worked out here again: the three joints on one mesh, convergence, the pad
        and the stations under the unit loads, the largest stress of the field, the sizing study and the bent strip."""
        plan, runs, table = read("plan.json"), read("results/runs.json"), readings()
        summary, strip = read("results/summary.json"), read("results/strip-check.json")
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        variants = list(plan["variants"])
        tag = {variant: f"{v['t']:g}/{v['pad_height']:g}" for variant, v in plan["variants"].items()}
        records = {record["name"]: record for record in runs["runs"]}
        crit = plan["criteria"]
        rule, travel_rule = crit["convergence"]["station_stress_change_below"], crit["convergence"]["compliance_change_below"]

        def unit(variant, joint, level, c) -> dict:
            return table["runs"][f"{variant}__{joint}__{level}"]["unit"][c]

        def travel(variant, joint, level, c) -> float:
            return records[f"{variant}__{joint}__{level}"]["cases"][c]["compliance"]

        def value(variant, joint, level, c, station) -> dict:
            return unit(variant, joint, level, c)["stations"][station]["value"]

        def settled(variant, joint, c, station) -> bool:
            return change(*(value(variant, joint, level, c, station)["von_mises_MPa"] for level in LEVELS)) < rule

        def mark(variant, joint, c, station) -> str:
            return " ‡" if any(value(variant, joint, level, c, station).get("at_poor_element") for level in LEVELS) else ""

        # --- The three joints on one mesh: the travel per unit load as the fine runs recorded it.
        section = page_section(page, "The three joints on one mesh")
        (head, rows), = page_tables(section)
        self.assertEqual(head, ["Candidate", "Unit load", *JOINT_TEXT.values(), "Hole walls over bracket face"])
        wanted, out_of_order = [], []
        for variant in variants:
            for c in UNIT:
                moved = [travel(variant, joint, "fine", c) for joint in JOINTS]
                wanted.append([tag[variant], UNIT_TEXT[c], *(printed(x, 4) for x in moved), factor(moved[0] / moved[-1])])
            for level in LEVELS:
                three = [[travel(variant, joint, level, c) for joint in JOINTS] for c in UNIT]
                if any(more > less * (1 + crit["joints_order"]["within"]) for moved in three for less, more in zip(moved, moved[1:])):
                    out_of_order.append(f"{tag[variant]} at the {level} level")
        self.assertEqual(rows, wanted)
        self.assertIn("The order holds " + ("in every candidate at both levels" if not out_of_order
                                            else "except in " + ", ".join(out_of_order))
                      + ". Millimetres per newton for the three forces, radians per newton millimetre for the couple.", section)

        # --- Convergence: the change of the travel, the counts of values within the rule, and every value outside it.
        section = page_section(page, "Convergence")
        (head, rows), = page_tables(section)
        self.assertEqual(len(head), 5)
        wanted, stray = [], []
        loose_parts = all_parts = 0
        for variant in variants:
            for joint in JOINTS:
                changes = []
                for c in UNIT:
                    moved = change(travel(variant, joint, "coarse", c), travel(variant, joint, "fine", c))
                    changes.append(f"{100 * rounded(moved, KEPT):.2f} %" + ("" if moved < travel_rule else " †"))
                good = total = good_parts = parts = 0
                for c in UNIT:
                    before, after = (unit(variant, joint, level, c)["stations"] for level in LEVELS)
                    for station in after:
                        total += 1
                        good += settled(variant, joint, c, station)
                        a, b = before[station]["value"], after[station]["value"]
                        if not settled(variant, joint, c, station):
                            stray.append(
                                f"- Not converged: {tag[variant]}, {JOINT_TEXT[joint]}, {UNIT_TEXT[c]}, {strip_words(station)}: "
                                f"{printed(a['von_mises_MPa'])} MPa at the coarse level, {printed(b['von_mises_MPa'])}"
                                f"{mark(variant, joint, c, station)} MPa at the fine level "
                                f"({100 * change(a['von_mises_MPa'], b['von_mises_MPa']):.1f} %), {REGION_TEXT[b['region']]}.")
                        for region in REGIONS:
                            a, b = before[station]["regions"][region], after[station]["regions"][region]
                            if a and b:
                                parts += 1
                                good_parts += change(a["von_mises_MPa"], b["von_mises_MPa"]) < rule
                wanted.append([tag[variant], JOINT_TEXT[joint], ", ".join(changes), f"{good} of {total}", f"{good_parts} of {parts}"])
                loose_parts, all_parts = loose_parts + parts - good_parts, all_parts + parts
        self.assertEqual(rows, wanted)
        # Under a load case every value is judged again: each one that missed the rule, at each load level, with both
        # mesh levels.
        adrift = {}
        for variant in variants:
            for case, bound in itertools.product(read("loads-v2.json", BASE)["cases"], BOUNDS):
                for joint in JOINTS:
                    beyond = case_strays(*(table["runs"][f"{variant}__{joint}__{level}"]["cases"] for level in LEVELS),
                                         case["name"], bound, rule)
                    for station, at in beyond.items():
                        adrift.setdefault((variant, joint, case["name"], station), {})[bound] = at
        reported = [f"- Not converged under a load case: {tag[variant]}, {JOINT_TEXT[joint]}, {words(name)}, "
                    f"{BOUND_TEXT[bound]} load, {strip_words(station)}: {printed(at['coarse_MPa'])} MPa at the coarse level, "
                    f"{printed(at['fine_MPa'])}{' ‡' if at['at_poor_element'] else ''} MPa at the fine level "
                    f"({100 * change(at['coarse_MPa'], at['fine_MPa']):.1f} %), {REGION_TEXT[at['region']]}."
                    for (variant, joint, name, station), levels in adrift.items() for bound, at in levels.items()]
        # The values per region that missed the rule are counted, over every candidate, joint and unit load.
        counted = [f"- {loose_parts} of {all_parts:,} values per region and unit load changed by 5 % or more. A value per "
                   "region is compared with nothing; the readings hold them all."] if loose_parts else []
        self.assertEqual(bullets(section), (stray or ["- Every station and pad value per unit load is converged."])
                         + (reported or ["- Every station and pad value under a load case is converged."]) + counted)
        # The mark for an element of poor quality: where no value on the page carries it, the legend says so.
        legend = next(line for line in page.split("\n") if line.startswith("- ‡ "))
        self.assertEqual(legend.endswith(" No value on this page was read at such a node."), page.count("‡") == 1)

        # --- Under the unit loads: the pad and the largest converged station value, against the lowest pad of the sheet.
        section = page_section(page, "Under the unit loads: the pad and the stations")
        tables = page_tables(section)
        self.assertEqual(len(tables), len(UNIT))
        lowest = {variant: min((other for other in variants if plan["variants"][other]["t"] == plan["variants"][variant]["t"]),
                               key=lambda other: plan["variants"][other]["pad_height"]) for variant in variants}
        for c, (head, rows) in zip(UNIT, tables):
            self.assertIn(f"{UNIT_TEXT[c]}:", section)
            self.assertEqual(head, ["Candidate", *(f"Pad, {JOINT_TEXT[joint]}" for joint in JOINTS),
                                    *(f"Largest converged station value, {JOINT_TEXT[joint]}" for joint in JOINTS),
                                    "Where the pad value sits (washers)", "Where the largest converged station value sits (washers)"])
            tops = {}
            for variant in variants:
                for joint in JOINTS:
                    best = None         # the first of the eight stations with the largest converged value; the pad is no station
                    for station in unit(variant, joint, "fine", c)["stations"]:
                        stress = value(variant, joint, "fine", c, station)["von_mises_MPa"]
                        if station != PAD and settled(variant, joint, c, station) and (best is None or stress > best[0]):
                            best = (stress, station)
                    tops[variant, joint] = best
            wanted = []
            for variant in variants:
                cells = []
                for joint in JOINTS:
                    mine, base = (value(v, joint, "fine", c, PAD)["von_mises_MPa"] for v in (variant, lowest[variant]))
                    both = settled(variant, joint, c, PAD) and settled(lowest[variant], joint, c, PAD)
                    cells.append(printed(mine) + ("" if settled(variant, joint, c, PAD) else " †") + mark(variant, joint, c, PAD)
                                 + f" ({factor(rounded(mine / base, KEPT) if both else None)})")
                for joint in JOINTS:
                    mine, base = tops[variant, joint], tops[lowest[variant], joint]
                    cells.append("—" if not mine else f"{printed(mine[0])}{mark(variant, joint, c, mine[1])} "
                                                      f"({factor(rounded(mine[0] / base[0], KEPT) if base else None)})")
                at, top = value(variant, "washer", "fine", c, PAD), tops[variant, "washer"]
                region = REGION_TEXT[value(variant, "washer", "fine", c, top[1])["region"]] if top else None
                wanted.append([tag[variant], *cells, f"{REGION_TEXT[at['region']]}, {rim_words(at)}",
                               f"{strip_words(top[1])}, {region}" if top else "—"])
            self.assertEqual(rows, wanted, c)

        # --- The largest stress of the field, with where it sits.
        (head, rows), = page_tables(page_section(page, "The largest stress of the field"))
        self.assertEqual(head, ["Candidate", "Joint", *UNIT_TEXT.values()])
        wanted = []
        for variant in variants:
            for joint in JOINTS:
                cells = []
                for c in UNIT:
                    coarse, fine = (unit(variant, joint, level, c)["field_peak"] for level in LEVELS)
                    cells.append(printed(fine["von_mises_MPa"])
                                 + ("" if change(coarse["von_mises_MPa"], fine["von_mises_MPa"]) < rule else " †")
                                 + (" ‡" if any(peak.get("at_poor_element") for peak in (coarse, fine)) else "")
                                 + f" ({REGION_TEXT[fine['region']]}, {fine['from_the_nearest_bolt_centre_mm']:g} mm from a bolt "
                                 f"centre, {rim_words(fine)})")
                wanted.append([tag[variant], JOINT_TEXT[joint], *cells])
        self.assertEqual(rows, wanted)

        # --- Against the sizing study, and the bent strip.
        (head, rows), = page_tables(page_section(page, "Against the sizing study"))
        self.assertEqual(len(head), 8)
        wanted = []
        for variant, other in REPEATS.items():
            for level in LEVELS:
                state = summary["sizing_study"][variant]["levels"][level]
                wanted.append([tag[variant], other[1:].replace("_d", "/"), level] + (["—"] * 5 if not state else [
                    "yes" if state["same_node_and_element_counts"] else "no", "yes" if state["same_node_positions"] else "no",
                    "yes" if state["same_deck"] else "no", gap_words(state["largest_difference_of_the_travel_per_unit_load"]),
                    gap_words(state["largest_difference_of_a_station_value"])
                    + f" ({state['read_at_the_same_nodes']} of {state['station_values_per_unit_load']} at the same node)"]))
        self.assertEqual(rows, wanted)
        section = page_section(page, "The bent strip")
        (head, rows), = page_tables(section)
        self.assertEqual(len(head), 6)
        self.assertEqual(rows, [[f"{row['t_mm']:g}", f"{row['inside_radius_mm']:g}", f"{row['bend_size_mm']:g}", row["level"],
                                 f"{row['nodes']:,}", f"{row['inside']['whole_width']['mean']:.3f}"] for row in strip["rows"]])
        missed = [key for key, met in strip["met"].items() if not met]
        self.assertIn(f"The limit is {100 * crit['bent_strip']['mean_inside_stress_within']:.0f} % at the "
                      f"{crit['bent_strip']['at_level']} level: "
                      + ("met for every sheet thickness." if not missed else "not met for " + ", ".join(missed) + ".")
                      + (" The strip ran with the stamp of the runs." if strip["stamp"] == runs["stamp"]
                         else " The strip did not run with the stamp of the runs."), section)

    def test_readme_quotes_what_the_results_hold(self):
        """The six points the README draws from the tables, under "What the runs show": every number in them, and
        what they say of a verdict, worked out here from the summary, the comparisons, the run records and the
        readings. So are the numbers of items 10 and 11 and of "Run it again" that those files hold."""
        plan, table, loads = read("plan.json"), readings(), read("loads-v2.json", BASE)
        summary, comparisons = read("results/summary.json"), read("results/comparisons.json")
        candidates, heights = summary["candidates"], comparisons["pad_height"]
        rule = plan["criteria"]["convergence"]["station_stress_change_below"]
        readme = " ".join((STUDY / "README.md").read_text(encoding="utf-8").split())
        top_load = BOUNDS[-1]

        def behind(variant, joint) -> dict:
            return candidates[variant][top_load]["joints"][joint]["largest_stress_over_its_limit"]

        def ratios(variant) -> dict:
            return {joint: behind(variant, joint)["over_its_limit"] for joint in JOINTS}

        def span(values) -> str:
            return f"{factor(min(values))} to {factor(max(values))}"

        # What a ratio is, as the README words it: read in the pad, in a bend, under rough road down, everywhere.
        for variant, joint in itertools.product(plan["variants"], JOINTS):
            top = behind(variant, joint)
            self.assertEqual((top["station"], top["region"], top["case"]), (PAD, "bend", "rough_road_down"), (variant, joint))
            # Below the floor of the zone for the pads of 95 mm, outside its rim for the others.
            self.assertEqual(top["below_the_floor_of_the_zone"], plan["variants"][variant]["pad_height"] == 95, (variant, joint))
            self.assertTrue(top["below_the_floor_of_the_zone"] or top["from_the_zone_mm"] > 0, (variant, joint))
        # 4/95 is the 4/40 of the sizing study on the same mesh, with the same station values.
        for level in LEVELS:
            again = summary["sizing_study"]["t4_h95"]["levels"][level]
            self.assertTrue(again["same_node_positions"] and again["largest_difference_of_a_station_value"] == 0, level)
        at_stations, in_pad = over_the_limits(table, loads, "t4_h95__washer", top_load, rule)
        first = ratios("t4_h95")
        self.assertEqual(rounded(in_pad, KEPT), first["washer"])
        self.assertLess(at_stations, 1)
        self.assertEqual(candidates["t4_h95"][top_load]["verdict"], "does not meet")
        self.assertIn(f"At the eight stations its ratio is {factor(rounded(at_stations, KEPT))}; that is what the sizing "
                      "study compared", readme)
        self.assertIn(f"the ratio is {factor(first['washer'])} under the washer joint, {factor(first['hole'])} under the "
                      f"hole joint and {factor(first['face'])} under the face joint.", readme)
        # The sizing study printed that stress against the limit on its own page, and used it in no verdict.
        beside_the_bolts = printed(behind("t4_h95", "washer")["von_mises_MPa"])
        self.assertIn(f"4/40: rough road down ({beside_the_bolts} against {LIMITS_MPA['service']:g})",
                      (SIZING / "RESULTS.md").read_text(encoding="utf-8"))
        self.assertEqual(readme.count(f"{beside_the_bolts} MPa against the limit of {LIMITS_MPA['service']:g}, as the largest "
                                      "stress of its field and used it in no verdict."), 2)
        # At the nominal load 4/95 and 4/105 are undecided, for their bends.
        low_load = BOUNDS[0]
        for variant in ("t4_h95", "t4_h105"):
            self.assertEqual({(state["verdict"], state["why"]) for state in candidates[variant][low_load]["joints"].values()},
                             {("undecided", "its bends are not clear of the zone around the bolted joint")}, variant)
        at_low_load = [state["largest_stress_over_its_limit"]["over_its_limit"]
                       for state in candidates["t4_h95"][low_load]["joints"].values()]
        self.assertIn(f"At the nominal load its ratio is {span(at_low_load)} and it is undecided, because its bends are not "
                      "clear of the zone.", readme)
        # 4 mm sheet on the taller pads.
        self.assertIn(f"Across the three joints the ratio is {span(ratios('t4_h105').values())} for 4/105, "
                      f"{span(ratios('t4_h115').values())} for 4/115 and {span(ratios('t4_h125').values())} for 4/125.", readme)
        # The value read in the pad falls with every step of the pad height, under each joint and in both sheets.
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            by_height = sorted((variant for variant, v in plan["variants"].items() if v["t"] == t),
                               key=lambda variant: plan["variants"][variant]["pad_height"])
            for joint in JOINTS:
                falling = [ratios(variant)[joint] for variant in by_height]
                self.assertEqual(falling, sorted(set(falling), reverse=True), (t, joint))
        self.assertEqual(candidates["t4_h105"][top_load]["verdict"], "does not meet")
        on_the_limit = candidates["t4_h115"][top_load]
        self.assertEqual(on_the_limit["verdict"], "depends on the joint")
        self.assertEqual({joint: state["verdict"] for joint, state in on_the_limit["joints"].items()},
                         {"hole": "does not meet", "washer": "undecided", "face": "does not meet"})
        self.assertEqual(on_the_limit["joints"]["washer"]["why"], "the travel of the bracket is not converged")
        for joint in ("hole", "face"):
            self.assertTrue(1 < ratios("t4_h115")[joint] < 1.01, joint)
        self.assertLess(ratios("t4_h115")["washer"], 1)
        off_the_limit = {joint: f"{100 * abs(value - 1):.2f}" for joint, value in ratios("t4_h115").items()}
        self.assertIn(f"above it by {off_the_limit['hole']} % under the hole joint and by {off_the_limit['face']} % under the "
                      f"face joint, where it does not meet the screening, and {off_the_limit['washer']} % below it under the "
                      "washer joint, where it is undecided.", readme)
        moved = {(key, c): state["travel"][c] for key, state in summary["convergence"].items() for c in UNIT}
        self.assertEqual([where for where, travel in moved.items() if not travel["converged"]], [("t4_h115__washer", "MZ")])
        self.assertIn(f"the travel per unit couple changed by {100 * moved['t4_h115__washer', 'MZ']['change']:.2f} % "
                      "between the two meshes", readme)
        # That rule is all that leaves it undecided there: one service case uses the couple, and its travel itself
        # changed far less than the rule allows and lies far below its limit.
        records = {record["name"]: record for record in read("results/runs.json")["runs"]}
        with_couple = [case for case in loads["cases"] if case["tier"] == "service"
                       and any(case.get(COMPONENT["MZ"], {}).get(bound) for bound in BOUNDS)]
        self.assertEqual([case["name"] for case in with_couple], ["launch_first_gear"])
        travel = {(bound, level): bracket_travel(with_couple[0], bound, records[f"t4_h115__washer__{level}"])
                  for bound, level in itertools.product(BOUNDS, LEVELS)}
        drift = {f"{100 * change(travel[bound, 'coarse'], travel[bound, 'fine']):.2f}" for bound in BOUNDS}
        self.assertEqual(len(drift), 1)
        self.assertIn(f"One service case uses the couple, {words('launch_first_gear')}. Its travel changed by {drift.pop()} % "
                      f"and comes to {travel[top_load, 'fine'] / TRAVEL_LIMIT_MM:.2f} of its limit at the highest load.", readme)
        for bound in BOUNDS:
            held = candidates["t4_h115"][bound]["joints"]["washer"]
            self.assertEqual([(item["case"], item["what"]) for item in held["not_decided"]],
                             [("launch_first_gear", "the travel of the bracket is not converged")], bound)
            self.assertEqual(held["above"], [], bound)
        # Without it: at the nominal load the other two joints meet, so 4/115 would meet under each joint and be
        # lighter than 4/125; at the highest load it lies above the limit under two joints whatever the travel.
        self.assertEqual({joint: state["verdict"] for joint, state in candidates["t4_h115"][BOUNDS[0]]["joints"].items()},
                         {"hole": "meets", "washer": "undecided", "face": "meets"})
        self.assertLess(candidates["t4_h115"]["mass_kg"], candidates["t4_h125"]["mass_kg"])
        self.assertIn(f"4/115 would meet the screening at the nominal load under each joint, at "
                      f"{printed(candidates['t4_h115']['mass_kg'])} kg; at the highest load it lies above the limit under "
                      "two joints either way.", readme)
        lightest = ratios("t4_h125")
        self.assertEqual({candidates["t4_h125"][bound]["verdict"] for bound in BOUNDS}, {"meets"})
        self.assertIn(f"4/125 meets the screening under each joint, at {printed(candidates['t4_h125']['mass_kg'])} kg.", readme)
        # Its margin against the change allowed between two meshes, and against what the joint moves.
        self.assertGreater(max(lightest.values()), 1 - rule)
        self.assertLess(1 - max(lightest.values()), max(lightest.values()) / min(lightest.values()) - 1)
        margin = {joint: 1 - value for joint, value in lightest.items()}
        self.assertEqual(min(margin, key=margin.get), "hole")
        self.assertIn(f"Its margin is {100 * margin['hole']:.2f} % under the hole joint, {100 * margin['washer']:.2f} % under "
                      f"the washer joint and {100 * margin['face']:.2f} % under the face joint.", readme)
        # The smallest of them against what the two meshes, the bent strip and the three joints leave open.
        pads = {joint: [table["runs"][f"t4_h125__{joint}__{level}"]["cases"]["rough_road_down"][top_load][0]["stations"][PAD]
                        for level in LEVELS] for joint in JOINTS}
        before, after = (at["von_mises_MPa"] for at in pads["hole"])
        self.assertEqual(after, behind("t4_h125", "hole")["von_mises_MPa"])
        self.assertGreater(after, before)
        rose = change(before, after)
        strip_low = 1 - next(row["inside_mean"] for row in summary["bent_strip"]["rows"]
                             if row["t_mm"] == 4 and row["level"] == LEVELS[-1])
        apart = max(lightest.values()) / min(lightest.values()) - 1
        self.assertTrue(margin["hole"] < rule and margin["hole"] < strip_low and margin["hole"] < apart)
        self.assertLess(abs(margin["hole"] - rose), 0.0005)
        self.assertIn(f"about as large as the {100 * rose:.2f} % by which that value rose from the coarse to the fine mesh, "
                      f"smaller than the {100 * strip_low:.1f} % by which the bent strip of 4 mm sheet reads the inside of a "
                      f"bend low at the fine level, and smaller than the {100 * apart:.1f} % between the three joints.", readme)
        # Read on the inside surface of a bend, within the angles over which the bent strip is judged.
        self.assertIn("between 30 and 60 degrees", plan["criteria"]["bent_strip"]["rule"])
        read_at = [levels[-1] for levels in pads.values()]
        self.assertTrue(all(at["region"] == "bend" and at["bend_depth"] == 0 and 30 <= at["bend_angle_deg"] <= 60
                            for at in read_at))
        self.assertIn(f"{min(at['bend_angle_deg'] for at in read_at):g} to {max(at['bend_angle_deg'] for at in read_at):g} "
                      "degrees round it", readme)
        # 5 mm sheet.
        self.assertEqual({candidates["t5_h125"][bound]["verdict"] for bound in BOUNDS}, {"meets"})
        self.assertIn(f"5/125 meets the screening under each joint with a ratio of {span(ratios('t5_h125').values())}, at "
                      f"{printed(candidates['t5_h125']['mass_kg'])} kg.", readme)
        hidden = ("t5_h95", "t5_h105", "t5_h115")
        for variant in hidden:
            self.assertEqual(candidates[variant][top_load]["verdict"], "undecided")
            self.assertEqual({state["why"] for state in candidates[variant][top_load]["joints"].values()},
                             {"its bends are not clear of the zone around the bolted joint"})
        self.assertIn("What is read of them gives ratios of "
                      + span([value for variant in hidden for value in ratios(variant).values()]) + ".", readme)
        # A taller pad is not better everywhere: the tallest pad against the lowest, and two load cases.
        tallest = ("t4_h125", "t5_h125")
        self.assertIn("Under 1 kN front to back the pad value of the tallest pad is "
                      + span([heights[joint]["FZ"]["stations"][PAD][variant]["over_the_lowest_pad"]
                              for joint in JOINTS for variant in tallest]) + " times that of the lowest.", readme)
        self.assertIn("the largest station value of the tallest pad is "
                      + span([heights[joint]["MZ"]["largest_station_value"][variant]["over_the_lowest_pad"]
                              for joint in ("hole", "washer") for variant in tallest])
                      + " times that of the lowest under the hole and washer joints.", readme)
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            same = sorted((variant for variant, v in plan["variants"].items() if v["t"] == t),
                          key=lambda variant: plan["variants"][variant]["pad_height"])
            for name, bound in itertools.product(("fore_aft_3g", "impact_11g"), BOUNDS):
                tops = [max(comparisons["by_joint"]["load_cases"][variant][name][bound]["largest_converged_MPa"])
                        for variant in same]
                self.assertEqual(tops, sorted(set(tops)), (t, name, bound))
                self.assertNotIn(name, {behind(variant, joint)["case"] for variant in same for joint in JOINTS})
        # Fore aft 3g is compared and stays below its limit; impact 11g has no limit and lies above the placeholder yield.
        under = {name: [comparisons["by_joint"]["load_cases"][variant][name][top_load]["largest_converged_MPa"]
                        for variant in plan["variants"]] for name in ("fore_aft_3g", "impact_11g")}
        tiers = {case["name"]: case["tier"] for case in loads["cases"]}
        self.assertEqual(tiers["fore_aft_3g"], "abuse")
        self.assertIn(f"Fore aft 3g stays below its limit, at {max(map(max, under['fore_aft_3g'])) / LIMITS_MPA['abuse']:.2f} of "
                      "it at most.", readme)
        self.assertNotIn(tiers["impact_11g"], LIMITS_MPA)
        self.assertIsNone(summary["load_cases"]["cases"]["impact_11g"]["limit_MPa"])
        self.assertGreater(min(map(min, under["impact_11g"])), LIMITS_MPA["abuse"])
        largest = [max(three) for three in under["impact_11g"]]
        self.assertIn(f"its values at the highest load, {printed(min(largest))} to {printed(max(largest))} MPa in this linear "
                      "model, lie above the placeholder yield in every candidate.", readme)
        # Pad values in the flat web on the rim of the zone, under the load along the bar and under the couple.
        on_the_rim = [(joint, c, variant) for joint in JOINTS for c in ("FX", "MZ")
                      for variant, cell in heights[joint][c]["stations"][PAD].items()
                      if cell["region"] == "web" and not cell["below_the_floor_of_the_zone"] and 0 <= cell["from_the_zone_mm"] < 0.5]
        of_all = sum(len(heights[joint][c]["stations"][PAD]) for joint in JOINTS for c in ("FX", "MZ"))
        self.assertIn(f"{len(on_the_rim)} of the {of_all} pad values sit in the flat web less than half a millimetre outside "
                      "the rim of the zone.", readme)
        # Convergence: every value per unit load, one pad value under a load case, one travel per unit load.
        self.assertTrue(all(state["station_values_converged"] == state["station_values"] for state in summary["convergence"].values()))
        adrift = {(variant, joint, name, station): at
                  for variant, rows in comparisons["by_joint"]["load_cases"].items() for name, row in rows.items()
                  for joint, found in zip(JOINTS, row[top_load]["not_converged"]) for station, at in found.items()}
        self.assertEqual(list(adrift), [("t5_h95", "washer", "cornering_1g", PAD)])
        (at,) = adrift.values()
        self.assertLess(at["fine_MPa"] / LIMITS_MPA["service"], 0.5)
        self.assertIn(f"which changed by {100 * change(at['coarse_MPa'], at['fine_MPa']):.1f} % and lies far below its "
                      "limit.", readme)
        same_value = comparisons["by_joint"]["load_cases"]["t5_h95"]["cornering_1g"][low_load]["not_converged"][
            JOINTS.index("washer")][PAD]
        self.assertIn(f"The value lies at {same_value['fine_MPa'] / LIMITS_MPA['service']:.2f} of its limit at the nominal "
                      f"load and at {at['fine_MPa'] / LIMITS_MPA['service']:.2f} at the highest", readme)
        # Item 11, as far as the committed files hold it. The regions against the drawn solid: within the rule, and
        # further off as the pad gets taller.
        self.assertIn("within 0.01 mm of one of the two bounding lines", plan["reading"]["regions"])
        off = {variant: max(max(table["runs"][f"{variant}__{joint}__{level}"]["regions_off_the_drawn_solid_mm"].values())
                            for joint in JOINTS for level in LEVELS) for variant in plan["variants"]}
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            rising = [off[variant] for variant in sorted((variant for variant, v in plan["variants"].items() if v["t"] == t),
                                                         key=lambda variant: plan["variants"][variant]["pad_height"])]
            self.assertEqual(rising, sorted(set(rising)), t)
        self.assertEqual((min(off, key=off.get), max(off, key=off.get)), ("t4_h95", "t5_h125"))
        self.assertLess(max(off.values()), 0.01)
        self.assertIn(f"gives {off['t4_h95']:g} mm for 4/95 and rises with the pad height to {off['t5_h125']:g} mm for 5/125, "
                      "just inside the 0.01 mm of the rule.", readme)
        # The two other ways to read "close": 5 % of the value, and one comparison per station.
        limit = LIMITS_MPA["service"]
        other = behind("t4_h105", "washer")["von_mises_MPa"]
        self.assertTrue(abs(other - limit) / other < rule <= abs(other / limit - 1))
        self.assertIn(f"that of 4/105 under the washer joint at the highest load ({printed(other)} MPa)", readme)
        edges = sorted(table["runs"]["t4_h95__washer__fine"]["cases"]["rough_road_down"][top_load][0]["stations"][station][
            "von_mises_MPa"] for station in ("pad_edge_left", "pad_edge_right"))
        self.assertTrue(all(abs(value / limit - 1) < rule for value in edges))
        self.assertIn(f"the two values at the pad edge of 4/95 under the washer joint ({printed(edges[0])} and "
                      f"{printed(edges[1])} MPa)", readme)
        # "Run it again": the time in the solver and the size of the result files, from the run records.
        spent = {level: [record["solve"]["wall_s"] / 60 for record in records.values() if record["level"] == level]
                 for level in LEVELS}
        self.assertTrue(1.4 < min(spent["coarse"]) and max(spent["coarse"]) < 2.5, spent["coarse"])
        self.assertTrue(5 < min(spent["fine"]) and max(spent["fine"]) < 10, spent["fine"])
        self.assertIn(f"{sum(map(sum, spent.values())):.0f} minutes of it in the solver: 1.5 to 2.5 minutes for a run of the "
                      "coarse level, 5 to 10 for a run of the fine level.", readme)
        self.assertIn(f"take {sum(record['kept']['result_file_bytes'] for record in records.values()) / 1e9:.1f} GB and stay "
                      "outside Git.", readme)
        # The sizing study says on its own page what this reading changes for the two candidates both studies ran.
        self.assertEqual({state["verdict"] for state in candidates["t4_h95"][top_load]["joints"].values()}, {"does not meet"})
        self.assertLess(max(ratios("t5_h95").values()), 1)
        self.assertEqual({candidates["t5_h95"][bound]["verdict"] for bound in BOUNDS}, {"undecided"})
        self.assertEqual(candidates["t4_h95"][low_load]["verdict"], "undecided")
        self.assertIn("Compared that way, 4/40 lies above the service limit at the highest load under each of three "
                      "idealisations of the bolted joint; 5/40 stays below its limits as far as it is read, and that study "
                      "leaves it undecided, as it leaves 4/40 at the nominal load, because the zone in which nothing is read "
                      "hides a part of their bends.", " ".join((SIZING / "README.md").read_text(encoding="utf-8").split()))

    def test_summary_claims_nothing(self):
        summary = read("results/summary.json")
        self.assertIs(summary["physical_validation"], False)
        self.assertIsNone(summary["strength_pass"])
        self.assertIs(summary["manufacturing_authorized"], False)
        self.assertEqual(summary["catalogue_status"], "concept")
        page = (STUDY / "RESULTS.md").read_text(encoding="utf-8")
        self.assertIn("Concept study only", page)
        self.assertIn("None of the three joints is the real joint", page)
        self.assertIn("placeholder yield, not to design allowables", page)

    def test_bent_strip_follows_its_closed_form(self):
        plan, strip, summary = read("plan.json"), read("results/strip-check.json"), read("results/summary.json")
        runs = read("results/runs.json")
        # The strip ran with the committed sources and plan, as the runs did.
        self.assertEqual(strip["stamp"], runs["stamp"])
        self.assertIs(summary["bent_strip_ran_with_the_stamp_of_the_runs"], True)
        self.assertIn("WIDTH, LEG, HELD, MOMENT = 6.0, 15.0, 4.0, 1000.0", (BEND / "strip_check.py").read_text(encoding="utf-8"))
        width, couple = 6.0, 1000.0
        rule = plan["criteria"]["bent_strip"]
        wanted = []
        for t in sorted({v["t"] for v in plan["variants"].values()}):
            for level, mesh in plan["mesh"]["levels"].items():
                wanted.append((t, 1.5 * t, round(t / mesh["elements_through_the_sheet_in_a_bend"], 3), level))
        self.assertEqual([(row["t_mm"], row["inside_radius_mm"], row["bend_size_mm"], row["level"]) for row in strip["rows"]], wanted)
        for row in strip["rows"]:
            t, a = row["t_mm"], row["inside_radius_mm"]
            straight = 6 * couple / (width * t ** 2)
            with self.subTest(sheet=t, level=row["level"]):
                for surface, r in (("inside", a), ("outside", a + t)):
                    exact = abs(golovin(a, a + t, r, couple / width))
                    self.assertAlmostEqual(row[surface]["exact_MPa"] / exact, 1.0, places=9)
                    self.assertAlmostEqual(row[surface]["exact_over_straight_beam"], exact / straight, places=9)
                if row["level"] == rule["at_level"]:
                    met = abs(row["inside"]["whole_width"]["mean"] - 1) <= rule["mean_inside_stress_within"]
                    self.assertEqual(strip["met"][f"t{t:g}"], met)
                    self.assertEqual(summary["bent_strip"]["met"][f"t{t:g}"], met)
        self.assertIs(summary["bent_strip"]["same_as_the_verdict_of_the_check"], True)

    def test_no_solver_output_is_committed(self):
        refused = {".frd", ".dat", ".inp", ".npz", ".npy", ".sta", ".cvg", ".msh", ".12d", ".log"}
        for path in STUDY.rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts:
                with self.subTest(file=path.name):
                    self.assertNotIn(path.suffix, refused)
                    self.assertLess(path.stat().st_size, 1 << 20)


if __name__ == "__main__":
    unittest.main()
