#!/usr/bin/env python3
"""Draw the steel concept of the 993 Turbo engine carrier as the concept studies model it. Not for manufacture.

    draw.py            write concept-drawing.svg and dimensions.json, and the table of dimensions in README.md
    draw.py --check    build them again and compare them with what is committed

One sheet: the folded sheet seen on its flat side and from above, and two sections. The outline, the bend of the
bar and the bolt pattern come from the functions of the shell model of 30 December (carrier_model.py), run from
its source without its solver imports. The faces of the folded edges and the bends are those the solid of the
bend-radius study draws (bend_model.py, draw). Which candidates are listed, which one is drawn and their masses
come from the summary of the pad-height study.

Concept study only. No specimen of 993 115 021 53 has been measured. Span, bolt pattern and bend are the declared
assumptions of study-inputs.json, photo estimates included (decision 0026); every other length is a choice of
the concept. Nothing drawn here supports fit, strength, fatigue life or manufacture.
"""
from __future__ import annotations

import __future__
import argparse
import ast
import hashlib
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = HERE.parent
BASE = SOURCE / "steel-concept-20261230"
BEND = SOURCE / "steel-concept-bend-radius-20261231"
PAD = SOURCE / "steel-concept-pad-height-20270101"
INPUTS = SOURCE / "web-geometry-20261223" / "study-inputs.json"
READ = {"carrier_model.py": BASE / "carrier_model.py", "bend_model.py": BEND / "bend_model.py",
        "study-inputs.json": INPUTS, "plan.json": PAD / "plan.json", "summary.json": PAD / "results" / "summary.json"}
GENERATED_BY = "parts/993-eng-carrier-0001/source/steel-concept-drawing-20270101/draw.py"
SVG, DIMS, README = HERE / "concept-drawing.svg", HERE / "dimensions.json", HERE / "README.md"
START, END = "<!-- dimensions: written by draw.py -->", "<!-- end of dimensions -->"
TAKEN = ("INTERFACE", "DESIGN", "FOLD_REACH", "parameters", "edge_y", "centreline", "bow", "bolt_centres")
ASSUMED, PHOTO, CHOSEN = "assumption", "estimate from photographs (decision 0026)", "choice of this concept"
FROM_ASSUMED = "follows from the assumption and a choice of this concept"
FROM_PHOTO = "follows from an estimate from photographs (decision 0026) and a choice of this concept"
FLAG = {ASSUMED: "A", PHOTO: "P", CHOSEN: "C", FROM_ASSUMED: "A+C", FROM_PHOTO: "P+C"}
JOINTS = ("hole", "washer", "face")    # the three idealisations of the bolted joint of the pad-height study
CLOSE = r'"close": "a comparison whose value lies within (\d+(?:\.\d+)?) % of its limit'   # in its plan
BOUND = "max"                    # the load level of the summary the table is taken at: the highest load
SHEET = (420.0, 297.0)           # A3, mm
LONG = 0.4                       # the two long views, 1:2.5; the sections are 1:1
FRONT, ABOVE = (165.0, 62.0), (165.0, 128.0)
CUT_A, CUT_B = (385.0, 88.0), (385.0, 195.0)
AT_A = -40.0                     # where section A-A cuts the pad, along the bar, mm
STEPS = 12                       # straight pieces in a quarter bend, and in a rounding that is sampled


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model() -> dict:
    """Constants and outline functions of the shell model, run from its source without its solver imports."""
    import numpy as np
    path = READ["carrier_model.py"]
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = [node for node in tree.body
            if (isinstance(node, ast.FunctionDef) and node.name in TAKEN)
            or (isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) in TAKEN)]
    found = {getattr(node, "name", None) or node.targets[0].id for node in body}
    if found != set(TAKEN):
        raise ValueError(f"carrier_model.py no longer holds {sorted(set(TAKEN) - found)}")
    space = {"np": np}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec",
                 flags=__future__.annotations.compiler_flag), space)
    return space


def short(value: float) -> str:
    """A length as the sheet prints it."""
    return f"{value:g}"


def num(value: float) -> str:
    """A coordinate of the sheet, in mm, with three decimals at most."""
    text = f"{value:.3f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def candidate_name(variant: dict) -> str:
    return f"{short(variant['t'])}/{short(variant['pad_height'])}"


# ---------------------------------------------------------------------------------------------------- geometry

def face(p: dict, side: int, sign: int) -> list[tuple[float, float]]:
    """A face of a folded edge in the plane of the web, as bend_model.draw builds it: eight points, of which the
    third and the sixth are the middle control points of the two roundings (quadratic Bezier curves).

    side: +1 the upper edge, -1 the lower one. sign: +1 the face above the middle of the edge, -1 the face below
    it, 0 the middle itself, which is the outline of carrier_model.
    """
    t, xp, xe, w = p["t"], p["pad_half_length"], p["x_end"], p["pad_blend"]
    pad = p["group_up"] + side * p["pad_height"] / 2
    k = (side * p["tip_height"] / 2 - pad) / (xe - xp)
    lean = math.hypot(1.0, k)
    level = pad + sign * t / 2
    corner = xp + sign * t / 2 * (1 - lean) / k
    at_end, at_blend = pad + k * (xe - xp) + sign * t / 2 * lean, pad + k * w + sign * t / 2 * lean
    return [(-xe, at_end), (-xp - w, at_blend), (-corner, level), (-xp + w, level),
            (xp - w, level), (corner, level), (xp + w, at_blend), (xe, at_end)]


def height(points: list, x: float) -> float:
    """Height of a face at a station on the pad or on an arm."""
    a = abs(x)
    (x4, y4), (x6, y6), (x7, y7) = points[4], points[6], points[7]
    if a <= x4:
        return y4
    if x6 <= a <= x7:
        return y6 + (y7 - y6) * (a - x6) / (x7 - x6)
    raise ValueError("a section through a rounding of the outline is not drawn")


def sampled(points: list) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Points along a face, each with the unit tangent there."""
    def on_line(a, b):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        tangent = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        return [(a, tangent), (b, tangent)]

    def on_curve(a, c, b):
        rows = []
        for i in range(STEPS + 1):
            u = i / STEPS
            at = tuple((1 - u) ** 2 * a[j] + 2 * u * (1 - u) * c[j] + u * u * b[j] for j in (0, 1))
            dx, dy = (2 * (1 - u) * (c[j] - a[j]) + 2 * u * (b[j] - c[j]) for j in (0, 1))
            length = math.hypot(dx, dy)
            rows.append((at, (dx / length, dy / length)))
        return rows

    q = points
    return (on_line(q[0], q[1]) + on_curve(q[1], q[2], q[3])[1:] + on_line(q[3], q[4])[1:]
            + on_curve(q[4], q[5], q[6])[1:] + on_line(q[6], q[7])[1:])


def where_the_bend_starts(p: dict, r_i: float, side: int) -> list[tuple[float, float]]:
    """On the flat side of the web, the line where the outside of a bend leaves it: the outer face of the folded
    edge moved towards the web by the outside radius."""
    reach = r_i + p["t"]
    return [(x + reach * side * ty, y - reach * side * tx) for (x, y), (tx, ty) in sampled(face(p, side, side))]


def section(p: dict, r_i: float, x: float) -> list[tuple[float, float]]:
    """The cut face at station x, normal to the web: points (across the sheet, height). Both bends of a fold turn
    about one axis; across a leaning edge they are as much longer along the height as the edge is thicker."""
    t, b = p["t"], p["flange"]
    axis = -t / 2 - r_i
    halves = []
    for side in (1, -1):
        outer, inner = height(face(p, side, side), x), height(face(p, side, -side), x)
        stretch = (outer - inner) * side / t
        level = inner - side * r_i * stretch

        def arc(radius: float, i: int, level=level, stretch=stretch, side=side) -> tuple[float, float]:
            angle = math.pi / 2 * i / STEPS
            return (axis + radius * math.cos(angle), level + side * radius * stretch * math.sin(angle))

        halves.append([arc(r_i + t, i) for i in range(STEPS + 1)] + [(-b, outer), (-b, inner)]
                      + [arc(r_i, i) for i in range(STEPS, -1, -1)])
    return halves[0] + halves[1][::-1]


def stations(p: dict) -> list[float]:
    """Stations along the bar at which the view from above is drawn: the ends of its straight parts, and the two
    stretches over which the lean sets in."""
    x0, w = p["lean_from"], p["blend"]
    right = [x0 - w + 2 * w * i / STEPS for i in range(STEPS + 1)] + [p["x_end"]]
    return [-x for x in reversed(right)] + right


def bent(m: dict, p: dict, x: float, zeta: float) -> tuple[float, float]:
    """Along the bar and normal to the pad, after the bar is bent: where carrier_model.bow puts a point that lies
    zeta off the middle of the web."""
    moved = m["bow"](m["np"].array([[x, 0.0, zeta]]), p)[0]
    return (float(moved[0]), float(moved[2]))


# ------------------------------------------------------------------------------------------------- what is read

def read() -> dict:
    m = model()
    plan = json.loads(READ["plan.json"].read_text(encoding="utf-8"))
    summary = json.loads(READ["summary.json"].read_text(encoding="utf-8"))
    inputs = json.loads(READ["study-inputs.json"].read_text(encoding="utf-8"))
    if summary["plan_sha256"] != sha256(READ["plan.json"]):
        raise ValueError("the summary of the pad-height study was not written from its plan as it is")
    found = summary["lightest"][BOUND]
    if tuple(summary["joints"]) != JOINTS:
        raise ValueError("the pad-height study no longer runs the three joints the sheet names")
    close = re.search(CLOSE, READ["plan.json"].read_text(encoding="utf-8"))
    if not close:
        raise ValueError("the plan of the pad-height study no longer says what it lists as close to a limit")
    rows = []
    for name in found["meets"]:
        v, c = plan["variants"][name], summary["candidates"][name]
        if (c["t_mm"], c["pad_height_mm"]) != (v["t"], v["pad_height"]) or c[BOUND]["verdict"] != "meets":
            raise ValueError(f"{name}: plan and summary of the pad-height study do not agree")
        near = [joint for joint in JOINTS if c[BOUND]["joints"][joint]["close"]]
        if bool(near) != (name in found["meets_with_a_close_comparison"]):
            raise ValueError(f"{name}: the summary of the pad-height study does not agree with itself on what is close")
        rows.append({"name": name, "t_mm": v["t"], "pad_height_mm": v["pad_height"], "edge_depth_mm": v["edge_depth"],
                     "inside_radius_mm": v["inside_radius"], "pad_blend_mm": v["pad_blend"], "mass_kg": c["mass_kg"],
                     "screening_at_the_highest_load": c[BOUND]["verdict"],
                     "joints_with_a_comparison_close_to_its_limit": near})
    drawn = next(row for row in rows if row["name"] == found["lightest"])
    p = m["parameters"](pad_blend=drawn["pad_blend_mm"], t=drawn["t_mm"], flange=drawn["edge_depth_mm"],
                        pad_height=drawn["pad_height_mm"])
    return {"m": m, "plan": plan, "summary": summary, "inputs": inputs, "candidates": rows, "drawn": drawn, "p": p,
            "close_percent": float(close.group(1))}


def dimensions(data: dict) -> list[dict]:
    """Every length of the sheet: what it is, where it comes from, and the words the sheet prints for it."""
    m, p, drawn, inputs = data["m"], data["p"], data["drawn"], data["inputs"]
    photo = inputs["photo_estimates"]
    bolts, bend, span = photo["bolt_pattern"]["values_mm"], photo["bend"]["values_mm"], inputs["span"]
    rows = [{"id": "span", "what": "between the centres of the two end tubes", "value_mm": span["study_value_mm"],
             "origin": ASSUMED, "range_mm": span["study_range_mm"], "source": span["source"],
             "source_note": span["assumption"]}]
    estimates = (("bolt_upper", bolts["upper_pair_apart"], "between the centres of the upper pair of bolt holes"),
                 ("bolt_lower", bolts["lower_pair_apart"], "between the centres of the lower pair of bolt holes"),
                 ("bolt_rows", bolts["rows_apart"], "between the two rows of bolt holes"),
                 ("group_up", bolts["group_above_tube_middle"],
                  "centre of the bolt group above the line through the tube centres"),
                 ("group_side", bolts["group_sideways"], "centre of the bolt group off the middle of the bar"),
                 ("bow", bend["middle_to_tube_line"], "from the middle of the web at the pad to the tube centres"),
                 ("lean_from", bend["arms_lean_from_centre"], "from the centre of the bar to where the arms lean"))
    for key, entry, what in estimates:
        rows.append({"id": key, "what": what, "value_mm": entry["study"], "origin": PHOTO,
                     "estimate_mm": entry["estimate"], "margin_mm": entry["margin"], "cover_mm": entry["cover"]})
    if {row["id"] for row in rows} != set(m["INTERFACE"]):
        raise ValueError("study-inputs.json and the interface of carrier_model.py do not name the same lengths")
    for row in rows:
        if float(row["value_mm"]) != float(m["INTERFACE"][row["id"]]):
            raise ValueError(f"{row['id']}: carrier_model.py does not hold the study value of study-inputs.json")
    xp, w, x0, gap, over = p["pad_half_length"], p["pad_blend"], p["lean_from"], p["joint_radius"], p["blend"]
    chosen = (("end_gap", gap, "from each end of the sheet to the tube centre, left for the end joint"),
              ("pad_length", 2 * xp, "length of the pad, between the corners its outline would have"),
              ("rounding", [xp - w, xp + w], "from the centre: where the outline is rounded, in a parabola"),
              ("pad_height", drawn["pad_height_mm"], "height of the pad, between the middles of the folded edges"),
              ("tip_height", p["tip_height"], "height at the ends of the sheet, between the middles of the edges"),
              ("bolt_hole", p["bolt_hole"], "diameter of the four bolt holes"),
              ("lean_blend", over, "either side of where the arms lean: over this the lean of an arm sets in"),
              ("sheet_thickness", drawn["t_mm"], "thickness of the sheet"),
              ("edge_depth", drawn["edge_depth_mm"], "depth of a folded edge, from the middle of the web"),
              ("inside_radius", drawn["inside_radius_mm"], "inside radius of the bends"))
    rows += [{"id": key, "what": what, "value_mm": value, "origin": CHOSEN} for key, value, what in chosen]
    # Two lengths are neither read nor chosen: each follows from one of the values above and a choice.
    low, high = span["study_range_mm"]
    cover = bend["arms_lean_from_centre"]["cover"]
    rows.append({"id": "sheet_length", "what": "length of the sheet along the pad: it ends before each tube centre",
                 "value_mm": 2 * p["x_end"], "origin": FROM_ASSUMED, "follows_from": ["span", "end_gap"],
                 "over_the_range_mm": [low - 2 * gap, high - 2 * gap]})
    rows.append({"id": "lean_sets_in", "what": "from the centre: over this stretch the lean of an arm sets in, in a parabola",
                 "value_mm": [x0 - over, x0 + over], "origin": FROM_PHOTO, "follows_from": ["lean_from", "lean_blend"],
                 "over_the_range_mm": [cover[0] - over, cover[1] + over]})
    by_id = {row["id"]: row for row in rows}
    flag = {key: f"({FLAG[row['origin']]})" for key, row in by_id.items()}
    value = {key: row["value_mm"] for key, row in by_id.items()}
    side, aside = by_id["group_side"]["cover_mm"], by_id["group_side"]
    words = {"span": f"{short(value['span'])} {flag['span']}",
             "bolt_upper": f"{short(value['bolt_upper'])} {flag['bolt_upper']}",
             "bolt_lower": f"{short(value['bolt_lower'])} {flag['bolt_lower']}",
             "bolt_rows": f"{short(value['bolt_rows'])} {flag['bolt_rows']}",
             "group_up": f"{short(value['group_up'])} {flag['group_up']} above the line through the tube centres",
             "group_side": f"sideways the photographs give {short(aside['estimate_mm'])} \u00b1 "
                           f"{short(aside['margin_mm'])} {flag['group_side']} towards one arm, and a study has to "
                           f"cover {short(side[0])} to {short(side[1])}",
             "bow": f"{short(value['bow'])} {flag['bow']}",
             "lean_from": f"{short(value['lean_from'])} {flag['lean_from']}",
             "sheet_length": f"{short(value['sheet_length'])} {flag['sheet_length']}",
             "end_gap": f"{short(value['end_gap'])} {flag['end_gap']} before each tube centre",
             "pad_length": f"{short(value['pad_length'])} {flag['pad_length']}",
             "rounding": f"outline rounded over {short(value['rounding'][0])} to {short(value['rounding'][1])} "
                         f"from the centre {flag['rounding']}",
             "lean_blend": f"{short(value['lean_blend'])} {flag['lean_blend']} either side of where the arms lean",
             "pad_height": f"H = {short(value['pad_height'])} {flag['pad_height']}",
             "tip_height": f"{short(value['tip_height'])} {flag['tip_height']}",
             "bolt_hole": f"4 \u00d7 \u00d8{short(value['bolt_hole'])} {flag['bolt_hole']}",
             "lean_sets_in": f"over {short(value['lean_sets_in'][0])} to {short(value['lean_sets_in'][1])} "
                             f"{flag['lean_sets_in']}",
             "sheet_thickness": f"t = {short(value['sheet_thickness'])} {flag['sheet_thickness']}",
             "edge_depth": f"{short(value['edge_depth'])} {flag['edge_depth']}",
             "inside_radius": f"R{short(value['inside_radius'])} inside {flag['inside_radius']}"}
    if set(words) != set(by_id):
        raise ValueError("a length of the sheet has no words, or words have no length")
    for row in rows:
        row["on_the_sheet"] = words[row["id"]]
    return rows


# ------------------------------------------------------------------------------------------------------ drawing

class Sheet:
    def __init__(self) -> None:
        self.out: list[str] = []

    def add(self, text: str) -> None:
        self.out.append(text)

    def path(self, d: str, kind: str) -> None:
        self.add(f'<path class="{kind}" d="{d}"/>')

    def line(self, a: tuple, b: tuple, kind: str = "thin") -> None:
        self.add(f'<line class="{kind}" x1="{num(a[0])}" y1="{num(a[1])}" x2="{num(b[0])}" y2="{num(b[1])}"/>')

    def joined(self, points: list, kind: str, closed: bool = False) -> None:
        d = "M" + " L".join(f"{num(x)},{num(y)}" for x, y in points) + (" Z" if closed else "")
        self.path(d, kind)

    def text(self, at: tuple, words: str, kind: str = "note", anchor: str = "start", turned: bool = False) -> None:
        more = f' text-anchor="{anchor}"' if anchor != "start" else ""
        if turned:
            more += f' transform="rotate(-90 {num(at[0])} {num(at[1])})"'
        safe = words.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        self.add(f'<text class="{kind}" x="{num(at[0])}" y="{num(at[1])}"{more}>{safe}</text>')

    def head(self, tip: tuple, towards: tuple) -> None:
        """An arrow head with its tip at `tip`, pointing the way `towards` gives."""
        length = math.hypot(*towards)
        ux, uy = towards[0] / length, towards[1] / length
        back = (tip[0] - 2.4 * ux, tip[1] - 2.4 * uy)
        a, b = (back[0] - 0.4 * uy, back[1] + 0.4 * ux), (back[0] + 0.4 * uy, back[1] - 0.4 * ux)
        self.path(f"M{num(tip[0])},{num(tip[1])} L{num(a[0])},{num(a[1])} L{num(b[0])},{num(b[1])} Z", "head")

    def across(self, x1: float, x2: float, y: float, starts: tuple, words: str) -> None:
        """A length along the sheet: its line at height y, and the two lines that lead to it from `starts`."""
        for x, start in zip((x1, x2), starts):
            self.line((x, start), (x, y + (1.2 if y > start else -1.2)))
        self.line((x1, y), (x2, y), "dim")
        self.head((x1, y), (-1, 0))
        self.head((x2, y), (1, 0))
        self.text(((x1 + x2) / 2, y - 0.9), words, "dimtext", "middle")

    def upright(self, y1: float, y2: float, x: float, starts: tuple, words: str, beside: bool = False) -> None:
        """A height on the sheet: its line at x, the two lines that lead to it, and its words turned or beside it."""
        for y, start in zip((y1, y2), starts):
            self.line((start, y), (x + (1.2 if x > start else -1.2), y))
        self.line((x, y1), (x, y2), "dim")
        self.head((x, y1), (0, y1 - y2))
        self.head((x, y2), (0, y2 - y1))
        if beside:
            self.text((x + 1.2, (y1 + y2) / 2 + 1.0), words, "dimtext")
        else:
            self.text((x - 0.9, (y1 + y2) / 2), words, "dimtext", "middle", turned=True)

    def leader(self, target: tuple, elbow: tuple, words: str, anchor: str = "start") -> None:
        self.line(target, elbow, "dim")
        self.head(target, (target[0] - elbow[0], target[1] - elbow[1]))
        self.text((elbow[0] + (0.8 if anchor == "start" else -0.8), elbow[1] + 1.0), words, "dimtext", anchor)

    def cross(self, at: tuple, arm: float) -> None:
        self.line((at[0] - arm, at[1]), (at[0] + arm, at[1]), "centre")
        self.line((at[0], at[1] - arm), (at[0], at[1] + arm), "centre")


def trace(points: list, to_sheet, start: str = "M") -> str:
    """Path of a face: lines, and its two roundings as the quadratic Bezier curves they are."""
    q = [f"{num(x)},{num(y)}" for x, y in (to_sheet(*point) for point in points)]
    return f"{start}{q[0]} L{q[1]} Q{q[2]} {q[3]} L{q[4]} Q{q[5]} {q[6]} L{q[7]}"


def front_view(sheet: Sheet, data: dict, words: dict) -> None:
    m, p, r_i = data["m"], data["p"], data["drawn"]["inside_radius_mm"]

    def at(x: float, y: float) -> tuple[float, float]:
        return (FRONT[0] + LONG * x, FRONT[1] - LONG * y)

    upper, lower = face(p, 1, 1), face(p, -1, -1)
    sheet.text((14, 17), "Seen on the flat side (1:2.5)", "title")
    sheet.path(trace(upper, at) + " " + trace(lower[::-1], at, "L") + " Z", "edge")
    for side in (1, -1):
        sheet.joined([at(x, y) for x, y in where_the_bend_starts(p, r_i, side)], "thin")
    xt, xe = p["x_tube"], p["x_end"]
    sheet.line(at(-xt - 12, 0), at(xt + 12, 0), "centre")
    sheet.line(at(0, upper[4][1] + 8), at(0, lower[4][1] - 8), "centre")
    holes = [tuple(float(v) for v in centre) for centre in m["bolt_centres"](p)]
    for cx, cy in holes:
        sheet.add(f'<circle class="edge" cx="{num(at(cx, cy)[0])}" cy="{num(at(cx, cy)[1])}" '
                  f'r="{num(LONG * p["bolt_hole"] / 2)}"/>')
        sheet.cross(at(cx, cy), LONG * p["bolt_hole"] / 2 + 1.6)
    for side in (-1, 1):
        sheet.cross(at(side * xt, 0), 2.6)
    sheet.text((at(xe, 0)[0] - 2.0, 88), "the crosses: assumed centres of the end tubes, which are not designed", "note",
               "end")
    top, bottom = at(0, upper[4][1])[1], at(0, lower[4][1])[1]
    (ulx, uly), (urx, ury), (llx, lly), (lrx, lry) = (at(cx, cy) for cx, cy in holes)
    sheet.across(ulx, urx, 28, (uly, ury), words["bolt_upper"])
    sheet.across(at(-p["pad_half_length"], 0)[0], at(p["pad_half_length"], 0)[0], 21, (top, top), words["pad_length"])
    sheet.across(llx, lrx, 93, (lly, lry), words["bolt_lower"])
    tip = at(xe, lower[7][1])[1]
    sheet.across(at(-xe, 0)[0], at(xe, 0)[0], 100, (tip, tip), words["sheet_length"])
    sheet.across(at(-xt, 0)[0], at(xt, 0)[0], 107, (FRONT[1], FRONT[1]), words["span"])
    sheet.upright(ury, lry, at(100, 0)[0], (urx, lrx), words["bolt_rows"])
    sheet.leader((llx - 1.7, lly + 1.5), (118, 90.5), words["bolt_hole"], "end")
    rounded = sampled(upper)[-1 - STEPS // 2 - 1][0]
    sheet.leader(at(*rounded), (222, 29), words["rounding"])
    # Both sections are seen the way their arrows point: along the bar, from its left end.
    for x, name in ((AT_A, "A"), (-xe, "B")):
        y_top, y_bottom = at(x, height(upper, x))[1], at(x, height(lower, x))[1]
        for y, away in ((y_top, -1), (y_bottom, 1)):
            sx = at(x, 0)[0]
            sheet.line((sx, y + away * 1.0), (sx, y + away * 4.6), "cutline")
            sheet.line((sx, y + away * 4.6), (sx + 3.4, y + away * 4.6), "dim")
            sheet.head((sx + 3.4, y + away * 4.6), (1, 0))
            sheet.text((sx - 1.0, y + away * 3.4 + 1.0), name, "dimtext", "end")


def view_from_above(sheet: Sheet, data: dict, words: dict) -> float:
    """Draws the view and returns how far the bend moves a free edge along the bar, which the other view leaves out."""
    m, p, r_i = data["m"], data["p"], data["drawn"]["inside_radius_mm"]
    t, b = p["t"], p["flange"]

    def at(x: float, zeta: float) -> tuple[float, float]:
        along, off = bent(m, p, x, zeta)
        return (ABOVE[0] + LONG * along, ABOVE[1] + LONG * off)

    xs = stations(p)
    sheet.text((14, 150), "Seen from above, bent (1:2.5): the tube centres lie on the flat side, the edges point the "
                          "other way", "title")
    sheet.joined([at(x, t / 2) for x in xs] + [at(x, -b) for x in reversed(xs)], "edge", closed=True)
    sheet.joined([at(x, -t / 2 - r_i) for x in xs], "thin")
    sheet.joined([at(x, -t / 2) for x in xs], "hidden")
    xt = p["x_tube"]
    flat = ABOVE[1]
    sheet.line((ABOVE[0] - LONG * (xt + 12), flat), (ABOVE[0] + LONG * (xt + 12), flat), "centre")
    sheet.line((ABOVE[0], flat - LONG * b - 2.5), (ABOVE[0], flat + 6), "centre")
    tube = at(xt, 0.0)
    for side in (-1, 1):
        sheet.cross((ABOVE[0] + side * LONG * xt, tube[1]), 2.6)
    sheet.upright(flat, tube[1], tube[0] + 6, (tube[0] + 3.0, tube[0] + 3.0), words["bow"], beside=True)
    lean = ABOVE[0] + LONG * p["lean_from"]
    sheet.across(ABOVE[0], lean, 143.5, (flat + 2.0, at(p["lean_from"], t / 2)[1] + 1.0), words["lean_from"])
    x_end = p["x_end"]
    return round(abs(bent(m, p, x_end, -b)[0] - x_end), 9)


def cut(sheet: Sheet, data: dict, words: dict, origin: tuple, x: float, name: str, where: str) -> None:
    p, r_i = data["p"], data["drawn"]["inside_radius_mm"]
    t, b = p["t"], p["flange"]

    def at(zeta: float, y: float) -> tuple[float, float]:
        return (origin[0] + zeta, origin[1] - y)

    points = section(p, r_i, x)
    top, bottom = max(y for _, y in points), min(y for _, y in points)
    sheet.text((at(-b, top)[0], at(0, top)[1] - 3.2), f"{name}-{name} (1:1), {where}", "title")
    sheet.joined([at(*point) for point in points], "cut", closed=True)
    middles = [height(face(p, side, 0), x) for side in (1, -1)]
    for y in middles:
        sheet.line(at(-b - 2, y), at(t / 2 + 9.5, y), "centre")
    tall = words["pad_height"] if name == "A" else words["tip_height"]
    sheet.upright(at(0, middles[0])[1], at(0, middles[1])[1], at(t / 2 + 8, 0)[0], (at(t / 2 + 8, 0)[0],) * 2, tall)
    if name != "A":
        return
    sheet.line(at(0, top + 3), at(0, bottom - 8), "centre")
    low = at(0, bottom)[1]
    sheet.across(at(-b, 0)[0], at(0, 0)[0], low + 6.5, (low + 0.8, low + 8), words["edge_depth"])
    sheet.leader(at(-t / 2, 12), at(-24, 22), words["sheet_thickness"], "end")
    axis, level = -t / 2 - r_i, middles[0] - t / 2 - r_i
    on_the_bend = (axis + r_i * math.cos(math.pi / 4), level + r_i * math.sin(math.pi / 4))
    sheet.leader(at(*on_the_bend), at(-14, level - 9), words["inside_radius"], "end")


def notes(data: dict, words: dict, moved: float) -> list[str]:
    """The notes of the sheet. The last ones are kept short: they stand beside the title block."""
    return ["(A) assumption.   (P) estimate from two photographs, allowed for concept studies only by decision 0026."
            "   (C) choice of this concept, not a reading of the original part.   Two letters: the length follows "
            "from both.",
            "Margins and ranges of (A) and (P) are in dimensions.json; a margin is the scatter of the fit to the "
            "photographs, not a tolerance. The first admitted measurement or scan replaces the (A) and (P) values.",
            "This sheet is not geometry meant to fit, checks no measurement or scan, and fills none of the "
            "dimensions D01 to D09 of the measurement plan.",
            f"Centre of the bolt group: {words['group_up']}. It is drawn on the middle of the bar, where the studies "
            f"start; {words['group_side']}.",
            f"The sheet ends {words['end_gap']}. The lean of the arms sets in {words['lean_sets_in']} from the "
            f"centre, in a parabola: {words['lean_blend']}.",
            "Lengths along the bar are projections on the plane of the pad, not developed lengths. The bend also "
            f"moves the free edges by up to {moved:.1f} along the bar, which the view on the flat side leaves out.",
            "The screening of the pad-height study: linear statics, declared limits on a placeholder yield, one "
            "support, the study values of (A) and (P) only. None of its three joints is the real joint.",
            "Its load case impact 11g has no limit and is compared with nothing: in that model its stress lies above "
            "the placeholder yield in both candidates. Buckling of these candidates is not examined; no fatigue "
            "value is applied.",
            "Not designed and not drawn: the end tubes, their openings, the inner plates and the welds; any other "
            "hole; material, tolerances, finish.",
            "A height is given between the middles of the two folded edges, the depth of an edge from the middle of "
            "the web.",
            "Up in the view on the flat side is towards the engine mounts. Which way the flat side faces on the car "
            "is not established.",
            "Whether the car leaves room for the pad is not known, at this height or at any other: the studies do "
            "not examine it."]


def close_words(near: list, percent: float) -> str:
    """What the table says of a candidate whose verdict rests on a comparison the pad-height study lists as close."""
    if not near:
        return ""
    where = "each of the three joints" if len(near) == len(JOINTS) else f"{len(near)} of the three joints"
    return f"verdict not settled: within {short(percent)} % of a limit under {where}"


def table(sheet: Sheet, data: dict, top: float) -> float:
    columns = (14, 40, 58, 78, 104, 132)
    sheet.text((14, top), "Candidates that meet the screening of the pad-height study at the highest load, under "
                          "each of its three idealisations of the bolted joint", "title")
    for x, head in zip(columns, ("Sheet / pad", "t (C)", "H (C)", "inside radius (C)", "mass, sheet alone", "")):
        sheet.text((x, top + 5.5), head, "note")
    sheet.line((14, top + 6.8), (230, top + 6.8))
    y = top + 6.8
    for row in data["candidates"]:
        y += 4.6
        name = f"{short(row['t_mm'])}/{short(row['pad_height_mm'])}"
        cells = (name, short(row["t_mm"]), short(row["pad_height_mm"]), short(row["inside_radius_mm"]),
                 f"{row['mass_kg']:.2f} kg",
                 close_words(row["joints_with_a_comparison_close_to_its_limit"], data["close_percent"]))
        for x, cell in zip(columns, cells):
            sheet.text((x, y), cell, "note")
    drawn = data["drawn"]
    settled = ("; the pad-height study does not call its verdict settled."
               if drawn["joints_with_a_comparison_close_to_its_limit"] else ".")
    sheet.text((14, y + 5.6), f"Drawn: {short(drawn['t_mm'])}/{short(drawn['pad_height_mm'])}, the lightest of them"
                              f"{settled} Meeting a screening is not a proof of strength.", "note")
    return y + 5.6


def title_block(sheet: Sheet, data: dict) -> None:
    left, top, right, bottom = 236.0, 238.0, SHEET[0] - 10, SHEET[1] - 10
    sheet.add(f'<rect class="thin" x="{num(left)}" y="{num(top)}" width="{num(right - left)}" '
              f'height="{num(bottom - top)}"/>')
    sheet.text(((left + right) / 2, top + 9.5), "CONCEPT \u2013 NOT FOR MANUFACTURE", "warn", "middle")
    sheet.line((left, top + 13), (right, top + 13))
    lines = (f"{data['plan']['part_number']} \u2013 engine carrier, 993 Turbo \u2013 steel concept, folded sheet",
             "One candidate of the pad-height study, as its model draws it. No specimen has been measured or scanned.",
             "Supports no claim of fit, strength, fatigue life or manufacture.",
             "Scale 1:2.5, sections 1:1 \u2013 lengths in mm \u2013 first-angle arrangement \u2013 A3",
             "1 January 2027 \u2013 written by draw.py from the models and results of the studies")
    for i, words in enumerate(lines):
        sheet.text((left + 3, top + 18.5 + 5.2 * i), words, "note")


STYLE = """
.edge{fill:none;stroke:#000;stroke-width:0.5;stroke-linejoin:round}
.cut{fill:#d9d9d9;stroke:#000;stroke-width:0.5;stroke-linejoin:round}
.cutline{fill:none;stroke:#000;stroke-width:0.7}
.thin,.dim{fill:none;stroke:#000;stroke-width:0.18}
.hidden{fill:none;stroke:#000;stroke-width:0.18;stroke-dasharray:1.6 0.8}
.centre{fill:none;stroke:#000;stroke-width:0.18;stroke-dasharray:6 1 1 1}
.head{fill:#000;stroke:none}
text{font-family:Arial,Helvetica,sans-serif;fill:#000}
.dimtext{font-size:3px}
.note{font-size:2.6px}
.title{font-size:3px;font-weight:bold}
.warn{font-size:6.4px;font-weight:bold;fill:#b00000}
""".strip()


def build() -> tuple[str, str, str]:
    """The sheet, the record of its lengths and the table of the README, as texts."""
    data = read()
    rows = dimensions(data)
    words = {row["id"]: row["on_the_sheet"] for row in rows}
    sheet = Sheet()
    width, tall = SHEET
    sheet.add('<?xml version="1.0" encoding="UTF-8"?>')
    sheet.add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(width)}mm" height="{num(tall)}mm" '
              f'viewBox="0 0 {num(width)} {num(tall)}">')
    sheet.add("<title>Steel concept of the engine carrier 993 115 021 53: one candidate of the pad-height study, as "
              "its model draws it. Not for manufacture.</title>")
    sheet.add(f"<style>{STYLE}</style>")
    sheet.add(f'<rect x="0" y="0" width="{num(width)}" height="{num(tall)}" fill="#fff"/>')
    sheet.add(f'<rect class="thin" x="10" y="10" width="{num(width - 20)}" height="{num(tall - 20)}"/>')
    front_view(sheet, data, words)
    moved = view_from_above(sheet, data, words)
    cut(sheet, data, words, CUT_A, AT_A, "A", "through the pad")
    cut(sheet, data, words, CUT_B, -data["p"]["x_end"], "B", "at the end of the sheet")
    y = table(sheet, data, 160.0) + 8.0
    for i, line in enumerate(notes(data, words, moved)):
        sheet.text((14, y + 4.7 * i), f"{i + 1}. {line}", "note")
    title_block(sheet, data)
    sheet.add("</svg>")
    svg = "\n".join(sheet.out) + "\n"
    photo = data["inputs"]["photo_estimates"]
    record = {"schema": "993-eng-carrier-concept-drawing/1",
              "generated_by": GENERATED_BY,
              "part_id": data["plan"]["part_id"], "part_number": data["plan"]["part_number"],
              "safety_class": data["plan"]["safety_class"], "catalogue_status": data["plan"]["catalogue_status"],
              "what_this_is": "a drawing of one candidate of the pad-height study, as the models of the concept "
                              "studies draw it; not a manufacturing drawing, and not geometry meant to fit",
              "manufacturing_authorized": False, "fills_measurement_plan_dimensions": [],
              "read_sha256": {name: sha256(path) for name, path in READ.items()},
              "sheet": {"file": SVG.name, "size_mm": list(SHEET), "long_views_scale": LONG, "sections_scale": 1.0},
              "origins": {flag: origin for origin, flag in FLAG.items()},
              "photo_estimates": {key: photo[key] for key in ("status", "scale", "margin", "cover", "replaced_by")}
              | {"not_settled": [photo["bolt_pattern"]["not_settled"], photo["bend"]["not_settled"]]},
              "candidates": data["candidates"], "drawn": data["drawn"]["name"],
              "drawn_because": "the lightest candidate that meets the screening of the pad-height study at the "
                               "highest load under each of its three idealisations of the bolted joint",
              "screening": {"close_means_within_percent_of_a_limit": data["close_percent"], "joints": list(JOINTS),
                            "limits_of_the_pad_height_study": data["plan"]["limits"]},
              "mass_is": "of the folded sheet alone, as drawn, at the density of the plan of the pad-height study; "
                         "no tube, inner plate or weld",
              "dimensions": rows,
              "the_bend_moves_a_free_edge_along_the_bar_by_mm": moved,
              "not_designed_and_not_drawn": ["the end tubes, their openings, the inner plates and the welds",
                                             "any other hole of the original part",
                                             "material, tolerances and finish"],
              "not_known": ["whether the car leaves room for the pad, at this height or at any other: the studies "
                            "do not examine it"]}
    listed = ["| On the sheet | What it is | Value, mm | Where it comes from | Margin or range, mm |",
              "|---|---|---|---|---|"]
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        value = row["value_mm"]
        shown = " to ".join(short(v) for v in value) if isinstance(value, list) else short(value)
        if row["origin"] == ASSUMED:
            more = f"{short(row['range_mm'][0])} to {short(row['range_mm'][1])} to be covered"
        elif row["origin"] == PHOTO:
            more = (f"estimate {short(row['estimate_mm'])} \u00b1 {short(row['margin_mm'])}; "
                    f"{short(row['cover_mm'][0])} to {short(row['cover_mm'][1])} to be covered")
        elif row["origin"] in (FROM_ASSUMED, FROM_PHOTO):
            first = by_id[row["follows_from"][0]]
            more = (f"within {short(row['over_the_range_mm'][0])} to {short(row['over_the_range_mm'][1])} over the "
                    f"range of {short(first['value_mm'])} ({FLAG[first['origin']]})")
        else:
            more = ""
        listed.append(f"| {row['on_the_sheet']} | {row['what']} | {shown} | {row['origin']} | {more} |")
    # What the registered inputs say of their own estimates, in their words.
    listed += ["", "What [study-inputs.json](../web-geometry-20261223/study-inputs.json) says of its estimates, in its "
                   "words:", "",
               f"- *Status*: {photo['status']}.",
               f"- *Margin, the \u00b1 above; it is not a tolerance*: {photo['margin']}.",
               f"- *Scale*: {photo['scale']}.",
               f"- *To be covered*: {photo['cover']}.",
               f"- *Not settled, bolt pattern*: {photo['bolt_pattern']['not_settled']}.",
               f"- *Not settled, bend*: {photo['bend']['not_settled']}. The sheet draws both arms alike.",
               f"- *Replaced by*: {photo['replaced_by']}.",
               f"- *The span*: {data['inputs']['span']['assumption']}"]
    return svg, json.dumps(record, indent=1, ensure_ascii=False) + "\n", "\n".join(listed) + "\n"


def with_table(readme: str, listed: str) -> str:
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise ValueError("README.md must hold the two marks of the table of dimensions once each")
    head, rest = readme.split(START)
    return head + START + "\n" + listed + END + rest.split(END)[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with what is committed and write nothing")
    args = parser.parse_args()
    svg, record, listed = build()
    readme = with_table(README.read_text(encoding="utf-8"), listed)
    wanted = {SVG: svg, DIMS: record, README: readme}
    if args.check:
        stale = [path.name for path, text in wanted.items()
                 if not path.exists() or path.read_text(encoding="utf-8") != text]
        if stale:
            sys.exit(f"not what draw.py writes: {', '.join(stale)}")
        print("the sheet, its record and the table of the README are what draw.py writes")
        return
    for path, text in wanted.items():
        path.write_text(text, encoding="utf-8")
    print(f"wrote {', '.join(path.name for path in wanted)}")


if __name__ == "__main__":
    main()
