"""Sealed engine circuit. Replace the bay loss at the stated density and fresh flow."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

here=Path(__file__).resolve().parent
old=here.parent/"flat-fan-installed/thermal"
sys.path.insert(0,str(old))
import matrix as m


def run():
    m.audit()
    guides=m.read(here/"baffles/results.json")
    drive=m.read(here/"drive/loads.json")
    cooler=m.read(here/"cooler/thermal.json")
    ratio=drive["selected_ratio"]
    eta=drive["assumed_efficiency_per_stage"]**2
    assert ratio==.9375 and eta==.97**2 and drive["drive_budget_W"]==m.budget
    assert guides["baseline_sha256"]==sha256(m.FLOW.read_bytes()).hexdigest()
    assert guides["density_kg_m3"]==m.rho0 and not guides["installed_verified"]
    selected=guides["variants"][guides["selected"]]
    assert selected["numerical_screen_pass"] and selected["cases"][-1]["h_mm"]==6
    saved=m.read(old/"results.json")["layouts"]["split"]["steady"][-1]
    assert saved==m.solve("split",m.duty[-1],45)
    hot=[c["result"] for t in cooler["trials"] for c in t["cases"]
         if c["ambient_c"]==45 and c["criterion"]=="shaft" and c["result"]["correlation_admissible"]]
    assert hot and all(not c["meets_59c"] and abs(c["cooler_shaft_power_w"]+m.budget-15000)<.01 for c in hot)
    inlet=m.read(here/"intake/results.json")
    bay=m.read(old.parent/"bay/results.json")
    assert not inlet["installed_verified"] and not bay["installed_verified"]
    qref,rhoref=1.99028,1.1095
    assert np.isclose(inlet["flow_m3_s"],qref) and np.isclose(bay["rho_kg_m3"],rhoref)
    assert np.isclose(bay["flow_m3_s"],qref)
    prior_losses=[bay[k]["cases"][-1]["history"][-1]["mouth"]["loss_pa"] for k in ("both","extended")]

    def case(layout,mode,t,pa,fins):
        # With no return air, rho_in = rho_ambient and all the flow crosses the inlet.
        extra=2*(pa/(rhoref*qref**2)-80/(m.rho0*m.q0**2))
        assert extra>=0
        header=dict(layout=layout,duty=mode[0],ambient_c=t,engine_rpm=mode[2],fan_rpm=mode[2]*ratio,
                    reference_inlet_pa=pa,reference_fins_pa=fins)
        try:
            c=m.solve(layout,mode,t,ratio,recirc=0,carry=0,window_k_a2=extra,fins=fins)
        except ValueError as error:
            if "different signs" not in str(error):
                raise
            return dict(header,flags=["no_bracket"],fin_kg_s=None,head_c=None)
        q=c["q_m3_s"]
        rho=c["fan_kg_s"]/q
        loss=pa*(rho/rhoref)*(q/qref)**2
        assert np.isclose(c["bay_pa"]+.5*extra*rho*q*q,loss)
        assert c["fan_in_c"]==t
        drive_w=c["shaft_w"]/eta
        flags=c["model_flags"].copy()
        if drive_w>m.budget+.01:
            flags.append("drive_budget")
        assert abs(c["pressure_residual_pa"])<1e-4
        if not flags:
            assert np.isclose(sum(c["fin_kg_s"]),.9*c["fan_kg_s"]) and len(c["fin_kg_s"])==6
        return dict(header,flags=flags,root_q_m3_s=q,inlet_pa=loss,fan_pa=c["fan_pa"],shaft_w=c["shaft_w"],
                    drive_w=drive_w,with_full_cooler_reserve_w=drive_w+15000-m.budget,
                    fin_kg_s=None if flags else c["fin_kg_s"],head_c=None if flags else c["head_c"])

    # Use a new branch key only for the duration of this calculation.
    layouts=m.duct["layouts"]
    assert "guided" not in layouts
    layouts["guided"]=selected
    try:
        cases=[case("guided",mode,t,p,250) for mode in m.duty for t in m.temps for p in (80,120,160)]
        controls=[case("split",m.duty[-1],45,p,250) for p in (80,120,160)]
        previous=[case("guided",m.duty[-1],45,p,250) for p in prior_losses]
        fins=[case("guided",m.duty[-1],45,120,p) for p in (0,500,1000)]
    finally:
        del layouts["guided"]
    assert saved==m.solve("split",m.duty[-1],45)
    paths=["intake/results.json","../flat-fan-installed/bay/results.json",
           "baffles/results.json","drive/loads.json","cooler/thermal.json","../flat-fan-installed/thermal/matrix.py"]
    return dict(installed_verified=False,thermal_verified=False,prior_inlet_stress=previous,inputs={p:sha256((here/p).read_bytes()).hexdigest() for p in paths},
                ratio=ratio,efficiency=eta,drive_budget_w=m.budget,reference_q_m3_s=qref,
                reference_rho_kg_m3=rhoref,ports=m.ports,charge_45c_at_allocation=[c["charge_outlet_c"] for c in hot],
                nominal=cases,plain_track=controls,fin_sensitivity=fins)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
