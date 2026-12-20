"""Offline numerical consistency checks on the saved screening evidence."""
import json
from pathlib import Path
import math

folder = Path(__file__).resolve().parent
rows = json.loads((folder/"results.json").read_text())
assert set(rows)=={"270","300"}
for n, expected_r, expected_count in (("270",135.246,13),("300",150,15)):
    row = rows[n]
    assert row["installed_flow_verified"] is False
    model = row["model"]
    assert model["radius"]==expected_r and model["count"]==expected_count
    assert len(model["blades"])==len(model["vanes"])==11
    assert model["worst"] == min(p["flow"] for p in model["points"])
    for part in ("rotor","stator"):
        solid=row["solids"][part]
        assert solid["regions"]==1 and solid["open_or_nonmanifold"]==0 and solid["min_triangle"]>0
        assert len(solid["sha256"])==64 and solid["volume_mm3"]>0
    for layout in ("direct","expanded"):
        study = row[layout]
        assert [c["cells"] for c in study["cases"]]==[16896,57024,135168]
        for c in study["cases"]:
            rates = c["mean_m3_s"]
            assert set(rates)=={"feed","L1","L2","L3","R1","R2","R3"}
            assert abs(sum(rates.values())/rates["feed"])<.001
            assert all(q>0 for key,q in rates.items() if key!="feed")
            assert math.isclose(-rates["feed"],model["points"][1]["flow"],rel_tol=1e-6)
            assert c["max_window_shift_pct"]<1 and c["max_balance_pct"]<.1
        medium,fine = [c["mean_m3_s"] for c in study["cases"][1:]]
        delta = max(abs(medium[key]/fine[key]-1) for key in fine)*100
        assert math.isclose(delta,study["max_fine_change_pct"]) and delta<3
        match=study["match"]
        assert math.isclose(match["required_air_w"],-fine["feed"]*match["required_pa"],rel_tol=1e-6)
        if match["rotor_stall_count"] or match["stator_stall_count"]:
            assert match["admissible_flow_m3_s"] is None
    assert row["direct"]["match"]["required_air_w"]>5947
print("Checked both stages, 12 CFD runs and all six outlets per case.")
