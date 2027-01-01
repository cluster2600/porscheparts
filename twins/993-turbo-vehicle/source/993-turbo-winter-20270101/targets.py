"""Whole-amp thresholds for a voluntary 20-minute comparison, no HVAC idle-up assumed."""
from ducts import OUT,json,table
from operate import AUX,AIR,V,PEAK
from defrost import solve
from itertools import product

rows=[]
flow=json.loads((OUT/'operation.json').read_text())['flow']['VA15']['central']['air_m3h']
for weather,share,frost,delta in product(('design','severe'),(.45,.65),(False,True),(5,10)):
    cop,off=(1.8,180) if frost else (2.4,0)
    # Use an unconstrained source so the pump ceiling is the independent variable.
    def passes(amps):
        r,_=solve(weather,'driving','threshold',share=share,pump_limit=amps,cop=cop,interruption=off)
        return r['both_s'] is not None and r['both_s']<=1200
    cap=min(PEAK,flow*AIR*delta/(V*(cop-1)))
    low,high=0,int(cap)+1
    while high-low>1:
        mid=(high+low)//2
        if passes(mid):high=mid
        else:low=mid
    minimum=high if high<=cap else None
    assert not low or not passes(low)
    assert minimum is None or passes(minimum)
    rows.append(dict(outside_C=-5 if weather=='design' else -12,screen_share=share,
        COP=cop,pause_s=off,air_drop_K=delta,outdoor_pump_cap_A=round(cap,2),
        min_whole_pump_A=minimum,required_35A_base_A=minimum+35+AUX['VA15'] if minimum else None,
        required_60A_base_A=minimum+60+AUX['VA15'] if minimum else None))
table('idle_targets.csv',rows)
