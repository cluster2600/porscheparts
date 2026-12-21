"""Independent charge air study using the existing mixed-flow heat exchanger model."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

here=Path(__file__).resolve().parent
base=here.parents[3]/"twins/993-intercooler/750-hp"
sys.path.insert(0,str(base/"hot-weather/source"))
import study


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


old=base/"hot-weather/results/study.json"
prior=read(old)
for path,digest in prior["source_hashes"].items():
    assert sha(base/path)==digest
assert not any(prior["acceptance"].values())
a=prior["layout_input"]["assumptions"]
b=read(base/"requirements.json")["assumed"]
high=b["scenarios"][-1]
original=prior["selected"]["design_point"]
power=original["cooler_shaft_power_w"]
side=read(here/"geometry.json")
assert sha(here/"Program.cs")==side["source_sha256"] and not side["fit_verified"]
outlet=sum(side["parts"]["Discharge_"+n]["exit_mm2"] for n in "LR")*1e-6
grille=32*(300*25-(4-math.pi)*4**2)*1e-6
assert grille>outlet and a["charge_pipe_id_mm"]==80 and a["duct_loss_k"]==3


def pack(pitch,hot_pitch=1.5):
    g=study.geometry((470,318,180,3,6,hot_pitch,pitch,.15),.4)
    assert math.isclose(g["span_mm"],317.4)
    # Fold the two physical cores into one parallel-bank calculation. Each bank
    # truncates its own outer cold channel. The aggregate adds one cold fin per gap.
    for k in ("cold_channels_per_gap","metal_volume_m3","core_volume_l","width_mm"):
        g[k]*=2
    g.update(fin_family="offset",strip_length_mm=10,charge_parallel_banks=2)
    return g


def evaluate(g,area,temp,point):
    def state(mass):
        return study.state(g,mass,area,"downstream",temp,b,a,high)
    if point=="shaft":
        mass=study.root(lambda m:power-state(m)["cooler_shaft_power_w"],.6,7)
        c=state(mass)
        assert abs(c["cooler_shaft_power_w"]-power)<.01
    elif point=="speed":
        c=study.fixed_speed(g,dict(original,duct_area_m2=area),temp,b,a,high)
        assert abs(c["cooler_speed_ratio"]-original["cooler_speed_ratio"])<1e-5
    else:
        c=study.required(g,area,"downstream",temp,b,a,high,59)
        if c is None:
            return None
        assert abs(c["charge_outlet_c"]-59)<1e-5
    assert abs(c["energy_residual_w"])<1e-6 and not c["physical_performance_accepted"]
    assert math.isclose(c["heat_rejection_w"],high["charge_mass_flow_kg_s"]*b["hot_cp_j_kg_k"]*
                        (c["compressor_outlet_c"]-c["charge_outlet_c"]))
    c["within_cooler_allocation"]=c["cooler_shaft_power_w"]<=power+.01
    c["within_speed_screen"]=c["cooler_speed_ratio"]<=prior["assumptions"]["max_cooler_speed_ratio"]
    c["meets_59c"]=c["charge_outlet_c"]<=59.00001
    c["meets_charge_dp"]=c["charge_pressure_loss_pa"]<=b["charge_pressure_loss_budget_pa"]
    c["passes"]=all(c[k] for k in ("within_cooler_allocation","within_speed_screen",
                                    "meets_59c","meets_charge_dp","correlation_admissible"))
    return c


def run():
    original_check=evaluate(prior["selected"]["geometry"],.35,45,"target")
    assert all(original_check[k]==v for k,v in original.items())
    ref=prior["selected"]["geometry"]
    rows=[]
    for pitch,kin,kout in ((3,1,2),(2.5,1,2),(2.5,.5,1),(2.5,1.5,3)):
        # Same ambient-density loss convention as the historical helper, separate areas.
        area=math.sqrt(a["duct_loss_k"]/(kin/grille**2+kout/outlet**2))
        g=pack(pitch)
        cases=[dict(ambient_c=t,criterion=point,result=evaluate(g,area,t,point))
               for t in (35,45) for point in ("shaft","speed","target")]
        c=cases[3]["result"]
        rho=b["ambient_pressure_pa"]/b["gas_constant_j_kg_k"]/318.15
        inlet_loss,exit_loss=[k*c["cooling_flow_kg_s"]**2/(2*rho*ar**2)
                              for k,ar in ((kin,grille),(kout,outlet))]
        assert math.isclose(c["core_pressure_loss_pa"]+inlet_loss+exit_loss,c["fan_total_pressure_pa"])
        rows.append(dict(geometry=g,core_pair_kg=g["metal_volume_m3"]*b["metal_density_kg_m3"],
                         k_lid=kin,k_discharge=kout,shaft_45_lid_pa=inlet_loss,shaft_45_exit_pa=exit_loss,
                         cases=cases))
    assert min(row["cases"][3]["result"]["charge_outlet_c"] for row in rows)>60
    return dict(status="conditional_layout_rejected_at_hot_duty",thermal_verified=False,
                prior_sha256=sha(old),geometry_sha256=sha(here/"geometry.json"),
                old_area_m2=ref["width_mm"]*ref["span_mm"]*1e-6,core_pair_area_m2=.470*.3174*2,
                lid_m2=grille,discharge_m2=outlet,prior=original_check,trials=rows)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
