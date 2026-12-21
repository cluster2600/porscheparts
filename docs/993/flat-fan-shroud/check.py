"""Offline cross-check of the shroud study. Run with assertions enabled."""
import json
from math import isclose
from pathlib import Path

base = Path(__file__).resolve().parent


def read(name):
    return json.loads((base/name).read_text())


geometry = read("checks.json")
flow = read("flow/results.json")
laminate = read("laminate/results.json")
fit = read("installation/clearance.json")
original = read("installation/results.json")
assert not flow["installed_flow_verified"] and not laminate["strength_qualified"]
assert not any(fit[k] for k in ("fit_verified","transmission_defined","manifold_included"))
assert fit["unsupported_axial_space_mm"]>100 and fit["upper_max_z_mm"]>300
assert all(v is None for v in original["interfaces"].values())
assert set(geometry)==set(laminate["cases"]) and len(geometry)==10
for tag, pair in geometry.items():
    assert all(s["regions"]==1 and s["open_or_nonmanifold"]==0 and s["min_triangle"]>0 for s in pair.values())
    sha = pair["shroud"]["checked_sha256"]
    assert sha==laminate["cases"][tag]["checked_sha256"]
    if tag.startswith(("split-","tuned-")):
        case = fit["cases"][tag]
        assert case["checked_shell_sha256"]==sha and case["upper_inside"]==case["drive_inside"]==0
        assert case["drive_triangle_lower_bound_mm"]>0 and min(case["dry_tube_clearances_mm"])>0
    else:
        hits = original["cases"][tag.split("-")[0]]["shell_intersections"]
        assert all(v["deeper_than_1mm"]>0 for v in hits.values())

hashes = set()
for layout, data in flow["layouts"].items():
    assert [c["h_mm"] for c in data["cases"]]==[10,8,6]
    assert data["numerical_screen_pass"] == (layout!="tall")
    for c in data["cases"]+list(data["trials"].values()):
        assert c["source_sha256"]==geometry[layout+"-1"]["air"]["checked_sha256"]
        hashes.add(c["last_phi_sha256"])
        q = c["mean_m3_s"]
        assert len(q)==7 and abs(sum(q.values()))<.001*c["flow"]
        assert isclose(-q["feed"],c["flow"],rel_tol=1e-7)
        assert isclose(c["required_pa"],flow["density_kg_m3"]*(c["static_feed_pa_at_density_1"]+c["kinetic_m2_s2"]))
        assert c["stable"]==(c["max_balance_pct"]<.1 and max(c["max_window_shift_pct"],c["pressure_snapshot_change_pct"])<1)
    if data["numerical_screen_pass"]:
        assert data["max_flow_change_pct"]<3 and data["pressure_change_pct"]<3
        assert all(c["stable"] for c in data["cases"])
        trial = data["trials"]["corrected" if layout=="tuned" else "matched"]
        assert trial["stable"] and abs(trial["pressure_residual_pct"])<1
    else:
        assert not data["additional_load_pa"] and not data["trials"]
assert len(hashes)==26
a = flow["layouts"]["split"]["trials"]
b = flow["layouts"]["tuned"]["trials"]
for name in ("swirl","bank"):
    assert a[name]["stable"] and not b[name]["stable"]
assert a["matched"]["flow"]<b["corrected"]["flow"]
assert sum(a["matched"]["projected_final_m3_s"].values())>sum(b["corrected"]["projected_final_m3_s"].values())
print("Five designs, ten geometry pairs, four clearance trials and 26 CFD outcomes checked.")
