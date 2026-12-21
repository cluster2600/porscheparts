"""Fixed external pack. Sweep pitches at fixed charge pressure ratio and fan power."""
import json
import math
from scipy.optimize import brentq
from thermal import a,b,high,grille,outlet,study,pack,power,here,sha

area=math.sqrt(a["duct_loss_k"]/(1/grille**2+2/outlet**2))


def trial(hot,cold):
    g=pack(cold,hot)
    def point(m):
        def state(q):
            return study.state(g,q,area,"downstream",45,b,a,dict(high,charge_mass_flow_kg_s=m))
        c=state(brentq(lambda q:state(q)["cooler_shaft_power_w"]-power,.6,7))
        assert abs(c["cooler_shaft_power_w"]-power)<.01 and abs(c["energy_residual_w"])<1e-6
        return c
    def ok(c):
        return (c["correlation_admissible"] and c["cooler_speed_ratio"]<=1.45
                and c["charge_pressure_loss_pa"]<=b["charge_pressure_loss_budget_pa"])
    rated=point(high["charge_mass_flow_kg_s"])
    r=dict(hot_pitch_mm=hot,cold_pitch_mm=cold,core_pair_kg=g["metal_volume_m3"]*b["metal_density_kg_m3"],
           high_c=rated["charge_outlet_c"],high_charge_dp_pa=rated["charge_pressure_loss_pa"],
           high_heat_w=rated["heat_rejection_w"],high_cooling_kg_s=rated["cooling_flow_kg_s"],
           high_admissible=ok(rated))
    # Find charge mass giving 59 C under the same hypothetical fan shaft cap.
    load=brentq(lambda m:point(m)["charge_outlet_c"]-59,.15,.62)
    t=point(load)
    assert math.isclose(t["charge_outlet_c"],59,abs_tol=1e-6)
    assert point(load-.001)["charge_outlet_c"]<59<point(load+.001)["charge_outlet_c"]
    return dict(**r,target_charge_kg_s=load,target_heat_w=t["heat_rejection_w"],target_admissible=ok(t))


if __name__=="__main__":
    rows=[trial(h/10,c/10) for h in range(14,23) for c in range(18,39)]
    valid=[r for r in rows if r["high_admissible"] and r["target_admissible"]]
    cool=min(valid,key=lambda r:r["high_c"])
    load=max(valid,key=lambda r:r["target_heat_w"])
    assert min(r["high_c"] for r in rows if r["high_admissible"])>60
    print(json.dumps(dict(physical_performance_accepted=False,thermal_sha256=sha(here/"thermal.json"),
                          admissible=len(valid),lowest_hot_case=cool,greatest_59c_duty=load,
                          trials=rows),indent=2,allow_nan=False))
