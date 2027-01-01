"""Load and energy requirements for two 993 configurations. No tuning or capacity inference."""
import csv
import hashlib
import json
import math
import os
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PROFILE=ROOT/'993-turbo-20261226/job/profile.json'
CAL=ROOT/'993-turbo-calibration-20261229/rpm.csv'
AWD=ROOT/'993-turbo-awd-20261227'
PET=Path(os.environ['TWIN_993_PET'])
BOOK=Path(os.environ['TWIN_993_DOCUMENTS']) / 'P993-Manuel de Bord.pdf'
PINS={
    PROFILE:'f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0',
    CAL:'1f190589a257be96e1fa6bae515356b0552592e2cbfdcd9e3e5d95a1191e47c5',
    AWD/'evidence.json':'472d211b9baf27c8962d2ccc67c8f3d5eff5bacd439b3aa071a9ae9916fe2ee4',
    AWD/'shaft-speeds.csv':'8925b50bceb4706e79370bcedef1723a4ed1d8fca9c84752d1052988f46ac465',
    BOOK:'830c01f09918d82d3907d9a7a5c849a7bf014446fd70cfb1bf2328895103c032',
    PET:'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa'}
HP_KW=.7456998715822702
PS_KW=.73549875
TARGET_HP=650
TARGET_KW=TARGET_HP*HP_KW
RATED=6720  # Reference engine only
def read(path):
    with path.open(newline='') as file:return list(csv.DictReader(file))
def save(name,rows):
    with (HERE/f'performance_{name}.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=rows[0])
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
def torque(kw,rpm):return kw*30000/(math.pi*rpm)
def volume(bore,stroke):return 6*math.pi*bore**2*stroke/4000
def bmep(nm,cc):return 40*math.pi*nm/cc

def run():
    for path,digest in PINS.items():
        with path.open('rb') as source:assert hashlib.file_digest(source,'sha256').hexdigest()==digest,path
    donor=json.loads(PROFILE.read_text())
    motor=donor['engine']
    trans=donor['transmission']
    awd=json.loads((AWD/'evidence.json').read_text())
    assert awd['profile']==donor['id'] and awd['reference']==trans
    assert trans['rear_final']==awd['front_final_candidate']==[31,9]
    gearing=[a/b for a,b in trans['teeth_forward']]
    assert [round(r,2) for r in gearing]==trans['printed_ratios']
    final=31/9
    replay=read(AWD/'shaft-speeds.csv')
    for row in replay:
        pinion=float(row['wheel_rpm'])*final
        if row['gear']=='0':
            assert row['engine_rpm']==''
        else:
            assert math.isclose(pinion,float(row['engine_rpm'])/gearing[int(row['gear'])-1],abs_tol=.0001)
        assert math.isclose(pinion,float(row['rear_pinion_rpm']),abs_tol=.0001)
        assert math.isclose(pinion,float(row['front_pinion_equal_roll_rpm']),abs_tol=.0001)
    stock_rows=read(CAL)
    ref={int(float(r['rpm'])):r for r in stock_rows if r['case']=='central'}
    assert float(ref[motor['torque_rpm']]['brake_Nm'])==motor['torque_Nm']==540
    assert float(ref[motor['power_rpm']]['brake_kW'])==motor['power_kW']==300
    assert round(motor['power_kW']/PS_KW)==408
    mass=donor['mass_kg']['DIN']
    target_mass=mass-213.2
    assert mass==1500 and target_mass==1286.8
    power_hp=motor['power_kW']/HP_KW
    standard=dict(mass_kg=mass,displacement_cc=motor['nominal_cc'],power_kW=motor['power_kW'],
                  power_hp=power_hp,power_PS=408,hp_per_t=1000*power_hp/mass,max_rpm=RATED,
                  basis='European 993 Turbo documentary reference, DIN, no individual donor',
                  **{k:motor[k] for k in ('torque_Nm','torque_rpm','power_rpm','bore_mm','stroke_mm','compression_ratio')})
    sleeper=dict(mass_kg=target_mass,displacement_cc=4000,power_kW=TARGET_KW,power_hp=TARGET_HP,
                 power_PS=TARGET_KW/PS_KW,hp_per_t=1000*TARGET_HP/target_mass,
                 basis='Planning target only, mechanical hp at crank, matching DIN mass definition assumed',
                 torque_Nm=None,power_rpm=None,torque_rpm=None,max_rpm=None,bore_mm=None,stroke_mm=None,
                 compression_ratio=None,verified_mass_kg=None,verified_power_kW=None,
                 demonstrator_bore_mm=103,demonstrator_stroke_mm=80,demonstrator_cc=volume(103,80),
                 torque_required_Nm_at_6500=torque(TARGET_KW,6500))
    geometry=[]
    for label,b,s in [('M64/60',100,76.4),('demonstrator',103,80),('longer_stroke',102.75,80.4),
                      ('original_stroke',105.41,76.4)]:
        geometry.append(dict(case=label,bore_mm=b,stroke_mm=s,cc=volume(b,s),
                        crank_radius_delta_mm=(s-76.4)/2,piston_speed_6500_m_s=2*s*6500/60000,
                        bore_radius_delta_mm=(b-100)/2,verified_case_fit=None))
    assert abs(geometry[1]['cc']-4000)<1
    save('geometry',geometry)
    points=[]; drive=[]
    # Each target speed defines an independent possible rating point, never a constant-power curve.
    for case,rpm in [('standard',4500),('standard',5750)]+[('sleeper',n) for n in (5750,6000,6250,6500,6720)]:
        gt=case=='sleeper'
        kw=TARGET_KW if gt else float(ref[rpm]['brake_kW'])
        nm=torque(kw,rpm)
        assert gt or abs(nm-float(ref[rpm]['brake_Nm']))<1e-5
        points.append(dict(case=case,rpm=rpm,required_Nm=nm,crank_kW=kw,nominal_BMEP_bar=bmep(nm,4000 if gt else 3600),
                           pct_vs_stock_peak_Nm=(nm/540-1)*100,peak_torque_verified_Nm=None))
        for gear,ratio in enumerate(gearing,1):
            pinion=nm*ratio
            for share in (.05,.20,.40):
                front=pinion*share
                rear=pinion-front
                wheel=(front+rear)*final
                axle_speed=rpm/ratio/final
                assert math.isclose(wheel*axle_speed*math.pi/30000,kw)
                drive.append(dict(case=case,rpm=rpm,gear=gear,ratio=ratio,engine_Nm=nm,
                    gearbox_out_Nm=pinion,front_fraction=share,front_tube_Nm=front,rear_pinion_Nm=rear,
                    front_axle_Nm=front*final,rear_axle_Nm=rear*final,wheel_rpm_equal_roll=axle_speed,
                    gear_capacity_Nm=None,coupling_capacity_Nm=None))
    save('points',points)
    save('awd',drive)
    heat=[]
    for row in stock_rows:
        if float(row['rpm'])!=5750:continue
        fuel=float(row['fuel_kW'])
        eta=300/fuel
        scaled=TARGET_KW/eta
        assert abs(fuel-300-sum(float(row[k]) for k in ('oil_kW','cooler_kW','other_heat_kW')))<1e-4
        heat.append(dict(case=row['case'],assumed_efficiency=eta,reference_fuel_kW=fuel,
                    reference_nonbrake_kW=fuel-300,target_fuel_kW=scaled,target_nonbrake_kW=scaled-TARGET_KW,
                    increase_kW=(scaled-TARGET_KW)-(fuel-300),target_oil_kW=None,target_charge_cooling_kW=None))
    assert len(heat)==3
    save('heat',heat)
    masses=[]; braking=[]
    for m in (mass,1450,1400,1350,1300,target_mass):
        masses.append(dict(mass_kg=m,reduction_kg=mass-m,hp_per_t_at_650=TARGET_HP*1000/m,
                           hp_required_for_460_per_t=m*.46,stop_200_to_80_kJ=.5*m*(200**2-80**2)/3.6**2/1000))
        for v1,v2 in ((100,0),(200,80),(250,80)):
            energy=.5*m*(v1**2-v2**2)/3.6**2/1000
            for split in (.60,.70,.75):
                front=energy*split/2
                rear=energy*(1-split)/2
                assert math.isclose(2*(front+rear),energy)
                braking.append(dict(mass_kg=m,from_kmh=v1,to_kmh=v2,front_fraction=split,kinetic_kJ=energy,
                                    per_front_corner_kJ=front,per_rear_corner_kJ=rear,rotor_temperature_C=None))
    save('mass',masses)
    save('brakes',braking)
    summary=dict(standard=standard,sleeper=sleeper,
         ratios=gearing,final_drive=final,transmission=trans['type'],gearbox_rating_Nm=None,
         target_rating_points=points[2:],mass_cases=masses,thermal_cases=heat,
         hp_per_t_change_percent=100*(sleeper['hp_per_t']/standard['hp_per_t']-1),
         maximum_hp_at_reference_peak_torque_and_speed_limit=540*RATED*math.pi/30000/HP_KW,
         replay_rows_crosschecked=len(replay),source_sha256={p.name:d for p,d in PINS.items()})
    (HERE/'performance.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
    print(len(replay),'replay points,',len(drive),'drive,',len(braking),'brake cases')
if __name__=='__main__':run()
