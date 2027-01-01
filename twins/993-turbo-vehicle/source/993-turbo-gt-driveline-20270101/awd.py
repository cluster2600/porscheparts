"""Independent load cases for a European MY96-onward Turbo reference."""
import csv, hashlib, json, math, re, subprocess
from performance import AWD, ROOT, HERE, PINS, TARGET_KW, read, PET, BOOK

SACHS = BOOK.with_name('sachs-performance-en.pdf')
CORNERS = ROOT/'993-turbo-damper-20261229/corners.csv'
MANUAL = ROOT/'993-turbo-estimates-20261229/review/workshop-II.pdf'
pins = {p:v for p,v in PINS.items() if p in (PET,BOOK,AWD/'evidence.json',AWD/'shaft-speeds.csv')}
pins.update({SACHS:'8e8e6594e0204a65e93f5a46be9662ddde163f0b48acaa7773ad2693a69d5774',
             CORNERS:'5c86260d5c128cb08492ae2216c30748dcc7622aee50708c46fe4b971bc5d01d',
             MANUAL:'0b92f9e21a122f3c7acf7245226528ece531ad2b42099e415d1a030a7c65ad04'})
for p,d in pins.items():
    with p.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==d,p

def page(pdf,n):
    s=str(n)
    return subprocess.check_output(['pdftotext','-layout','-f',s,'-l',s,str(pdf),'-'],text=True)

def save(name,rows):
    with (HERE/('awd_'+name+'.csv')).open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in r.items()})

pages={10:'G64.51',46:'996 114 012 50',151:'964 116 028 53',155:'964 421 012 24',
       160:'964 300 020 51',174:'964 302 911 74',188:'950 332 083 03',191:'964 339 021 01',
       193:'964 349 010 22',234:'993 349 038 03',276:'993 332 024 12'}
for n,num in pages.items():assert num in page(PET,n),(n,num)
assert '22/40 %' in page(PET,188)
assert all(k in page(SACHS,274) for k in ('3.6 Turbo 4','883082 999764','881864 001098','881864 999944'))
sachs=re.search(r'883082 999764\s+(\d+)\s+659\s+(\d+)',page(SACHS,7))
assert sachs and sachs.groups()==('890','1300')
assert '540 Nm' in page(BOOK,124)
pet=page(PET,174)
ratios=[int(a)/int(b) for a,b in re.findall(r'Z\s*=\s*(\d+)\s*:\s*(\d+)',pet)]
ref=json.loads((AWD/'evidence.json').read_text())['reference']
assert ref['type']=='G64.51'
assert len(ratios)==6 and ratios==[a/b for a,b in ref['teeth_forward']]
assert [round(x,2) for x in ratios]==ref['printed_ratios']
book=page(BOOK,125)
assert [float(line.split()[-2].replace(',','.')) for line in book.splitlines()
        if re.match(r'^[1-6].*vitesse',line)]==ref['printed_ratios']
assert '31 : 9' in pet and '31 : 9' in page(PET,193)
final=31/9
request=712
peak=890
assert peak==request*1.25
listing=int(sachs[2])
assert all(x in page(SACHS,274) for x in ('rigid sintered plate','rigid clutch plate with organic facings','240 23'))
assert all(x in page(PET,151) for x in ('964 116 014 90','964 116 014 62','964 116 014 63'))
out=request*ratios[0]
front_fractions=(0,.05,.20,.40)
loads=[]
for base in (540,request):
    for factor in (1,1.25,1.5):
        drive=base*factor
        for gear,ratio in enumerate(ratios,1):
            output=drive*ratio
            for share in front_fractions:
                vc=output*share
                front,rear=vc*final,(output-vc)*final
                assert math.isclose((front+rear)/(ratio*final),drive)
                loads.append(dict(base_Nm=base,scenario_factor=factor,clutch_demand_Nm=drive,
                    gear=gear,gearbox_out_Nm=output,front_fraction=share,coupling_and_tube_Nm=vc,
                    rear_pinion_Nm=output-vc,front_axle_Nm=front,rear_axle_Nm=rear,
                    front_equal_shaft_Nm=front/2,rear_equal_shaft_Nm=rear/2,
                    rear_heavy_61pct_Nm=.61*rear,rear_heavy_75pct_Nm=.75*rear,front_heavy_75pct_Nm=.75*front,
                    listing_minus_demand_Nm=listing-drive,previous_790_minus_demand_Nm=790-drive,
                    verified_input_capacity_Nm=None))
assert len(loads)==144
save('loads',loads)
gears=read(HERE/'gears.csv')
trial=[(int(r['driven_teeth']),int(r['driver_teeth'])) for r in gears
       if r['configuration']=='Guard_1_to_4_concept' and int(r['crank_Nm'])==request]
assert trial==[(42,12),(37,18),(31,20),(30,25),(36,37),(30,40)]
compare=[]
for r in gears:
    gear=int(r['gear'])
    torque=int(r['crank_Nm'])
    ratio=int(r['driven_teeth'])/int(r['driver_teeth'])
    if r['configuration']=='G64.51':assert ratio==ratios[gear-1]
    else:
        assert r['configuration']=='Guard_1_to_4_concept'
        assert ratio==trial[gear-1][0]/trial[gear-1][1]
    assert torque in (request,peak) and not r['verified_input_capacity_Nm']
    outT=torque*ratio
    for field,num in [('gearbox_out_Nm',outT),('combined_ring_Nm',outT*final),
                      ('rear_pinion_at_0pct_front_Nm',outT),('rear_ring_at_0pct_front_Nm',outT*final),
                      ('front_pinion_at_40pct_front_Nm',outT*.4),('front_ring_at_40pct_front_Nm',outT*.4*final)]:
        assert math.isclose(num,float(r[field]),abs_tol=1e-6)
    for share in front_fractions:
        a,b=outT*share,outT*(1-share)
        assert math.isclose(a+b,outT)
        compare.append(dict(configuration=r['configuration'],gear=gear,input_Nm=torque,
             front_fraction=share,gearbox_out_Nm=outT,coupling_Nm=a,rear_pinion_Nm=b,
             front_ring_Nm=a*final,rear_ring_Nm=b*final,front_equal_Nm=a*final/2,
             rear_equal_Nm=b*final/2,rear_61pct_Nm=b*final*.61,rear_75pct_Nm=b*final*.75,
             front_75pct_Nm=a*final*.75,verified_limit_Nm=None))
assert len({(x['configuration'],x['gear'],x['input_Nm'],x['front_fraction']) for x in compare})==96
save('comparison',compare)

# Same reference speed/time grid, no attempt to predict GT acceleration or slip.
# Energy balance includes dissipation in the coupling at assumed differential speed.
replay=read(AWD/'shaft-speeds.csv')
duty=[]
for limit,kw_limit in [(540,300),(request,TARGET_KW),(peak,TARGET_KW)]:
    for f in front_fractions:
        seconds=work=loss=peak_heat=0
        prev=None
        for r in replay:
            gear=int(r['gear'])
            if not gear:
                prev=None
                continue
            rpm=float(r['engine_rpm'])
            speed=float(r['rear_pinion_rpm'])
            delta=float(r['delta_if_front_roll_plus_1pct_rpm'])
            assert math.isclose(speed*ratios[gear-1],rpm,abs_tol=1e-6)
            assert math.isclose(delta,speed-speed/1.01,abs_tol=1e-6)
            kw=min(kw_limit,rpm*math.pi*limit/30000)
            shaft=kw*30000/(math.pi*speed)
            heat=shaft*f*delta*math.pi/30000
            delivered=shaft*((1-f)*speed+f*(speed-delta))*math.pi/30000
            assert math.isclose(delivered+heat,kw)
            now=float(r['t_s'])
            if prev and prev[0]==gear:
                dt=now-prev[1]
                assert dt>0
                seconds+=dt
                work+=dt*(kw+prev[2])/2
                loss+=dt*(heat+prev[3])/2
            peak_heat=max(peak_heat,heat)
            prev=gear,now,kw,heat
        assert math.isclose(loss,work*f/101,abs_tol=1e-6)
        duty.append(dict(torque_ceiling_Nm=limit,power_ceiling_kW=kw_limit,front_fraction=f,
                         assumed_front_roll_extra_pct=1,engaged_s=seconds,work_kJ=work,
                         slip_heat_kJ=loss,peak_slip_kW=peak_heat,verified_thermal_limit_kJ=None))
assert len(replay)==445 and sum(int(r['gear'])>0 for r in replay)==400
assert len(duty)==12
save('duty',duty)
# One pulse at each gear entry. Split time steps at pulse end and power crossover.
# Use linear interpolation of the reference engine speeds within each engaged interval.
pulses=[]
for pulse in (0,.25,1):
    for g,ratio in enumerate(ratios,1):
        segment=[(float(r['t_s']),float(r['engine_rpm'])) for r in replay if int(r['gear'])==g]
        if not segment:continue
        end=segment[0][0]+pulse
        energy=boost=impulse=top=0
        for (t0,n0),(t1,n1) in zip(segment,segment[1:]):
            cuts=[t0,t1]
            if t0<end<t1:cuts.append(end)
            for T in (request,peak):
                knee=30000*TARGET_KW/(math.pi*T)
                if n0<knee<n1:cuts.append(t0+(t1-t0)*(knee-n0)/(n1-n0))
            cuts.sort()
            for a,b in zip(cuts,cuts[1:]):
                rpm=n0+((a+b)/2-t0)*(n1-n0)/(t1-t0)
                torque=min(peak if a<end else request,30000*TARGET_KW/(math.pi*rpm))
                dt=b-a
                kw=torque*rpm*math.pi/30000
                assert kw<=TARGET_KW+1e-8 and torque<=peak
                energy+=kw*dt
                impulse+=torque*dt
                if torque>request:boost+=dt
                top=max(top,torque)
        pulses.append(dict(gear=g,pulse_request_s=pulse,engaged_s=segment[-1][0]-segment[0][0],
            above_712_s=boost,highest_midpoint_Nm=top,torque_integral_Nms=impulse,
            input_work_kJ=energy,vc_heat_at_40pct_and_1pct_roll_kJ=energy*.4/101))
        assert boost<=pulse+1e-8
assert len(pulses)==3*len({int(r['gear']) for r in replay if int(r['gear'])})
save('pulse',pulses)
# Friction work when transmitted torque is held constant through a linear slip ramp to zero.
launch=[]
for torque in (request,peak):
    for rpm in (1000,2000):
        for dt in (.25,.5,1):
            W=torque*rpm*math.pi/30000*dt/2
            launch.append(dict(transmitted_Nm=torque,entry_slip_rpm=rpm,engagement_s=dt,work_kJ=W,
                               verified_hot_work_limit_kJ=None))
assert len(launch)==12 and math.isclose(launch[-1]['work_kJ'],89*math.pi/3)
save('clutch',launch)

# Fixed crank speed, start at rest and synchronize with no wheel slip. Only
# translational inertia is reflected, so compare ratios, not thermal limits.
mass=json.loads((HERE/'performance.json').read_text())['sleeper']['mass_kg']
assert mass==1286.8
starts=[]
for rpm in (1000,2000):
    for config,g in [('G64.51',ratios[0]),('Guard_1_to_4_concept',trial[0][0]/trial[0][1])]:
        speed=rpm*1.94/(60*g*final)
        work=mass*speed**2/2000
        starts.append(dict(configuration=config,crank_rpm=rpm,mass_kg=mass,rollout_m=1.94,
                           synchronized_kmh=speed*3.6,clutch_work_kJ=work,verified_limit_kJ=None))
assert math.isclose(starts[-1]['clutch_work_kJ']/starts[-2]['clutch_work_kJ'],(12/11)**2)
save('launch_ratio',starts)

# Compare geometry for all four corners at the same assumed lateral split.
poses=read(CORNERS)
cv=[]
for corner in ('front_L','front_R','rear_L','rear_R'):
    rows=[r for r in poses if r['corner']==corner]
    for band in ('extended','centred'):
        selected=[r for r in rows if band=='extended' or r['inside_centred_stroke']=='1']
        for station in ('','low_','high_'):
            plunge=[float(r[station+'plunge_mm']) for r in selected]
            pose=max(selected,key=lambda r: float(r[station+'outer_cv_deg']))
            cv.append(dict(corner=corner,sweep=band,station=station[:-1] or 'nominal',points=len(selected),
                    inner_peak_deg=max(float(r[station+'inner_cv_deg']) for r in selected),
                    outer_peak_deg=float(pose[station+'outer_cv_deg']),outer_peak_travel_mm=pose['travel_mm'],
                    outer_peak_rack_mm=pose['rack_mm'],min_span_change_mm=min(plunge),
                    max_span_change_mm=max(plunge),span_range_mm=max(plunge)-min(plunge),
                    verified_torque_at_angle_Nm=None,verified_plunge_mm=None))
assert sum(row['points'] for row in cv if row['station']=='nominal' and row['sweep']=='extended')==len(poses)==10044
save('cv',cv)

# Workshop example at 3 mph. Ignore drag for equivalent coupling torque only.
radius=1.94/(2*math.pi)
equiv=[force*radius/final for force in (580,1180)]
result=dict(input_Nm=request,reference_peak_Nm=540,capacity_verified=False,verified_capacity_Nm=None,
    first_output_Nm=out,first_combined_axle_Nm=out*final,peak_first_output_Nm=peak*ratios[0],
    peak_first_combined_axle_Nm=peak*ratios[0]*final,
    candidate_kit='SACHS 999764.999944G',candidate_vendor_Nm=listing,
    prior_sprung_clutch_vendor_Nm=790,
    prior_sprung_clutch_candidate='FVD11610311',load_cases=len(loads),duty_cases=len(duty),cv_poses=len(poses),
    first_equal_rear_each_at_5pct_front_Nm=.95*out*final/2,
    first_equal_front_each_at_40pct_front_Nm=.40*out*final/2,
    first_coupling_at_40pct_front_Nm=.4*out,service_example_equivalent_Nm=equiv,
    original_flywheel_organic_listing_Nm=int(sachs[1]),original_flywheel_sintered_listing_Nm=int(sachs[2]),
    peak_Nm=peak,peak_duration_s=None,peak_frequency_Hz=None,peak_max_rpm_at_target_power=30000*TARGET_KW/(math.pi*peak),donor_parts_identified=False,
    status='Demand calculation only. Exact AWD capacity and physical fit unverified.',
    source_sha256={p.name:v for p,v in pins.items()})
(HERE/'awd.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(len(loads),'load cases,',len(duty),'duty cases,',len(poses),'corner poses. Capacity unverified.')
