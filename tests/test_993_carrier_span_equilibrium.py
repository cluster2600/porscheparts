"""Check the #797 hand reactions independently about the support midpoint."""
import json
import unittest
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "parts/993-eng-carrier-0001/source/web-geometry-20261223"
INPUTS = json.loads((STUDY / "study-inputs.json").read_text(encoding="utf-8"))


class CarrierSpanEquilibrium(unittest.TestCase):
    def test_corrected_frame_and_span(self):
        self.assertEqual(INPUTS["part_number"], "993 115 021 53")
        self.assertEqual(INPUTS["loads"]["rotation"], [[1, 0, 0], [0, 0, 1], [0, -1, 0]])
        span = INPUTS["span"]
        self.assertEqual(span["value_id"], "MNL-993BD-P16-SPAN")
        self.assertEqual(span["study_range_mm"], [740, 760])
        self.assertEqual(span["study_value_mm"], 748)

    def test_signed_equilibrium_of_hand_table(self):
        cases = INPUTS["loads"]["cases"]
        reverse = {"longitudinal", "stock_torque_reference", "combined"}
        self.assertCountEqual([c["name"] for c in cases], ["gravity", "shock", "lateral", *reverse])
        table = (STUDY / "span-equilibrium.md").read_text(encoding="utf-8")
        header, _, *rows = [[s.strip() for s in line.strip("|").split("|")]
                            for line in table.splitlines() if line.startswith("|")]
        span = INPUTS["span"]
        low, high = span["study_range_mm"]
        lengths = (low, span["study_value_mm"], high)
        self.assertEqual(header[6:], [f"{length} mm" for length in lengths])
        self.assertEqual(len(rows), 9)
        results = {name: values for name, *values in rows}
        for case in cases:
            name = case["name"]
            fx, fy, fz = case["force_N"]
            mx, my, mz = case["moment_Nmm"]
            self.assertEqual((mx, my), (0, 0))
            for sign in (1, -1) if name in reverse else (1,):
                key = name if sign == 1 else name + " reversed"
                y, z, couple, rx, rz, *pairs = results[key]
                self.assertEqual((int(y), int(z), int(couple)), (fy, sign * fz, sign * mz))
                self.assertEqual(fx + int(rx), 0)
                self.assertEqual(sign * fz + 2 * int(rz), 0)
                for length, pair in zip(lengths, pairs, strict=True):
                    with self.subTest(case=key, span_mm=length):
                        ay, by = map(float, pair.split(","))
                        self.assertAlmostEqual(fy + ay + by, 0)
                        # Each printed reaction is rounded to the nearest 0.001 N.
                        residual = sign * mz + (by - ay) * length / 2
                        self.assertAlmostEqual(residual, 0, delta=0.0005 * length)
