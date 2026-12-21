"""Repeat the shaft-power intersection on three grids, then perturb the guided feed."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from compare import measure, match, budget, model, row, ports, study

here=Path(__file__).resolve().parent


def check(root,layout):
    cases=[]
    for h in (10,8,6):
        base=measure(root,"split",h)
        test=measure(root,"split",h,"matched")
        assert test["area_mm2"]==base["area_mm2"] and test["cells"]==base["cells"]
        assert test.get("guides")==base.get("guides") and ("guides" in test)==(layout=="swept")
        point=match(model,base,row,include_point=True)["point"]
        for k,v in (("flow","flow"),("rpm","rpm"),("available_pa","pressure_pa")):
            assert np.isclose(test[k],point[v])
        test["pressure_error_pct"]=100*(test["required_pa"]/test["available_pa"]-1)
        cases.append(test)
    a,b=cases[1:]
    shift=max(100*abs(a["mean_m3_s"][k]/b["mean_m3_s"][k]-1) for k in ports)
    dp=100*abs(a["required_pa"]/b["required_pa"]-1)
    stable=all(c["stable"] and abs(c["pressure_error_pct"])<1 for c in cases)
    return dict(cases=cases,max_port_change_pct=shift,pressure_change_pct=dp,
                screen_pass=bool(stable and shift<3 and dp<3))


def run(plain,swept):
    src=here/"results.json"
    guide=json.loads(src.read_text())
    prior=study/"flow/results.json"
    assert sha256(prior.read_bytes()).hexdigest()==guide["baseline_sha256"]
    reference=json.loads(prior.read_text())["layouts"]["split"]
    result=dict(shaft_w=budget,installed_verified=False,guide_sha256=sha256(src.read_bytes()).hexdigest(),
                plain=check(plain,"plain"),swept=check(swept,"swept"))
    for layout,ref in (("plain",reference["trials"]["matched"]),("swept",guide["matched"])):
        assert result[layout]["cases"][-1]["last_phi_sha256"]==ref["last_phi_sha256"]
    result["stresses"]={}
    for trial in ("swirl","bank"):
        c=measure(swept,"split",6,trial)
        assert c["guides"]==guide["matched"]["guides"]
        assert c["area_mm2"]==reference["trials"][trial]["area_mm2"]
        result["stresses"][trial]=c
    return result


if __name__=="__main__":
    plain,swept=map(Path,sys.argv[1:])
    print(json.dumps(run(plain,swept),indent=2,allow_nan=False))
