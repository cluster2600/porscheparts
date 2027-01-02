"""Tests for the concept drawing of the steel concept of the 993 Turbo engine carrier (1 January 2027).

The sheet is written by draw.py from the models and results of the concept studies. These tests do not take the
word of draw.py for what they can work out themselves:

- the sheet, its record and the table of the README are what draw.py writes from the committed files;
- every file it reads is the file as it is, and the two model files are those the pad-height study ran with;
- every length of the record is worked out here from study-inputs.json, from the plan of the pad-height study and
  from the constants of carrier_model.py, read with ast;
- the candidates, the one drawn and the masses are taken here from the summary of the pad-height study;
- what the sheet says of that study's screening is set against its plan, its summary and its README;
- every length stands on the sheet in the words the record gives, and no number stands on the sheet that the
  record does not hold;
- the sheet, the record and the README say what the drawing is not;
- the drawn lines are set against the solid of the studies: bend_model.draw builds it with Gmsh, and points either
  side of the drawn outline, of the sections, of the bolt holes and of the lines where the bends start are asked
  whether they lie in it; its volume is set against the mass on the sheet. Skipped where Gmsh is not installed;
- the view from above is set against the bend of the bar, worked out here from the constants of the model;
- the holes, the sections and the outline stand on the sheet where the scale puts them;
- the folder holds the four files and nothing else.

No test can see whether the sheet reads well. Its author looked at it as a picture on 1 January 2027.
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "parts" / "993-eng-carrier-0001" / "source"
HERE = SOURCE / "steel-concept-drawing-20270101"
BASE = SOURCE / "steel-concept-20261230"
BEND = SOURCE / "steel-concept-bend-radius-20261231"
PAD = SOURCE / "steel-concept-pad-height-20270101"
INPUTS = SOURCE / "web-geometry-20261223" / "study-inputs.json"
READ = {"carrier_model.py": BASE / "carrier_model.py", "bend_model.py": BEND / "bend_model.py",
        "study-inputs.json": INPUTS, "plan.json": PAD / "plan.json", "summary.json": PAD / "results" / "summary.json"}
DECISION = "docs/decisions/0026-engine-carrier-photo-estimates-in-concept-studies.md"
ASSUMED, PHOTO, CHOSEN = "assumption", "estimate from photographs (decision 0026)", "choice of this concept"
FROM_ASSUMED = "follows from the assumption and a choice of this concept"
FROM_PHOTO = "follows from an estimate from photographs (decision 0026) and a choice of this concept"
FLAG = {ASSUMED: "(A)", PHOTO: "(P)", CHOSEN: "(C)", FROM_ASSUMED: "(A+C)", FROM_PHOTO: "(P+C)"}
JOINTS = ("hole", "washer", "face")
BOUND = "max"                # the highest load
PROBE = 0.05                 # mm either side of a drawn line
BEYOND = 1.0                 # mm either side of a line where a bend starts
UNDER = 0.02                 # mm under the flat side of the web, where those points are asked
DENSITY = 7.85e-6            # kg per mm3, the steel the studies weigh the sheet with
NUMBER = r"\d+(?:\.\d+)?"
PAIR = r"(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)"
# Labels the repository allows only with linked evidence (AGENTS.md): none may stand on the sheet or in the README.
LABELS = ("accurate", "fitted", "tested", "safe", "released", "approved", "certified", "validated", "verified")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def constant(name: str) -> dict:
    """A constant of carrier_model.py, read from its source."""
    for node in ast.parse(READ["carrier_model.py"].read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == name:
            return ast.literal_eval(node.value)
    raise KeyError(name)


def drawing():
    spec = importlib.util.spec_from_file_location("carrier_concept_drawing_20270101", HERE / "draw.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def short(value: float) -> str:
    return f"{value:g}"


def several(value) -> list:
    return list(value) if isinstance(value, list) else [value]


def texts(svg: str) -> list[str]:
    """What the sheet says, text by text."""
    found = re.findall(r"<text[^>]*>([^<]*)</text>", svg)
    return [text.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&") for text in found]


def flowed(text: str) -> str:
    """A text without its line breaks and indents."""
    return " ".join(text.split())


def times_said(words: str, said: list[str]) -> int:
    """In how many texts of the sheet the words stand, not as the tail of a longer number or word."""
    return sum(bool(re.search(r"(?<![\w.])" + re.escape(words), text)) for text in said)


def box(path: str) -> tuple[float, float, float, float]:
    """Width, height, left and top of every point a path names."""
    points = [(float(x), float(y)) for x, y in re.findall(PAIR, path)]
    xs, ys = [x for x, _ in points], [y for _, y in points]
    return (max(xs) - min(xs), max(ys) - min(ys), min(xs), min(ys))


def unit(dx: float, dy: float) -> tuple[float, float]:
    length = math.hypot(dx, dy)
    return (dx / length, dy / length)


def along(points: list) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Points on a face of a folded edge, each with the unit tangent there; worked out here from its eight points:
    three straight pieces and two roundings, the ends of the sheet left out."""
    q, out = points, []
    for a, b in ((q[0], q[1]), (q[3], q[4]), (q[6], q[7])):
        tangent = unit(b[0] - a[0], b[1] - a[1])
        out += [((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), tangent) for f in (0.02, 0.2, 0.4, 0.6, 0.8, 0.98)]
    for a, c, b in ((q[1], q[2], q[3]), (q[4], q[5], q[6])):
        for i in range(1, 12):
            u = i / 12
            at = tuple((1 - u) ** 2 * a[j] + 2 * u * (1 - u) * c[j] + u * u * b[j] for j in (0, 1))
            out.append((at, unit(*(2 * (1 - u) * (c[j] - a[j]) + 2 * u * (b[j] - c[j]) for j in (0, 1)))))
    return out


class ConceptDrawingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.draw = drawing()
        cls.svg = (HERE / "concept-drawing.svg").read_text(encoding="utf-8")
        cls.record = load(HERE / "dimensions.json")
        cls.readme = (HERE / "README.md").read_text(encoding="utf-8")
        cls.inputs, cls.plan, cls.summary = load(INPUTS), load(READ["plan.json"]), load(READ["summary.json"])
        cls.interface, cls.design = constant("INTERFACE"), constant("DESIGN")
        cls.rows = {row["id"]: row for row in cls.record["dimensions"]}
        cls.variant = cls.plan["variants"][cls.record["drawn"]]
        cls.said = texts(cls.svg)

    def test_files_are_what_draw_writes(self) -> None:
        svg, record, listed = self.draw.build()
        self.assertEqual(svg, self.svg)
        self.assertEqual(record, (HERE / "dimensions.json").read_text(encoding="utf-8"))
        self.assertEqual(self.draw.with_table(self.readme, listed), self.readme)
        self.assertIn(listed, self.readme)
        self.assertEqual(sum(line.startswith("|") for line in listed.splitlines()), len(self.record["dimensions"]) + 2)
        # Under the table: what the registered inputs say of their estimates, word for word.
        photo = self.inputs["photo_estimates"]
        said_there = [photo["status"], photo["margin"], photo["scale"], photo["cover"], photo["replaced_by"],
                      photo["bolt_pattern"]["not_settled"], photo["bend"]["not_settled"], self.inputs["span"]["assumption"]]
        for words in said_there:
            self.assertEqual(listed.count(words), 1, words)
        self.assertEqual(self.record["photo_estimates"],
                         {"status": photo["status"], "scale": photo["scale"], "margin": photo["margin"],
                          "cover": photo["cover"], "replaced_by": photo["replaced_by"],
                          "not_settled": [photo["bolt_pattern"]["not_settled"], photo["bend"]["not_settled"]]})
        self.assertEqual(self.record["generated_by"], (HERE / "draw.py").relative_to(ROOT).as_posix())

    def test_record_names_the_files_as_they_are(self) -> None:
        read = self.record["read_sha256"]
        self.assertEqual(read, {name: sha256(path) for name, path in READ.items()})
        for name in ("carrier_model.py", "bend_model.py"):
            self.assertEqual(read[name], self.summary["sources_sha256"][name], name)
        self.assertEqual(read["plan.json"], self.summary["plan_sha256"])
        self.assertTrue(self.summary["plan_is_the_file_as_it_is"])

    def test_every_length_comes_from_its_source(self) -> None:
        face, design, inputs, v = self.interface, self.design, self.inputs, self.variant
        photo = inputs["photo_estimates"]
        bolts, bend = photo["bolt_pattern"]["values_mm"], photo["bend"]["values_mm"]
        estimates = {"bolt_upper": bolts["upper_pair_apart"], "bolt_lower": bolts["lower_pair_apart"],
                     "bolt_rows": bolts["rows_apart"], "group_up": bolts["group_above_tube_middle"],
                     "group_side": bolts["group_sideways"], "bow": bend["middle_to_tube_line"],
                     "lean_from": bend["arms_lean_from_centre"]}
        self.assertEqual(set(estimates) | {"span"}, set(face))
        expected = {key: face[key] for key in face}
        half, blend = design["pad_half_length"], v["pad_blend"]
        gap, over = design["joint_radius"], design["blend"]
        expected.update({"sheet_length": face["span"] - 2 * gap, "end_gap": gap,
                         "pad_length": 2 * half, "rounding": [half - blend, half + blend],
                         "pad_height": v["pad_height"], "tip_height": design["tip_height"],
                         "bolt_hole": design["bolt_hole"], "lean_blend": over,
                         "lean_sets_in": [face["lean_from"] - over, face["lean_from"] + over],
                         "sheet_thickness": v["t"], "edge_depth": v["edge_depth"],
                         "inside_radius": v["inside_radius"]})
        self.assertEqual(len(self.rows), len(self.record["dimensions"]))
        self.assertEqual(set(self.rows), set(expected))
        for key, value in expected.items():
            self.assertEqual(self.rows[key]["value_mm"], value, key)
        # Where each comes from, and what the inputs say about it.
        self.assertEqual(inputs["span"]["study_value_mm"], face["span"])
        self.assertEqual(self.rows["span"]["origin"], ASSUMED)
        self.assertEqual(self.rows["span"]["range_mm"], inputs["span"]["study_range_mm"])
        self.assertEqual(self.rows["span"]["source"], inputs["span"]["source"])
        self.assertEqual(self.rows["span"]["source_note"], inputs["span"]["assumption"])
        self.assertIn("not verified", inputs["span"]["assumption"])
        for key, entry in estimates.items():
            row = self.rows[key]
            self.assertEqual(entry["study"], face[key], key)
            self.assertEqual(row["origin"], PHOTO, key)
            self.assertEqual((row["estimate_mm"], row["margin_mm"], row["cover_mm"]),
                             (entry["estimate"], entry["margin"], entry["cover"]), key)
        # Two lengths follow from a value that is not a choice: they say so, and how far they move with it.
        low, high = inputs["span"]["study_range_mm"]
        lean = estimates["lean_from"]["cover"]
        follows = {"sheet_length": (FROM_ASSUMED, ["span", "end_gap"], [low - 2 * gap, high - 2 * gap]),
                   "lean_sets_in": (FROM_PHOTO, ["lean_from", "lean_blend"], [lean[0] - over, lean[1] + over])}
        for key, (origin, parents, moves) in follows.items():
            row = self.rows[key]
            self.assertEqual((row["origin"], row["follows_from"], row["over_the_range_mm"]), (origin, parents, moves), key)
            self.assertEqual(self.rows[parents[0]]["origin"], {FROM_ASSUMED: ASSUMED, FROM_PHOTO: PHOTO}[origin])
            self.assertEqual(self.rows[parents[1]]["origin"], CHOSEN)
        for key in set(expected) - set(face) - set(follows):
            self.assertEqual(self.rows[key]["origin"], CHOSEN, key)
            self.assertEqual(set(self.rows[key]), {"id", "what", "value_mm", "origin", "on_the_sheet"}, key)
        self.assertEqual(photo["decision"], DECISION)
        self.assertTrue((ROOT / DECISION).is_file())
        self.assertEqual(self.record["origins"],
                         {"A": ASSUMED, "P": PHOTO, "C": CHOSEN, "A+C": FROM_ASSUMED, "P+C": FROM_PHOTO})

    def test_candidates_are_those_the_pad_height_study_finds_to_meet(self) -> None:
        found = self.summary["lightest"][BOUND]
        meets = [name for name, c in self.summary["candidates"].items() if c[BOUND]["verdict"] == "meets"]
        self.assertEqual(meets, found["meets"])
        self.assertTrue(meets)
        for name in meets:
            for joint in JOINTS:
                verdict = self.summary["candidates"][name][BOUND]["joints"][joint]["verdict"]
                self.assertEqual(verdict, "meets", (name, joint))
        self.assertEqual(sorted(self.summary["candidates"][meets[0]][BOUND]["joints"]), sorted(JOINTS))
        listed = self.record["candidates"]
        self.assertEqual([row["name"] for row in listed], meets)
        self.assertEqual(tuple(self.summary["joints"]), JOINTS)
        for row in listed:
            v, c = self.plan["variants"][row["name"]], self.summary["candidates"][row["name"]]
            near = [joint for joint in JOINTS if c[BOUND]["joints"][joint]["close"]]
            self.assertEqual(bool(near), row["name"] in found["meets_with_a_close_comparison"], row["name"])
            self.assertEqual(row, {"name": row["name"], "t_mm": v["t"], "pad_height_mm": v["pad_height"],
                                   "edge_depth_mm": v["edge_depth"], "inside_radius_mm": v["inside_radius"],
                                   "pad_blend_mm": v["pad_blend"], "mass_kg": c["mass_kg"],
                                   "screening_at_the_highest_load": "meets",
                                   "joints_with_a_comparison_close_to_its_limit": near})
        lightest = min(listed, key=lambda row: row["mass_kg"])["name"]
        self.assertEqual(self.record["drawn"], lightest)
        self.assertEqual(found["lightest"], lightest)

    def test_what_the_sheet_says_of_the_screening_is_what_the_pad_height_study_says(self) -> None:
        said, record, plan = self.said, self.record, self.plan
        screening = record["screening"]
        # What that study lists as close to a limit: the figure of its plan, and every value listed lies within it.
        rule = re.search(r"a comparison whose value lies within (\d+(?:\.\d+)?) % of its limit", json.dumps(plan))
        percent = float(rule.group(1))
        self.assertEqual(screening, {"close_means_within_percent_of_a_limit": percent, "joints": list(JOINTS),
                                     "limits_of_the_pad_height_study": plan["limits"]})
        drawn = next(row for row in record["candidates"] if row["name"] == record["drawn"])
        for row in record["candidates"]:
            for joint in JOINTS:
                for entry in self.summary["candidates"][row["name"]][BOUND]["joints"][joint]["close"]:
                    self.assertLessEqual(abs(entry["value"] / entry["limit"] - 1), percent / 100, (row["name"], joint))
        # The candidate drawn: under each joint a comparison is close, and the study does not call that settled.
        self.assertEqual(drawn["joints_with_a_comparison_close_to_its_limit"], list(JOINTS))
        study = flowed((PAD / "README.md").read_text(encoding="utf-8"))
        self.assertIn("A verdict that rests on a comparison this close is not settled.", study)
        self.assertEqual(sum("the pad-height study does not call its verdict settled." in text for text in said), 1)
        cell = f"verdict not settled: within {short(percent)} % of a limit under each of the three joints"
        self.assertEqual(said.count(cell), sum(row["joints_with_a_comparison_close_to_its_limit"] == list(JOINTS)
                                               for row in record["candidates"]))
        readme = flowed(self.readme)
        self.assertIn(f"under each of the three joints one comparison lies within {short(percent)} % of its limit", readme)
        for joint in JOINTS:
            close = self.summary["candidates"][drawn["name"]][BOUND]["joints"][joint]["close"]
            self.assertEqual(len(close), 1, joint)
        # The two notes on the screening, each part against the words of the study.
        limits = plan["limits"]
        for words in ("Linear statics only.", "The screening limits are declared values on a placeholder yield",
                      "One support and the study values of the interfaces only.",
                      "Buckling of these candidates is not examined",
                      "the fatigue screening value of the criteria file is not applied"):
            self.assertIn(words, limits)
        self.assertIn("none of the three joints is the real joint", self.summary["what_this_is"])
        for words in ("Impact 11g has no screening limit and is compared with nothing",
                      "lie above the placeholder yield in every candidate"):
            self.assertIn(words, study)
        for words in ("linear statics, declared limits on a placeholder yield, one support, the study values of (A) and "
                      "(P) only. None of its three joints is the real joint.",
                      "impact 11g has no limit and is compared with nothing: in that model its stress lies above the "
                      "placeholder yield in both candidates.",
                      "Buckling of these candidates is not examined; no fatigue value is applied."):
            self.assertEqual(sum(words in text for text in said), 1, words)
        self.assertEqual(len(record["candidates"]), 2)          # "both candidates"
        self.assertIn("no tube, inner plate or weld", record["mass_is"])
        self.assertEqual(said.count("mass, sheet alone"), 1)

    def test_sheet_prints_the_record_and_no_other_number(self) -> None:
        said = self.said
        for row in self.record["dimensions"]:
            words = row["on_the_sheet"]
            self.assertEqual(times_said(words, said), 1, words)
            self.assertIn(FLAG[row["origin"]], words)
            shown = several(row["value_mm"])
            if row["id"] == "group_side":       # drawn at the study value; the sheet gives the estimate and its range
                shown = [row["estimate_mm"], row["margin_mm"]] + row["cover_mm"]
                self.assertEqual(row["value_mm"], 0)
            self.assertEqual(sorted(re.findall(NUMBER, words.replace("4 \u00d7", ""))),
                             sorted(short(value) for value in shown), words)
        holes = 4
        self.assertIn(f"{holes} \u00d7 \u00d8{short(self.design['bolt_hole'])} (C)", said)
        # The table: a row of six texts for each candidate, and the one drawn named under it.
        percent = self.record["screening"]["close_means_within_percent_of_a_limit"]
        for row in self.record["candidates"]:
            name = f"{short(row['t_mm'])}/{short(row['pad_height_mm'])}"
            start = said.index(name)
            self.assertEqual(said[start:start + 5], [name, short(row["t_mm"]), short(row["pad_height_mm"]),
                                                     short(row["inside_radius_mm"]), f"{row['mass_kg']:.2f} kg"])
            near = row["joints_with_a_comparison_close_to_its_limit"]
            self.assertIn(len(near), (0, len(JOINTS)), "the words for some of the joints are not pinned here")
            self.assertEqual(said[start + 5], f"verdict not settled: within {short(percent)} % of a limit under each "
                                              "of the three joints" if near else "")
        drawn = f"{short(self.variant['t'])}/{short(self.variant['pad_height'])}"
        self.assertEqual(sum(text.startswith(f"Drawn: {drawn}, the lightest of them") for text in said), 1)
        moved = self.record["the_bend_moves_a_free_edge_along_the_bar_by_mm"]
        self.assertEqual(sum(f"by up to {moved:.1f} along the bar" in text for text in said), 1)
        # No other number: every number of a text is one the record holds, but for what names the sheet itself.
        allowed = {short(value) for row in self.record["dimensions"] for value in several(row["value_mm"])}
        aside = self.rows["group_side"]
        allowed |= {short(value) for value in aside["cover_mm"] + [aside["estimate_mm"], aside["margin_mm"]]}
        for row in self.record["candidates"]:
            allowed |= {short(row["t_mm"]), short(row["pad_height_mm"]), short(row["inside_radius_mm"]),
                        f"{row['mass_kg']:.2f}"}
        allowed |= {f"{moved:.1f}", short(percent), str(holes)}
        scale = f"1:{short(1 / self.record['sheet']['long_views_scale'])}"
        self.assertEqual(scale, "1:2.5")
        names = (self.record["part_number"], "decision 0026", scale, "1:1", "993 Turbo", "A3", "1 January 2027",
                 "D01 to D09", "impact 11g")
        for text in said:
            rest = re.sub(r"^\d+\. ", "", text)
            for phrase in names:
                rest = rest.replace(phrase, " ")
            for number in re.findall(NUMBER, rest):
                self.assertIn(number, allowed, text)
        self.assertEqual(sum(f"({scale})" in text for text in said), 2)
        self.assertEqual(sum("(1:1)" in text for text in said), 2)

    def test_sheet_and_record_say_what_the_drawing_is_not(self) -> None:
        said = self.said
        for words in ("CONCEPT \u2013 NOT FOR MANUFACTURE", "Supports no claim of fit, strength, fatigue life or manufacture.",
                      "One candidate of the pad-height study, as its model draws it. No specimen has been measured or "
                      "scanned."):
            self.assertEqual(said.count(words), 1, words)
        for words in ("Not designed and not drawn: the end tubes, their openings, the inner plates and the welds",
                      "Meeting a screening is not a proof of strength.",
                      "allowed for concept studies only by decision 0026",
                      "a margin is the scatter of the fit to the photographs, not a tolerance.",
                      "The first admitted measurement or scan replaces the (A) and (P) values.",
                      "This sheet is not geometry meant to fit, checks no measurement or scan, and fills none of the "
                      "dimensions D01 to D09 of the measurement plan.",
                      "It is drawn on the middle of the bar, where the studies start; sideways the photographs give",
                      "Lengths along the bar are projections on the plane of the pad, not developed lengths.",
                      "Whether the car leaves room for the pad is not known, at this height or at any other: the studies "
                      "do not examine it.",
                      "the crosses: assumed centres of the end tubes, which are not designed",
                      "Which way the flat side faces on the car is not established."):
            self.assertEqual(sum(words in text for text in said), 1, words)
        record = self.record
        self.assertIs(record["manufacturing_authorized"], False)
        self.assertEqual(record["fills_measurement_plan_dimensions"], [])
        self.assertEqual(self.inputs["fills_measurement_plan_dimensions"], [])
        decision = flowed((ROOT / DECISION).read_text(encoding="utf-8"))
        self.assertIn("D01 to D09", decision)
        self.assertIn("as geometry meant to fit", decision)
        self.assertEqual(record["not_known"], ["whether the car leaves room for the pad, at this height or at any other: "
                                               "the studies do not examine it"])
        self.assertEqual((record["part_id"], record["part_number"]), (self.plan["part_id"], self.plan["part_number"]))
        self.assertEqual((record["safety_class"], record["catalogue_status"]), ("safety_critical", "concept"))
        self.assertIs(self.summary["manufacturing_authorized"], False)
        self.assertIn("not a manufacturing drawing", record["what_this_is"])
        self.assertIn("not geometry meant to fit", record["what_this_is"])
        self.assertEqual(self.inputs["axes"]["not_established"], "which way Z points on the car")
        self.assertIn("positive towards the engine mounts", self.inputs["axes"]["Y"])
        for words in ("> Concept only, not for manufacture. No specimen of 993 115 021 53 has been measured or",
                      "It is not a manufacturing drawing and not geometry meant to fit, and nothing",
                      "on it supports a claim of fit, strength, fatigue life or manufacture.",
                      f"points {PROBE} mm either side of the drawn outline"):
            self.assertIn(words, self.readme)
        for words in ("Meeting a screening is not a proof of strength.",
                      "that study does not call its verdict settled",
                      "None of its three joints is the real joint.",
                      "This is not a review by an engineer, and no engineer has seen the sheet.",
                      "where Gmsh is missing the test is skipped"):
            self.assertIn(words, flowed(self.readme))
        # A label may stand only where it is denied: the inputs say of the span that its link is "not verified".
        for name, text in (("the sheet", " ".join(said)), ("the README", flowed(self.readme))):
            for label in LABELS:
                self.assertIsNone(re.search(rf"(?<!\bnot )\b{label}\b", text, re.IGNORECASE), (name, label))
        self.assertEqual(len(re.findall(r"\bnot verified\b", self.readme)), 1)
        for link in re.findall(r"\]\(([^)#]+)\)", self.readme):
            self.assertTrue((HERE / link).resolve().exists(), link)

    @unittest.skipUnless(importlib.util.find_spec("gmsh"), "optional Gmsh runtime")
    def test_drawn_lines_bound_the_solid_of_the_studies(self) -> None:
        import gmsh
        draw, m = self.draw, self.draw.model()
        names = ("bend_model", "carrier_model", "shellfe", "solid_check")
        kept, path = {name: sys.modules.pop(name) for name in names if name in sys.modules}, list(sys.path)
        sys.path.insert(0, str(BEND))
        try:
            import bend_model
            for row in self.record["candidates"]:
                p = m["parameters"](pad_blend=row["pad_blend_mm"], t=row["t_mm"], flange=row["edge_depth_mm"],
                                    pad_height=row["pad_height_mm"])
                r_i, t, b, xe = row["inside_radius_mm"], p["t"], p["flange"], p["x_end"]
                gmsh.initialize()
                try:
                    gmsh.option.setNumber("General.Terminal", 0)
                    info = bend_model.draw(p, r_i)
                    solid = gmsh.model.getEntities(3)[0][1]
                    asked, wrong = [0], []

                    def ask(point: tuple, expected: bool, what: str) -> None:
                        asked[0] += 1
                        if bool(gmsh.model.isInside(3, solid, list(point))) != expected:
                            wrong.append((what, tuple(round(value, 3) for value in point), expected))

                    # The outline: both faces of both folded edges, half-way down the edge.
                    for side in (1, -1):
                        for sign, what in ((side, "outer face"), (-side, "inner face")):
                            for (x, y), (tx, ty) in along(draw.face(p, side, sign)):
                                into = (sign * ty, -sign * tx)        # from this face into the edge
                                ask((x + PROBE * into[0], y + PROBE * into[1], -b / 2), True, what)
                                ask((x - PROBE * into[0], y - PROBE * into[1], -b / 2), False, what)
                    # The sections: the middle of every straight piece of the cut face, on the pad, on both arms
                    # and just before an end of the sheet.
                    for station in (draw.AT_A, 0.0, 200.0, -300.0, xe - 0.03):
                        cut = draw.section(p, r_i, station)
                        turn = sum(a[0] * c[1] - c[0] * a[1] for a, c in zip(cut, cut[1:] + cut[:1]))
                        for a, c in zip(cut, cut[1:] + cut[:1]):
                            if math.hypot(c[0] - a[0], c[1] - a[1]) < 1e-9:
                                continue
                            dz, dy = unit(c[0] - a[0], c[1] - a[1])
                            out = (dy, -dz) if turn > 0 else (-dy, dz)     # away from the sheet, across the piece
                            middle = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
                            what = f"section at {station:g}"
                            ask((station, middle[1] - PROBE * out[1], middle[0] - PROBE * out[0]), True, what)
                            ask((station, middle[1] + PROBE * out[1], middle[0] + PROBE * out[0]), False, what)
                    # The bolt holes.
                    radius = p["bolt_hole"] / 2
                    for cx, cy in m["bolt_centres"](p):
                        for i in range(16):
                            c, s = math.cos(math.pi * i / 8), math.sin(math.pi * i / 8)
                            ask((cx + (radius - PROBE) * c, cy + (radius - PROBE) * s, 0.0), False, "in a hole")
                            ask((cx + (radius + PROBE) * c, cy + (radius + PROBE) * s, 0.0), True, "beside a hole")
                    # Where a bend starts: just under the flat side, the web is there before the line and not after it.
                    for side in (1, -1):
                        line = draw.where_the_bend_starts(p, r_i, side)
                        for before, at, after in zip(line, line[1:], line[2:]):
                            if abs(at[0]) > xe - 2.0:
                                continue
                            tx, ty = unit(after[0] - before[0], after[1] - before[1])
                            web = (side * ty, -side * tx)           # from the line towards the middle of the web
                            ask((at[0] + BEYOND * web[0], at[1] + BEYOND * web[1], t / 2 - UNDER), True, "before a bend")
                            ask((at[0] - BEYOND * web[0], at[1] - BEYOND * web[1], t / 2 - UNDER), False, "in a bend")
                    # The ends of the sheet.
                    for end in (-1, 1):
                        ask((end * (xe - PROBE), 0.0, 0.0), True, "before an end")
                        ask((end * (xe + PROBE), 0.0, 0.0), False, "beyond an end")
                finally:
                    gmsh.finalize()
                self.assertEqual(wrong, [], row["name"])
                self.assertGreater(asked[0], 1000, row["name"])
                self.assertAlmostEqual(info["volume_drawn_mm3"] * DENSITY, row["mass_kg"], places=5, msg=row["name"])
        finally:
            sys.path[:] = path
            for name in names:
                sys.modules.pop(name, None)
            sys.modules.update(kept)

    def test_view_from_above_follows_the_bend_of_the_bar(self) -> None:
        face, design, v = self.interface, self.design, self.variant
        m = self.draw.model()
        p = m["parameters"](pad_blend=v["pad_blend"], t=v["t"], flange=v["edge_depth"], pad_height=v["pad_height"])
        start, over, tube = face["lean_from"], design["blend"], face["span"] / 2
        far = face["bow"] / (tube - start)

        def expected(x: float, zeta: float) -> tuple[float, float]:
            a = abs(x)
            if a <= start - over:
                z, slope = 0.0, 0.0
            elif a >= start + over:
                z, slope = far * (a - start), far
            else:
                z, slope = far * (a - start + over) ** 2 / (4 * over), far * (a - start + over) / (2 * over)
            slope = math.copysign(slope, x)
            norm = math.hypot(1.0, slope)
            return (x - zeta * slope / norm, z + zeta / norm)

        for x in (-358.0, -200.0, -135.0, -125.0, -60.0, 0.0, 119.0, 125.0, 131.0, 139.9, 250.0, 358.0, tube):
            for zeta in (-v["edge_depth"], -8.0, 0.0, v["t"] / 2):
                got, want = self.draw.bent(m, p, x, zeta), expected(x, zeta)
                self.assertAlmostEqual(got[0], want[0], places=9, msg=(x, zeta))
                self.assertAlmostEqual(got[1], want[1], places=9, msg=(x, zeta))
        self.assertAlmostEqual(self.draw.bent(m, p, tube, 0.0)[1], face["bow"], places=9)
        end = tube - design["joint_radius"]
        moved = v["edge_depth"] * far / math.hypot(1.0, far)
        self.assertAlmostEqual(abs(expected(end, -v["edge_depth"])[0] - end), moved, places=9)
        self.assertAlmostEqual(self.record["the_bend_moves_a_free_edge_along_the_bar_by_mm"], moved, places=8)
        # On the sheet: the two crosses of the tube centres in this view, and the two lines of the length of the bend.
        scale, origin = self.record["sheet"]["long_views_scale"], self.draw.ABOVE
        for side in (-1, 1):
            at = (origin[0] + side * scale * tube, origin[1] + scale * face["bow"])
            for x1, y1, x2, y2 in ((at[0] - 2.6, at[1], at[0] + 2.6, at[1]), (at[0], at[1] - 2.6, at[0], at[1] + 2.6)):
                line = (f'<line class="centre" x1="{self.draw.num(x1)}" y1="{self.draw.num(y1)}" '
                        f'x2="{self.draw.num(x2)}" y2="{self.draw.num(y2)}"/>')
                self.assertEqual(self.svg.count(line), 1, line)

    def test_holes_sections_and_outline_stand_where_the_scale_puts_them(self) -> None:
        face, design, v, draw = self.interface, self.design, self.variant, self.draw
        scale = self.record["sheet"]["long_views_scale"]
        self.assertEqual((scale, self.record["sheet"]["sections_scale"]), (draw.LONG, 1.0))
        self.assertEqual(self.record["sheet"]["size_mm"], [420.0, 297.0])
        self.assertIn('width="420mm" height="297mm" viewBox="0 0 420 297"', self.svg)
        # The four bolt holes of the view on the flat side.
        up, rows = face["group_up"], face["bolt_rows"]
        centres = [(side * face[pair] / 2 + face["group_side"], up + level * rows / 2)
                   for pair, level in (("bolt_upper", 1), ("bolt_lower", -1)) for side in (-1, 1)]
        wanted = sorted((draw.num(draw.FRONT[0] + scale * x), draw.num(draw.FRONT[1] - scale * y),
                         draw.num(scale * design["bolt_hole"] / 2)) for x, y in centres)
        found = sorted(re.findall(r'<circle class="edge" cx="([^"]+)" cy="([^"]+)" r="([^"]+)"/>', self.svg))
        self.assertEqual(found, wanted)
        self.assertEqual(len(re.findall("<circle", self.svg)), len(centres))
        # The outline of that view: as long as the sheet, and as tall as the pad over its folded edges.
        t, tall = v["t"], v["pad_height"]
        outlines = [d for d in re.findall(r'<path class="edge" d="([^"]+)"/>', self.svg) if " Q" in d]
        self.assertEqual(len(outlines), 1)
        wide, high, left, top = box(outlines[0])
        length = face["span"] - 2 * design["joint_radius"]
        self.assertAlmostEqual(wide, scale * length, places=3)
        self.assertAlmostEqual(high, scale * (tall + t), places=3)
        self.assertAlmostEqual(left, draw.FRONT[0] - scale * length / 2, places=3)
        self.assertAlmostEqual(top, draw.FRONT[1] - scale * (up + tall / 2 + t / 2), places=3)
        # The two cut faces, 1:1: as deep as an edge from the flat side, and as tall as the sheet is there.
        cuts = re.findall(r'<path class="cut" d="([^"]+)"/>', self.svg)
        self.assertEqual(len(cuts), 2)
        # The pad sits higher than the ends by what the bolt group does, so the two edges lean differently, and a
        # leaning edge is thicker along the height than across its slope.
        run = length / 2 - design["pad_half_length"]
        leans = [math.hypot(1.0, (side * design["tip_height"] / 2 - up - side * tall / 2) / run) for side in (1, -1)]
        self.assertNotAlmostEqual(leans[0], leans[1], places=4)
        at_the_end = design["tip_height"] + t / 2 * sum(leans)
        for d, high_wanted in zip(cuts, (tall + t, at_the_end)):
            wide, high, _, _ = box(d)
            self.assertAlmostEqual(wide, v["edge_depth"] + t / 2, places=3)
            self.assertAlmostEqual(high, high_wanted, places=3)
        # Where the two sections are cut: A-A on the pad, B-B at the left end of the sheet. Their arrows point to
        # the right, the way both sections are seen, so B-B cannot be marked at the right end.
        marks = sorted({float(x1) for x1, x2 in re.findall(r'<line class="cutline" x1="([^"]+)" y1="[^"]+" x2="([^"]+)"',
                                                           self.svg) if x1 == x2})
        wanted_marks = sorted([draw.FRONT[0] + scale * draw.AT_A, draw.FRONT[0] - scale * length / 2])
        self.assertEqual(len(marks), 2)
        for got, want in zip(marks, wanted_marks):
            self.assertAlmostEqual(got, want, places=3)
        self.assertEqual(len(re.findall(r'<line class="cutline"', self.svg)), 4)
        self.assertLess(abs(draw.AT_A), design["pad_half_length"] - v["pad_blend"])
        self.assertEqual(sum(text == "B-B (1:1), at the end of the sheet" for text in self.said), 1)
        self.assertEqual(sum(text == "A-A (1:1), through the pad" for text in self.said), 1)

    def test_folder_holds_the_drawing_and_nothing_else(self) -> None:
        names = sorted(path.name for path in HERE.iterdir() if path.name != "__pycache__")
        self.assertEqual(names, ["README.md", "concept-drawing.svg", "dimensions.json", "draw.py"])
        for name in names:
            self.assertLess((HERE / name).stat().st_size, 1_000_000, name)
        self.assertEqual(self.readme.count("](concept-drawing.svg)"), 1)
        self.assertTrue(self.svg.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg"'))
        self.assertTrue(self.svg.endswith("</svg>\n"))


if __name__ == "__main__":
    unittest.main()
