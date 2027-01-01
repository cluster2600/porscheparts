"""Inverse study of uniform windscreen heating. No product rating or installation inferred."""
from itertools import product
from defrost import HERE, SUPPLY, solve, save
import json

# Outside air only. The two low blower scenarios are sensitivity checks.
SETTINGS={'standard':(90,.8,12,14,.85),'ideal':(90,.8,12,14,1.),
          'lower_flow':(60,.8,6,14,.85),'side_priority':(90,.3,12,14,.85),
          'wind':(90,.8,12,30,.85)}

def test(mode,amps,dt=1.,run='idle'):
    flow,share,fan,h,frac=SETTINGS[mode]
    row,_=solve('severe',run,mode,dt=dt,share=share,flow=flow,fresh_rate=flow,pump_limit=0.,
                outside_h=h,glass_W=14*amps*frac)
    return row

def meets(r):
    return bool(r['both_s'] and r['both_s']<=1200)

def main():
    rows=[]
    limits=[]
    summary={'product_A':None,'verified':False,'nominal_V':14,'deposited_fraction':.85}
    for mode,(flow,share,fan,h,frac) in SETTINGS.items():
        lo,hi=0,100
        assert meets(test(mode,hi))
        while hi-lo>1:
            mid=(hi+lo)//2
            if meets(test(mode,mid)):hi=mid
            else:lo=mid
        for dt in (1.,.5):
            assert not meets(test(mode,lo,dt)) and meets(test(mode,hi,dt))
        limits.append(dict(case=mode,flow_m3h=flow,screen_share=share,indoor_A=fan,
            external_W_m2K=h,delivered_fraction=frac,glass_min_A=hi,net_heat_W=round(14*hi*frac,1),
            normal_source_A=35+fan+hi,heavy_source_A=60+fan+hi))
        if mode=='standard':summary.update(limits[-1])
        for run,reserve in product(('idle','loaded_idle'),(0,10)):
            source,other=SUPPLY[run]
            available=source-other-fan-reserve
            # Test both spending the entire budget and capping power at the 20-minute requirement.
            for label,current in [('at_budget',available),('capped',min(hi,available))]:
                r=test(mode,current,1.,run)
                fine=test(mode,current,.5,run)
                assert other+current+fan+reserve<=source and current>0 and r['pump_ceiling_A']==0
                for k in ('melt_s','dry_s','both_s'):
                    assert (r[k] is None)==(fine[k] is None)
                    if r[k]:assert abs(r[k]-fine[k])<=2
                assert abs(r['ice_g_m2_60min']-fine['ice_g_m2_60min'])<.25
                row=dict(case=mode,control=label,run=run,reserve_A=reserve,vehicle_A=other,
                    front_fan_A=fan,glass_A=current,total_A=other+fan+current,source_A=source,
                    net_heat_W=round(current*14*frac,1),met=meets(r),**{k:r[k] for k in (
                    'both_s','dry_s','melt_s','ice_g_m2_20min','ice_g_m2_60min','inner_margin_K_60min',
                    'cabin_C_60min','heat_residual_J','water_residual_kg')})
                rows.append(row)
                if mode=='standard' and label=='capped':summary[run+'_reserve'+str(reserve)]=row
    assert len(rows)==40 and summary['glass_min_A']==39
    assert summary['idle_reserve10']['met'] and not summary['loaded_idle_reserve0']['met']
    save('glass_cases.csv',rows)
    save('glass_targets.csv',limits)
    (HERE/'glass.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(len(rows),'direct glass cases and half-step checks,',len(limits),'thresholds')
if __name__=='__main__':main()
