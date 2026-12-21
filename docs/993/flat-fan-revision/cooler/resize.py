"""Charge-duty recovery by discrete core rows and independent inlet/exit sizing."""
import json
import math
from thermal import a,b,here,study,evaluate,high,grille,outlet,power,sha,pack


def size(rows):
    # One physical bank per side. Keep the pitch, channel depths and 470 mm hot length.
    span=9.8*rows-6
    g=study.geometry((470,span+.1,180,3,6,1.5,2.5,.15),.4)
    assert g["tubes"]==rows and math.isclose(g["span_mm"],span)
    for k in ("width_mm","metal_volume_m3","core_volume_l","cold_channels_per_gap"):
        g[k]*=2
    g.update(fin_family="offset",strip_length_mm=10,charge_parallel_banks=2)
    if rows==33:
        assert all(g[k]==v for k,v in pack(2.5).items() if k!="search_span_limit_mm")
    # Downstream fan and no recirculation make target flow independent of duct area.
    target=evaluate(g,.35,45,"target")
    assert target["correlation_admissible"] and target["meets_charge_dp"]
    mass=target["cooling_flow_kg_s"]
    core=target["core_pressure_loss_pa"]
    q=target["fan_volume_flow_m3_s"]
    eta=a["cooler_fan"]["efficiency"]
    spare=power*eta/q-core
    ambient=b["ambient_pressure_pa"]/(b["gas_constant_j_kg_k"]*318.15)
    head=.5*mass**2/ambient
    equal=exit_area=None
    if spare>0:
        equal=math.sqrt(3*head/spare)
        if spare>head/grille**2:
            exit_area=math.sqrt(2*head/(spare-head/grille**2))
            assert math.isclose(1/grille**2+2/exit_area**2,3/equal**2)
        result=study.state(g,mass,equal,"downstream",45,b,a,high)
        assert result["correlation_admissible"] and result["cooler_speed_ratio"]<=1.45
        assert abs(result["charge_outlet_c"]-59)<1e-5 and abs(result["cooler_shaft_power_w"]-power)<.01
    return dict(rows_per_bank=rows,span_mm=span,face_pair_m2=.00094*span,
                pair_core_mass_kg=g["metal_volume_m3"]*b["metal_density_kg_m3"],
                air_kg_s=mass,core_dp_pa=core,core_only_shaft_w=core*q/eta,
                remaining_duct_pa=spare,equal_inlet_and_exit_each_m2=equal,
                exit_at_original_grille_m2=exit_area,
                original_exit_only_pa=2*head/outlet**2)


if __name__=="__main__":
    cases=[size(n) for n in range(33,73)]
    assert all(c["original_exit_only_pa"]>c["remaining_duct_pa"] for c in cases)
    def first(k,limit=math.inf):
        return next(c["rows_per_bank"] for c in cases if c[k] is not None and c[k]<=limit)
    min_rows=first("equal_inlet_and_exit_each_m2")
    diagonal=math.hypot(325,272)
    assert min(c["span_mm"] for c in cases if c["remaining_duct_pa"]>0)>diagonal
    print(json.dumps(dict(status="unpackaged_capacity_screen",fit_verified=False,
                          thermal_sha256=sha(here/"thermal.json"),tilt_diagonal_mm=diagonal,
                          first_positive_duct_margin_rows=min_rows,
                          first_equal_035m2_rows=first("equal_inlet_and_exit_each_m2",.35),
                          first_original_grille_rows=first("exit_at_original_grille_m2"),
                          first_original_grille_exit_035m2_rows=first("exit_at_original_grille_m2",.35),
                          trials=cases),indent=2,allow_nan=False))
