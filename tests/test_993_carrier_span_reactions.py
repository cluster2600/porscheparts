"""Independent resultant checks for the two corrected 993 carrier load origins."""

from fractions import Fraction
import importlib.util
from itertools import product
import json
from pathlib import Path
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "parts/993-eng-carrier-0001/source"
STUDY = SOURCE / "web-geometry-20261223"
SPEC = importlib.util.spec_from_file_location(
    "carrier_span_reactions", SOURCE / "picogk-span-20261230/reactions.py"
)
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)
DATA = json.loads((STUDY / "study-inputs.json").read_bytes())
REPORT = audit.report()


def cross(p, f):
    x, y, z = p
    fx, fy, fz = f
    return (y * fz - z * fy, z * fx - x * fz, x * fy - y * fx)


class CarrierSpanReactions(unittest.TestCase):
    def test_midpoint_recovers_all_published_reactions(self):
        table = (STUDY / "span-equilibrium.md").read_text(encoding="utf-8")
        header, _, *rows = [
            [s.strip() for s in line.strip("|").split("|")]
            for line in table.splitlines()
            if line.startswith("|")
        ]
        lengths = [int(h.split()[0]) for h in header[6:]]
        self.assertEqual(lengths, [740, 748, 760])
        self.assertEqual(len(rows), 9)
        self.assertCountEqual(REPORT["cases"], [r[0] for r in rows])
        for key, y, z, mz, rx, rz, *pairs in rows:
            case = REPORT["cases"][key]
            self.assertEqual(case["force_N"], [-int(rx), int(y), int(z)])
            self.assertEqual(case["local_moment_Nmm"], [0, 0, int(mz)])
            for length, pair in zip(lengths, pairs, strict=True):
                r = audit.reactions(
                    length, (0, 0, 0), case["force_N"], case["local_moment_Nmm"]
                )
                self.assertEqual(r["Ax_plus_Bx_N"], int(rx))
                self.assertEqual((r["Az_N"], r["Bz_N"]), (int(rz), int(rz)))
                self.assertEqual(r["additional_Cx_Nmm"], 0)
                ay, by = map(float, pair.split(","))
                self.assertAlmostEqual(float(r["Ay_N"]), ay, delta=0.0005)
                self.assertAlmostEqual(float(r["By_N"]), by, delta=0.0005)
                if length == 748:
                    self.assertEqual(
                        case["at_support_midpoint"]["nominal"],
                        {k: float(v) for k, v in r.items()},
                    )

    def test_corner_forces_and_moments_about_pad_origin(self):
        axes = {"span": DATA["span"]["study_range_mm"]}
        nominal = {"span": DATA["span"]["study_value_mm"]}
        for group in ("bolt_pattern", "bend"):
            for name, spec in DATA["photo_estimates"][group]["values_mm"].items():
                axes[name] = spec["cover"]
                nominal[name] = spec["study"]
        self.assertEqual(REPORT["nominal_mm"], nominal)
        self.assertEqual(REPORT["cover_mm"], axes)
        self.assertEqual(REPORT["corner_count"], 256)
        for case in REPORT["cases"].values():
            force = case["force_N"]
            moment = case["local_moment_Nmm"]
            results = []
            corners = list(product(*axes.values()))
            for values in [*corners, tuple(nominal.values())]:
                p = dict(zip(axes, map(Fraction, values), strict=True))
                L, d = p["span"], p["middle_to_tube_line"]
                x, y = p["group_sideways"], p["group_above_tube_middle"]
                self.assertEqual(audit.group_offset(p), (x, y, -d))
                r = audit.reactions(L, audit.group_offset(p), force, moment)
                if p == nominal:
                    self.assertEqual(
                        case["at_bolt_centroid"]["nominal"],
                        {k: float(v) for k, v in r.items()},
                    )
                else:
                    results.append(r)
                # The undetermined axial split has the same lever arm at either end.
                self.assertEqual(r["Ax_plus_Bx_N"] + force[0], 0)
                self.assertEqual(r["Ay_N"] + r["By_N"] + force[1], 0)
                self.assertEqual(r["Az_N"] + r["Bz_N"] + force[2], 0)
                moments = [
                    moment,
                    cross((x, y, 0), force),
                    cross((-L / 2, 0, d), (0, r["Ay_N"], r["Az_N"])),
                    cross((L / 2, 0, d), (0, r["By_N"], r["Bz_N"])),
                    cross((0, 0, d), (r["Ax_plus_Bx_N"], 0, 0)),
                    (r["additional_Cx_Nmm"], 0, 0),
                ]
                self.assertEqual([sum(axis) for axis in zip(*moments)], [0, 0, 0])
            self.assertEqual(len(results), 256)
            for key, bounds in case["at_bolt_centroid"]["range"].items():
                values = [r[key] for r in results]
                self.assertEqual(bounds, [float(min(values)), float(max(values))])

    def test_missing_roll_couple_and_asymmetric_reversal(self):
        cases = REPORT["cases"]
        self.assertFalse(REPORT["manufacturing_authorized"])
        for name, nominal, bounds in [
            ("gravity", 38000, [32000, 44000]),
            ("combined", 76000, [64000, 88000]),
            ("combined reversed", 76000, [64000, 88000]),
            ("longitudinal", 6000, [2000, 10000]),
            ("longitudinal reversed", -6000, [-10000, -2000]),
            ("lateral", 0, [0, 0]),
        ]:
            c = cases[name]["at_bolt_centroid"]
            self.assertEqual(c["nominal"]["additional_Cx_Nmm"], nominal)
            self.assertEqual(c["range"]["additional_Cx_Nmm"], bounds)
        self.assertAlmostEqual(
            cases["combined"]["at_bolt_centroid"]["range"]["Ay_N"][0], 808.1081081
        )
        self.assertAlmostEqual(
            cases["combined reversed"]["at_bolt_centroid"]["range"]["By_N"][0],
            851.35135135,
        )
        self.assertAlmostEqual(
            cases["lateral"]["at_bolt_centroid"]["nominal"]["Az_N"], 50.80213904
        )

    def test_reject_zero_or_negative_span(self):
        for length in (0, -748):
            with self.assertRaises(ValueError):
                audit.reactions(length, (0, 0, 0), (0, 0, 0), (0, 0, 0))
