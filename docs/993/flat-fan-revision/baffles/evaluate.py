"""Compare the three common grids at fixed flow and a separate fixed-power check."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from compare import compare, measure, study, budget, rho
from prepare import model

base=Path(__file__).resolve().parent


def evaluate(directory):
    data=study/"flow/results.json"
    prior=json.loads(data.read_text())["layouts"]["split"]
    seed={k:measure(directory/k,"split",8) for k in ("short","medium")}
    variants={k:compare(directory/k,"split") for k in ("swept","reverse")}
    chosen=variants["swept"]
    assert chosen["numerical_screen_pass"]
    for old,new in zip(prior["cases"],chosen["cases"],strict=True):
        assert old["h_mm"]==new["h_mm"] and old["area_mm2"]==new["area_mm2"]
        assert np.isclose(old["flow"],new["flow"]) and new["min_l_s"]>old["min_l_s"]
        assert new["spread_pct"]<old["spread_pct"]
        for side,g in new["guides"].items():
            assert abs(g["raster_mm3"]/g["volume_mm3"]-1)<.05
            assert g["source"]==chosen["cases"][0]["guides"][side]["source"]
    check=measure(directory/"swept","split",6,"matched")
    assert np.isclose(chosen["additional_load_pa"]["0"]["admissible_flow_m3_s"],check["flow"])
    check["pressure_residual_pct"]=100*(check["required_pa"]/check["available_pa"]-1)
    check["match_pass"]=bool(check["stable"] and abs(check["pressure_residual_pct"])<1)
    for case in (prior["trials"]["matched"],check):
        assert abs(sum(case["mean_m3_s"].values()))<case["flow"]*.001
    out=dict(installed_verified=False,solver="OpenFOAM v2406 simpleFoam kOmegaSST",
             baseline_sha256=sha256(data.read_bytes()).hexdigest(),
             source_sha256=sha256((base/"Program.cs").read_bytes()).hexdigest(),
             shaft_budget_w=budget,density_kg_m3=rho,available_pa=model["points"][1]["pressure_pa"],
             preliminary=seed,variants=variants,selected="swept",matched=check)
    return out


if __name__=="__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2,allow_nan=False))
