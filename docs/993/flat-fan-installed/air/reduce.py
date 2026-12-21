"""Check direct CFD outputs against inlet fluxes and the separate network demand."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from report import feed_pressure, numbers, reduce_case

base = Path(__file__).resolve().parents[1]
thermal = base/"thermal/results.json"
geometry = json.loads((base/"geometry/results.json").read_text())["prototypes"]


def case_result(folder, part, level, speed):
    c = folder/f"{part}-{level}-{speed}"
    a = json.loads((c/"input.json").read_text())
    assert (a["part"],a["level"],a["nominal_speed_m_s"]) == (part,level,speed)
    assert a["source"] == geometry[part]["sha256"]
    assert a.get("outlet_z_mm",-144) == (-324 if folder.name=="long" else -144)
    r = reduce_case(c,("feed","out"))
    assert a["cells"] == r["cells"]
    q = -r["mean_m3_s"]["feed"]
    assert np.isclose(q,speed*a["nominal_mm2"]*1e-6,atol=1e-12)
    assert np.isclose(q*4*geometry[part]["fins_observed"],a["full_pack_m3_s"])
    prior = numbers((c/"400/phi").read_text().split("\n    feed\n")[1])
    assert np.isclose(-prior.sum(),q,atol=1e-12)
    _,p400 = feed_pressure(c,400,prior)
    p500 = r["static_feed_pa_at_density_1"]
    assert p500>0
    return {**a,**r,"snapshot_change_pct":100*abs(p400/p500-1),
            "return_pct_of_net":100*r["reverse_outlet_m3_s"]/r["mean_m3_s"]["out"],
            "p500_sha256":sha256((c/"500/p").read_bytes()).hexdigest(),
            "u500_sha256":sha256((c/"500/U").read_bytes()).hexdigest()}


def run(root):
    results = {}
    area = 0.
    for part in ("Barrel","Head"):
        results[part] = {}
        for speed in (30,60):
            grids = [case_result(root/"air",part,h,speed) for h in (1,2,3)]
            long = [case_result(root/"long",part,h,speed) for h in ((1,2) if speed==30 else (2,))]
            key = "static_feed_pa_at_density_1"
            grid = 100*abs(grids[1][key]/grids[2][key]-1)
            shift = 100*abs(grids[1][key]/long[-1][key]-1)
            stable = all(c["max_balance_pct"]<.1 and c["max_window_shift_pct"]<1
                         and c["snapshot_change_pct"]<1 for c in grids+long)
            results[part][str(speed)] = dict(short=grids,extended=long,grid_change_pct=grid,
                outlet_change_pct=shift,pressure_screen_pass=bool(stable and grid<3 and shift<3))
        area += grids[2]["nominal_mm2"]*geometry[part]["fins_observed"]*4
    assert area == 1788
    demand = {}
    network = json.loads(thermal.read_text())
    assert not network["installed_verified"]
    for name,layout in network["layouts"].items():
        track, = [c for c in layout["steady"] if c["duty"]=="track" and c["ambient_c"]==45]
        assert not track["model_flags"]
        rho = track["fan_kg_s"]/track["q_m3_s"]
        q = np.array(track["fin_kg_s"])/rho
        assert np.isclose(q.sum()+track["bypass_kg_s"]/rho,track["q_m3_s"])
        demand[name] = {p:dict(network_m3_s=v,implied_speed_m_s=v*1e6/area,
                              area_at_60_mm2=v*1e6/60)
                        for p,v in zip(network["ports"],q,strict=True)}
    return dict(installed_verified=False,fin_resistance_calibrated=False,
                thermal_sha256=sha256(thermal.read_bytes()).hexdigest(),cases=results,
                nominal_area_per_station_mm2=area,volume_at_60_per_station_m3_s=area*60e-6,
                track_45C_assumed_demand=demand)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])),indent=2,allow_nan=False))
