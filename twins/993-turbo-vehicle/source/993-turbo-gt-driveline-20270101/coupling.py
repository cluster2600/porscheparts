"""993 GT study only. Independent load and slip inputs, no fitted coupling law."""
import csv
import hashlib
import json
import math
import re
import subprocess
from itertools import product
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "993-turbo-gt-clearance-20270101"
PET = Path(os.environ['TWIN_993_PET'])
BOOK = Path(os.environ['TWIN_993_DOCUMENTS']) / 'P993-Manuel de Bord.pdf'
SHOP = HERE.parent / "993-turbo-estimates-20261229/review/workshop-II.pdf"


def page(pdf, n):
    return subprocess.check_output(
        ["pdftotext", "-layout", "-f", str(n), "-l", str(n), str(pdf), "-"], text=True)


def inputs():
    old = json.loads((OLD / "awd.json").read_text())
    hashes = {}
    for path in (PET, BOOK, SHOP, OLD / "awd_loads.csv"):
        with path.open("rb") as f:
            hashes[path.name] = hashlib.file_digest(f, "sha256").hexdigest()
        if path.suffix == ".pdf":
            assert hashes[path.name] == old["source_sha256"][path.name]
    pages = {n: page(PET, n) for n in (155, 174, 191, 193)}
    parts = {}
    for n, expected in [
        (155, {"tube": "964 421 012 24", "tube_exchange": "964 421 012 AX",
               "sleeve": "477 521 145 A", "screw": "477 521 501 A"}),
        (191, {"vc": "964 339 021 01", "vc_drive_shaft": "964 302 112 06",
               "needle_cage": "999 201 054 00"}),
    ]:
        assert "G64.51" in pages[n] and all(x in pages[n] for x in expected.values())
        parts.update(expected)
    assert "G64.51" in pages[174] and all("31 : 9" in pages[i] for i in (174, 193))
    teeth = re.findall(r"Z\s*=\s*(\d+)\s*:\s*(\d+)", pages[174])
    ratios = [int(a)/int(b) for a, b in teeth]
    printed = [float(line.split()[-2].replace(",", ".")) for line in page(BOOK, 125).splitlines()
               if re.match(r"^[1-6].*vitesse", line)]
    assert len(ratios) == 6 and [round(r, 2) for r in ratios] == printed
    assert "540 Nm" in page(BOOK, 124)
    with (OLD / "awd_loads.csv").open() as f:
        prior = {(float(r["clutch_demand_Nm"]), int(r["gear"]), float(r["front_fraction"])):
                 float(r["coupling_and_tube_Nm"]) for r in csv.DictReader(f)}
    return ratios, prior, hashes, parts


def run():
    ratios, prior, hashes, parts = inputs()
    rows = []
    # 3500 rpm is an illustrative power-balance point. Duration is a sensitivity axis.
    rpm = 3500
    for torque, gear, share, slip, dt in product(
            (540, 712, 890), range(1, 7), (0.05, 0.20, 0.40), (10, 50, 100), (0.25, 1, 5)):
        ratio = ratios[gear - 1]
        drive_rpm = rpm / ratio
        front_rpm = drive_rpm - slip
        assert front_rpm > 0
        vc = torque * ratio * share
        assert abs(vc - prior[torque, gear, share]) < 1e-6
        heat = vc * slip * math.pi / 30000
        rear_power = (torque * ratio - vc) * drive_rpm * math.pi / 30000
        front_power = vc * front_rpm * math.pi / 30000
        input_power = torque * rpm * math.pi / 30000
        assert math.isclose(rear_power + front_power + heat, input_power)
        assert math.isclose(heat * dt, vc * math.tau * (slip * dt / 60) / 1000)
        rows.append(dict(input_Nm=torque, gear=gear, front_torque_share=share, vc_slip_rpm=slip,
                         duration_s=dt, engine_rpm=rpm, rear_pinion_rpm=drive_rpm,
                         front_pinion_rpm=front_rpm, vc_and_centre_shaft_Nm=vc,
                         slip_heat_kW=heat, generated_heat_kJ=heat * dt))
    assert len(rows) == 486
    hottest = {t: max((r for r in rows if r["input_Nm"] == t),
                      key=lambda r: r["generated_heat_kJ"]) for t in (540, 712, 890)}
    assert math.isclose(hottest[890]["generated_heat_kJ"], 1.25 * hottest[712]["generated_heat_kJ"])
    report = dict(profile="G64.51 reference, GT demand sensitivity only",
                  status="No measured transfer law or approved capacity. Shares and slip are independent.",
                  source_sha256=hashes, reference_parts=parts, cases=len(rows),
                  largest_generated_heat_in_grid=hottest,
                  rated_hot_torque_Nm=None, rated_event_energy_kJ=None, predicted_temperature_C=None,
                  shaft_verified_capacity_Nm=None, capacity_verified=False)
    with (HERE / "coupling.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        for row in rows:
            w.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    (HERE / "coupling.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run()
