"""Cold-soak defrost trials. All heater rates are delivered at the front mixing point."""
from pathlib import Path
import os
import hashlib, json
from itertools import product
from defrost import AIR, HERE, SUPPLY, solve, save

ASSETS = Path(os.environ.get("TWIN_993_DOCUMENTS", HERE)).expanduser()
HANDBOOK=ASSETS/'P993-Manuel de Bord.pdf'
PET=ASSETS/'pet-993-en.pdf'
for source,expected in [(HANDBOOK,'830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032'),
                        (PET,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa')]:
    with source.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected
OUTDOOR=json.loads((HERE/'operation.json').read_text())['flow']['VA15']['central']['air_m3h']
assert 0<OUTDOOR<1750
# Screen fraction, total indoor flow and outside-origin flow. Factory fractions unknown.
MODES={'base':(.45,300,90),'split65':(.65,300,90),'screen':(.80,300,300),
       'focused':(.80,90,90),'assisted':(.80,300,300),'heater_only':(.80,300,300)}

def cold(load,mode,reserve,frost,dt=1,kw=3.,slow=False,cap_C=45.,record=False):
    run='idle' if load=='normal' else 'loaded_idle'
    amps,other=SUPPLY[run]
    share,flow,fresh=MODES[mode]
    retain=mode in ('assisted','heater_only')
    rear=18 if retain else 0
    spare=amps-other-12-rear-reserve
    assert spare>=0
    # No negative battery balance. If the pump would have no power, release its fan too.
    outdoor=12 if spare>12 and mode!='heater_only' else 0
    cop,pause=(1.8,180) if frost and outdoor else (2.4,0)
    pump=min(80,spare-outdoor,OUTDOOR*AIR*10/(14*(cop-1))) if outdoor else 0
    delay,ramp=(120,600) if slow else (60,300)
    extra_j=0.
    def supplement(t,supply_after_pump):
        nonlocal extra_j
        # shortcut: imposed cold-start ramp and 18 C outlet target until measured heater data are available.
        available=1000*kw*max(0,min(1,(t-delay)/ramp)) if retain else 0.
        delivered=min(available,max(0.,(18-supply_after_pump)*flow*AIR))
        extra_j+=delivered*dt
        return delivered
    row,trace=solve('severe',run,mode,dt=dt,flow=flow,share=share,fresh_rate=fresh,cop=cop,
                    interruption=pause,pump_limit=pump,record=record,supplement=supplement,vent_cap=cap_C)
    assert row['pump_ceiling_A']==pump and spare-pump-outdoor>=-1e-9
    used=other+12+rear+outdoor+pump
    row.update(reserve_A=reserve,rear_A=rear,outdoor_A=outdoor,indoor_A=12,total_limit_A=used,
               margin_A=amps-used,frost_test=frost,coil_flow_m3h=OUTDOOR if outdoor else 0,
               plateau_W=kw*1000 if retain else 0,delay_s=delay if retain else 0,ramp_s=ramp if retain else 0,
               mean_supplement_W=round(extra_j/3600,2),target_met=bool(row['both_s'] and row['both_s']<=1200))
    row['pump_heat_ceiling_W']=row.pop('available_heat_W')
    return row,trace

def electric_targets():
    # The driving supply is only a high ceiling for this inverse calculation.
    out=[]
    for flow,frost,cap in product((90,120,150,180,240,300),(False,True),(25,45)):
        cop,pause=(1.8,180) if frost else (2.4,0)
        def passes(amps,dt=1):
            r,_=solve('severe','driving','electric_target',share=.8,pump_limit=amps,cop=cop,
                      interruption=pause,vent_cap=cap,flow=flow,fresh_rate=flow,dt=dt)
            return r['both_s'] is not None and r['both_s']<=1200
        lo,hi=0,int(min(80,OUTDOOR*AIR*10/(14*(cop-1))))+1
        upper=hi
        while hi-lo>1:
            mid=(lo+hi)//2
            if passes(mid):hi=mid
            else:lo=mid
        need=hi if hi<upper else None
        assert not passes(lo,.5) and (need is None or passes(need,.5))
        out.append(dict(flow_m3h=flow,share=.8,cop=cop,pause_s=pause,vent_cap_C=cap,
                        min_pump_A=need,normal_output_A=59+need if need else None,
                        heavy_output_A=84+need if need else None))
    save('winter_electric.csv',out)

def main():
    electric_targets()
    cases=[]
    traces=[]
    limits=[]
    summary={'normal':{},'loaded':{},'verified':False,'measured_heater_W':None,'measured_rear_A':None}
    for load,reserve,frost,mode in product(('normal','loaded'),(0,10),(False,True),MODES):
        basic=not reserve and not frost
        row,trace=cold(load,mode,reserve,frost,record=basic)
        traces.extend(trace)
        fine,_=cold(load,mode,reserve,frost,dt=.5)
        for field in ('melt_s','dry_s','both_s'):
            assert (row[field] is None)==(fine[field] is None)
            if row[field]:assert abs(row[field]-fine[field])<=2
        assert abs(row['ice_g_m2_60min']-fine['ice_g_m2_60min'])<.25
        cases.append(row)
        if basic:
            summary[load][mode]={k:row[k] for k in ('both_s','ice_g_m2_60min','target_met','pump_ceiling_A',
                'rear_A','total_limit_A','plateau_W','supply_m3h','glass_share','fresh_m3h','delay_s','ramp_s')}
        if row['rear_A']:
            for slow in (False,True):
                # Whole 10 W steps. A plateau above 3.02 kW can still help early in a slow ramp.
                def test(n):
                    return cold(load,mode,reserve,frost,kw=n/100,slow=slow)[0]
                lo,hi=-1,601
                while hi-lo>1:
                    mid=(lo+hi)//2
                    if test(mid)['target_met']:hi=mid
                    else:lo=mid
                if lo>=0:assert not test(lo)['target_met']
                if hi<=600:assert test(hi)['target_met']
                candidate=test(300)
                limits.append(dict(operation=row['operation'],mode=mode,reserve_A=reserve,frost_test=frost,
                    pump_ceiling_A=row['pump_ceiling_A'],delay_s=candidate['delay_s'],ramp_s=candidate['ramp_s'],
                    clear_s_at_3kW=candidate['both_s'],min_plateau_W_20min=hi*10 if hi<=600 else None))
    for load in ('normal','loaded'):
        cases.append(cold(load,'focused',0,False,cap_C=25.)[0])
        assert summary[load]['base']['both_s'] is None
        assert summary[load]['heater_only']['target_met']
    assert len(cases)==50 and len(limits)==32 and len(traces)==720
    print(len(cases),'runs, 48 half-step checks,',len(limits),'thresholds. Max energy and water residuals',
          max(abs(r['heat_residual_J']) for r in cases),max(abs(r['water_residual_kg']) for r in cases))
    save('winter_cases.csv',cases)
    save('winter_trace.csv',traces)
    save('winter_targets.csv',limits)
    (HERE/'winter.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
