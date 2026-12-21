"""Offline consistency of the installed-study receipts. Requires no scans or solver."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

here=Path(__file__).resolve().parent


def read(path):
    return json.loads((here/path).read_text())


def digest(path):
    return sha256((here/path).read_bytes()).hexdigest()


g=read("geometry/results.json")
lift=read("geometry/lift.json")
inlet=read("geometry/inlet.json")
air=read("air/results.json")
bay=read("bay/results.json")
net=read("thermal/results.json")
opt=read("thermal/optimisation.json")
assert g["source_sha256"]==digest("geometry/Program.cs") and g["objects"]==90
assert len(g["interfaces"])==6 and all(v is None for v in g["interfaces"].values())
assert not (g["fit_verified"] or g["airflow_verified"] or g["manufacturing_authorized"] or lift["fit_verified"])
assert len(g["prototypes"])==12 and g["obstruction_trials"]["Drive_disconnected_vs_Case"]["inside_beyond_1mm"]>0
assert isclose(g["packaging_mm"]["core_overrun"],186,abs_tol=1e-4)
ref=read("../flat-fan-shroud/installation/clearance.json")
assert lift["shell_sha256"]==ref["cases"]["split-1"]["checked_shell_sha256"]
samples=lift["samples"]
assert samples[0]["lift_mm"]==0 and samples[-1]["lift_mm"]==ref["unsupported_offset_mm"]
steps=[b["lift_mm"]-a["lift_mm"] for a,b in zip(samples,samples[1:])]
bound=min(max(s["case_depth_mm"],s["shell_depth_mm"]) for s in samples)-max(steps)/2
assert min(steps)>0 and isclose(bound,lift["min_witness_penetration_mm"]) and bound>1
assert inlet["geometry_sha256"]==digest("geometry/results.json")
assert inlet["thermal_sha256"]==air["thermal_sha256"]==digest("thermal/results.json")
assert bay["source_sha256"]==opt["inlet_sha256"]==digest("geometry/inlet.json")
assert not any(c["installed_verified"] for c in (bay,air,net))
assert not (net["manufacturing_authorized"] or air["fin_resistance_calibrated"] or opt["airflow_verified"])
for path,expected in net["hashes"].items():
    assert digest(here.parents[2]/path)==expected
for name,layout in net["layouts"].items():
    assert len(layout["steady"])==15 and len(layout["soak"])==3
    for c in layout["steady"]:
        assert len(c["fin_kg_s"])==6 and not c["model_flags"]
        assert isclose(sum(c["fin_kg_s"])+c["bypass_kg_s"],c["fan_kg_s"])
        assert abs(c["pressure_residual_pa"])<1e-4
    track=layout["steady"][-1]
    assert track["ambient_c"]==45 and track["duty"]=="track"
    for p,m in zip(net["ports"],track["fin_kg_s"],strict=True):
        v=air["track_45C_assumed_demand"][name][p]
        assert isclose(v["network_m3_s"],m*track["q_m3_s"]/track["fan_kg_s"])
        assert isclose(v["area_at_60_mm2"]*60,v["implied_speed_m_s"]*air["nominal_area_per_station_mm2"])
        assert v["network_m3_s"]>3*air["volume_at_60_per_station_m3_s"]
assert len(opt["trials"])==4
for row in opt["trials"]:
    if row["optimum"] is None:
        assert not row["double"]["screen_pass"] and not row["grid_feasible_factors"]
    else:
        assert row["optimum"]["screen_pass"] and abs(row["optimum"]["min_track_fin_kg_s"]-row["grid_best_kg_s"])<1e-5

runs=set()
for part,series in air["cases"].items():
    for speed,group in series.items():
        assert not group["pressure_screen_pass"] and group["outlet_change_pct"]>3
        for c in group["short"]+group["extended"]:
            assert c["source"]==g["prototypes"][part]["sha256"] and c["max_balance_pct"]<.1
            assert isclose(-c["mean_m3_s"]["feed"],c["nominal_mm2"]*int(speed)*1e-6,rel_tol=1e-7)
            runs.add(c["last_phi_sha256"])
assert len(runs)==18
for key in ("direct","extended","wide","raised","both","settle"):
    trial=bay[key]
    grid=[c["mesh"]["h_target_mm"] for c in trial["cases"]]
    assert grid==([12,9,7] if key in ("direct","settle") else [12,9,7,6])
    for c in trial["cases"]:
        assert c["max_imbalance_pct"]<.1
        runs.add(c["final_phi_sha256"])
    if key!="direct":
        pressures=[c["history"][-1]["mouth"]["loss_pa"] for c in trial["cases"]]
        change=100*abs(pressures[-2]/pressures[-1]-1)
        assert isclose(change,trial["mouth_change_pct"]) and min(pressures)>bay["path_budget_pa"]
        assert trial["mouth_checks_pass"]==(change<3 and max(trial["mouth_shifts_pct"])<1)
assert len(runs)==40
print("Checked 90 scene objects by receipt, lift coverage, 40 CFD records, six-port balances and four optimisation trials.")
