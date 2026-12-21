"""Conditional side-window pressure screen. One fixed gear and two area bounds."""
from hashlib import sha256
import json
import numpy as np
import openmdao
import openmdao.api as om
from scipy.optimize import brentq
from matrix import HERE, audit, read, solve, duty, temps, stage, budget, pressure, gas

inlet=HERE.parent/"geometry/inlet.json"
evidence=read(inlet)
assert sha256((HERE/"results.json").read_bytes()).hexdigest()==evidence["thermal_sha256"]
assert not evidence["airflow_verified"] and evidence["side"]["circuit"]=="engine_fresh_only"
area=evidence["side"]["section_area_m2"]
low=min(c["flow"]*6500/c["rpm"] for c in stage["points"])


def screen(layout,k):
    def run(r,a,t,mode=duty[-1]):
        return solve(layout,mode,t,r,window_k_a2=k/(a*area)**2)

    def ratio(a):
        return brentq(lambda r:run(r,a,20)["shaft_w"]-budget,.9,1.02)

    def margin(a):
        r=ratio(a)
        return min(run(r,a,t,duty[0])["stage_flow_at_6500_rpm"] for t in temps)-low

    def check(a,r):
        cases=[run(r,a,t,mode) for mode in duty for t in temps]
        flags=[c["duty"]+"-"+str(c["ambient_c"]) for c in cases if c["model_flags"]]
        over=any(c["over_budget"] for c in cases)
        ok=not flags and not over
        c=cases[-1]
        fresh=c["fan_kg_s"]-c["recirculated_kg_s"]-c["charge_cooler_entrained_kg_s"]
        dp=k*fresh**2/(2*pressure/(gas*318.15)*(a*area)**2)
        return dict(area_m2=a*area,area_factor=a,ratio=r,screen_pass=ok,
                    rejected_cases=flags,over_budget=over,
                    reasons=sorted({flag for c in cases for flag in c["model_flags"]}),
                    max_shaft_w=max(c["shaft_w"] for c in cases),
                    max_total_shaft_w=max(c["total_shaft_w"] for c in cases),
                    track_45_window_pa=dp,track_45_fresh_kg_s=fresh,
                    min_track_fin_kg_s=min(min(c["fin_kg_s"]) for c in cases[-3:]) if ok else None)

    result=dict(layout=layout,window_k=k,drawn=check(1,ratio(1)),double=check(2,ratio(2)))
    threshold=1 if margin(1)>=0 else brentq(margin,1.,3.)
    result["idle_threshold_m2"]=threshold*area
    grid=[check(a,ratio(a)) for a in np.linspace(1.,2.,9)]
    result["grid_feasible_factors"]=[c["area_factor"] for c in grid if c["screen_pass"]]
    if threshold>2:
        # Check lower and higher gear ratios at the most open area as well.
        ratios=np.linspace(.90,1.02,13)
        assert not result["grid_feasible_factors"]
        assert all(not check(2,r)["screen_pass"] for r in ratios)
        result["rejected_double_ratios"]=ratios.tolist()
        result["optimum"]=None
        return result

    class Track(om.ExplicitComponent):
        def setup(self):
            self.add_input("ratio",.96)
            self.add_input("factor",2.)
            self.add_output("minimum")
            self.add_output("load")
            self.declare_partials("*","*",method="fd",step=1e-5)

        def compute(self,inputs,outputs):
            r,a=inputs["ratio"].item(),inputs["factor"].item()
            cases=[run(r,a,t) for t in temps]
            assert not any(c["model_flags"] for c in cases)
            outputs["minimum"]=min(min(c["fin_kg_s"]) for c in cases)
            outputs["load"]=max(max(c["shaft_w"]/budget,c["total_shaft_w"]/15000) for c in cases)

    p=om.Problem(reports=False)
    p.model.add_subsystem("track",Track(),promotes=["*"])
    p.driver=om.ScipyOptimizeDriver(optimizer="SLSQP",tol=1e-8,disp=False)
    p.model.add_design_var("factor",lower=threshold,upper=2.)
    p.model.add_design_var("ratio",lower=.90,upper=1.02)
    p.model.add_objective("minimum",scaler=-10.)
    p.model.add_constraint("load",upper=1.)
    p.setup()
    p.set_val("factor",(threshold+2)/2)
    status=p.run_driver()
    assert status.success
    optimum=check(p.get_val("factor").item(),p.get_val("ratio").item())
    p.cleanup()
    assert optimum["screen_pass"]
    best=max(c["min_track_fin_kg_s"] for c in grid if c["screen_pass"])
    assert abs(best-optimum["min_track_fin_kg_s"])<1e-5
    result.update(optimum=optimum,grid_best_kg_s=best)
    return result


if __name__=="__main__":
    audit()
    print(json.dumps(dict(status="conditional_network_only",airflow_verified=False,
                          inlet_sha256=sha256(inlet.read_bytes()).hexdigest(),
                          openmdao=openmdao.__version__,
                          trials=[screen(l,k) for l in ("split","tuned") for k in (1,2)]),
                     allow_nan=False,indent=2))
