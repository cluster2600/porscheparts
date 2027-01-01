"""Stationary fan and DC power bounds after hypothetical openings. No ram air or battery assist."""
from ducts import OUT, scan, table, build, objects, np, json
from scipy.optimize import brentq
from itertools import product
from performance import trial, AIR, SOURCES
import defrost

COP=2.4
PEAK=80
V=14
AUX={'VA11':20,'VA15':24}
TARGET=V*PEAK*(COP+1)/(AIR*15)
CASES={'low':(.35,.6,25),'central':(.9,1.2,60),'high':(1.6,2.,110)}
# Ascending airflow, static Pa, and test current. VA15 blowing version, at 13 V.
CURVES={
    'VA11':([0,120,280,380,480,780,1020,1150,1250,1360],[250,200,175,150,125,100,75,50,25,0],
            [9,8.7,9,8.7,8.7,8.9,9.2,9.1,8.9,8.7]),
    'VA15':([0,210,300,540,810,1120,1380,1560,1750],np.arange(40,-1,-5)*9.80665,
            [14.4,13.2,12.8,12.4,11.9,11.7,11,10.4,9.6])}
def airflow():
    assert scan.sha(OUT/'FanCurve.pdf')=='91ad7018f2be50af683407fa20ff0d0ba1d91138400b718e8c862a6c061ea157'
    speed_pressure={}
    sections=[]
    friction=0.
    for key,(_,_,rings) in build(objects()['Exterior/body']).items():
        r=rings*.001
        ctr=r.mean(1)
        t=np.gradient(ctr,axis=0)
        area_vector=.5*np.cross(r,np.roll(r,-1,axis=1)).sum(1)
        # shortcut: projected sections along a central streamline, replace with core data and flow test before sizing.
        area=-(area_vector*t).sum(1)/np.linalg.norm(t,axis=1)
        assert np.all(area>0)
        dh=4*area/np.linalg.norm(np.diff(r,axis=1,append=r[:,:1]),axis=2).sum(1)
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ctr,axis=0),axis=1))]
        dp=.6*(TARGET/3600/area)**2
        # The throat is projected vertically onto the panel. Its area can be smaller.
        port_area=abs(area_vector[0 if key=='Supply' else -1,2])
        throat=.6*(TARGET/3600/port_area)**2
        speed_pressure[key]=max(dp.max(),throat)
        friction+=np.trapezoid(.025*dp/dh,s)
        perimeter=np.linalg.norm(np.diff(r[0 if key=='Supply' else -1],axis=0,append=r[0 if key=='Supply' else -1,:1]),axis=1).sum()
        span=next(float(rec['max_span_mm']) for rec in scan.read(OUT/'ports.csv') if rec['path']==key)
        friction+=.025*span*.001*throat*perimeter/(4*port_area)
        if key=='Discharge':exit_head=throat
        for i in range(len(area)):
            sections.append(dict(path=key,station=i,length_mm=round(s[i]*1000,2),
                                 projected_cm2=round(area[i]*1e4,2),hydraulic_mm=round(dh[i]*1000,2),
                                 velocity_at_target_ms=round(TARGET/3600/area[i],3)))
    table('sections.csv',sections)
    assert scan.sha(OUT/'VA15.pdf')=='d4fe0dbe58794cb215aa1c6502e766bced992fd6f22f7a1cdf25db89bd59738f'
    rows={key:{} for key in CURVES}
    for key,label in product(CURVES,CASES):
        ki,ko,core=CASES[label]
        speed,head,current=CURVES[key]
        def fan(q):return np.interp(q,speed,head)
        drop=core+friction+exit_head+ki*speed_pressure['Supply']+ko*speed_pressure['Discharge']
        q=brentq(lambda flow:fan(flow)-drop*(flow/TARGET)**2,0,speed[-1])
        assert abs(fan(q)-drop*(q/TARGET)**2)<1e-6
        rows[key][label]=dict(inlet_K=ki,outlet_K=ko,coil_at_target_Pa=core,
            friction_at_target_Pa=round(friction,2),exit_at_target_Pa=round(exit_head,2),
            total_at_target_Pa=round(drop,2),fan_at_target_Pa=round(fan(TARGET),2),
            air_m3h=round(q,2),pressure_Pa=round(fan(q),2),fan_A=round(np.interp(q,speed,current),2),
            outdoor_rise_at_peak_K=round(TARGET*15/q,2),
            cooling_limit_W=round(AIR*q*15*COP/(COP+1),2),heating_limit_W=round(AIR*q*10*COP/(COP-1),2))
    for f in rows.values():assert f['low']['air_m3h']>f['central']['air_m3h']>f['high']['air_m3h']
    return rows

def run():
    flows=airflow()
    exchange=[]
    for loss,r in flows['VA15'].items():
        for recirc in (0,.05,.1,.2):
            fresh=r['air_m3h']*(1-recirc)
            exchange.append(dict(loss=loss,recirculated_fraction=recirc,ambient_m3h=round(fresh,2),
                peak_margin_m3h=round(fresh-TARGET,2),peak_rise_above_ambient_K=round(15*TARGET/fresh,2)))
    assert exchange[4]['peak_margin_m3h']>0 and exchange[5]['peak_margin_m3h']<0
    table('return_air.csv',exchange)
    rows=[]
    for key,power,base,reserve,label,mode in product(CURVES,sorted((*SOURCES,85,135,145,160,170)),(35,60),(0,10),CASES,('heat','cool')):
        available=power-base-AUX[key]-reserve
        motor=max(0,min(PEAK,available))
        ref=trial('GTS',mode,base=base,aux=AUX[key])
        outdoor=flows[key][label][mode+'ing_limit_W']
        delivered=min(ref['air_limit_W'],outdoor,V*motor*COP)
        assert 0<=delivered<=ref['full_thermal_W']+.01
        rows.append(dict(fan=key,output_A=power,base_A=base,aux_A=AUX[key],reserve_A=reserve,
            peak_total_A=ref['total_A'],bus_margin_at_peak_A=power-ref['total_A'],
            remaining_before_pump_A=available,pump_ceiling_A=motor,loss=label,mode=mode,
            design_load_W=ref['demand_W'],limited_capacity_W=round(delivered,2),
            thermal_margin_W=round(delivered-ref['demand_W'],2)))
    table('loads.csv',rows)
    winters=[]
    reference=json.loads((OUT/'defrost.json').read_text())
    cycles={'reference':(.45,COP,0),'screen':(.65,COP,0),'screen_frost':(.65,1.8,180)}
    for key,label,name,climate,delta,reserve,cycle in product(CURVES,CASES,defrost.SUPPLY,('design','severe'),(5,10),(0,10),cycles):
        amps,base=defrost.SUPPLY[name]
        share,cop,off=cycles[cycle]
        cap=AIR*flows[key][label]['air_m3h']*delta/((cop-1)*V)
        ceiling=min(PEAK,amps-base-AUX[key]-reserve,cap)
        row,_=defrost.solve(climate,name,label,pump_limit=ceiling,share=share,cop=cop,interruption=off)
        if cycle=='reference' and ceiling==min(PEAK,amps-base-20):
            assert row['both_s']==reference[str(row['outdoor_C'])][name]['reference']['both_s']
        winters.append(dict(fan=key,loss=label,drop_K=delta,reserve_A=reserve,cycle=cycle,aux_A=AUX[key],
            **{k:row[k] for k in ('outdoor_C','operation','source_A','other_A','pump_ceiling_A',
              'available_heat_W','both_s','ice_g_m2_60min','inner_margin_K_60min')}))
    table('coupled_defrost.csv',winters)
    central=[r for r in rows if r['output_A'] in (100,175) and not r['reserve_A'] and r['loss']=='central']
    assert [r['pump_ceiling_A'] for r in central]==[45,45,20,20,80,80,80,80,41,41,16,16,80,80,80,80]
    result=dict(nominal_V=V,summer_target_m3h=round(TARGET,2),flow=flows,selected=central,
                installed_airflow_m3h=None,hot_idle_A=None,defrost_verified=False)
    (OUT/'operation.json').write_text(json.dumps(result,indent=2,allow_nan=False)+chr(10))
    print(len(rows),'load cases,',len(winters),'coupled glass cases')
    for k in flows:print(k,flows[k]['central'])
if __name__=='__main__':run()
