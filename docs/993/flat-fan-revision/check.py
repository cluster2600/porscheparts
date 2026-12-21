"""Verify the revision receipts without CAD, private files or a solver."""
from collections import Counter
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

here=Path(__file__).resolve().parent


def read(path):
    return json.loads((here/path).read_text())


def digest(path):
    return sha256((here/path).read_bytes()).hexdigest()


scene=read("assembly.json")
assert scene["scene_sha256"]==read("../flat-fan-installed/geometry/lift.json")["assembly_sha256"]
assert scene["objects"]==73 and scene["new_pairs_checked"]==1808
assert Counter(scene["groups"].values())==dict(base=41,drive=16,cooler=11,intake=3,baffles=2)
assert len(scene["triangle_contacts"])==7 and not scene["manufacturing_authorized"]
for group,name in (("drive","results"),("cooler","geometry"),("intake","results"),("baffles","fit")):
    assert scene["sources"][group]==digest(f"{group}/{name}.json")
    assert read(f"{group}/{'geometry' if group=='cooler' else 'results'}.json")["source_sha256"]==digest(f"{group}/Program.cs")
drive=read("drive/results.json")
loads=read("drive/loads.json")
assert not (drive["fit_verified"] or drive["torque_transfer_verified"] or loads["load_capacity_verified"])
assert loads["geometry_sha256"]==digest("drive/results.json")
pitch=read("cooler/pitch.json")
resize=read("cooler/resize.json")
assert pitch["thermal_sha256"]==resize["thermal_sha256"]==digest("cooler/thermal.json")
assert len(pitch["trials"])==189 and round(pitch["lowest_hot_case"]["high_c"],2)==71.31
assert resize["first_equal_035m2_rows"]==65 and not (resize["fit_verified"] or pitch["physical_performance_accepted"])

intake=read("intake/results.json")
wedge=read("wedge/results.json")
assert intake["source_sha256"]==wedge["source_sha256"] and intake["flow_m3_s"]==wedge["requested_m3_s"]
assert [c["mesh"]["h_target_mm"] for c in intake["cases"]]==[8,6,5,4]
assert all(c["max_imbalance_pct"]<.1 and c["mesh"]["air_sha256"]==intake["parts"]["Air"]["sha256"]
           for c in intake["cases"])
assert not intake["mouth_checks_pass"] and intake["pressure_change_pct"]>15
assert not wedge["first"]["screen_pass"] and wedge["second"]["screen_pass"]
guides=read("baffles/results.json")
assert guides["selected"]=="swept" and guides["matched"]["match_pass"]
assert round(guides["matched"]["spread_pct"],2)==2.37
grid=read("baffles/grid.json")
assert grid["guide_sha256"]==digest("baffles/results.json") and not grid["installed_verified"]
for layout in ("plain","swept"):
    assert grid[layout]["screen_pass"] and [v["h_mm"] for v in grid[layout]["cases"]]==[10,8,6]
for plain,swept in zip(grid["plain"]["cases"],grid["swept"]["cases"],strict=True):
    assert swept["spread_pct"]<plain["spread_pct"] and swept["flow"]<plain["flow"]
assert set(grid["stresses"])=={"bank","swirl"}
net=read("network.json")
for path,expected in net["inputs"].items():
    assert digest(path)==expected, path
assert net["ratio"]==loads["selected_ratio"]==.9375
assert not net["thermal_verified"] and not any(c["installed_verified"] for c in (scene,intake,wedge,guides,net))
assert len(net["nominal"])==45 and sum(not c["flags"] for c in net["nominal"])==33
for case in net["nominal"]+net["fin_sensitivity"]+net["prior_inlet_stress"]:
    if case["flags"]:
        assert case["fin_kg_s"] is None and case["head_c"] is None
    else:
        assert len(case["fin_kg_s"])==6 and min(case["fin_kg_s"])>0
        assert isclose(case["fan_rpm"],case["engine_rpm"]*net["ratio"])
        assert case["drive_w"]<=net["drive_budget_w"]
print("993 revision receipts agree. Installation and heat rejection remain unverified.")
