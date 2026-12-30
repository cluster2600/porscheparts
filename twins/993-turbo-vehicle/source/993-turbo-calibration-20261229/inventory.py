"""Index the prior register by display mesh. Plates are lookups, never fitment assignments."""
import csv
import json
from fnmatch import fnmatchcase
from pathlib import Path

import engine

# ID, PET plates, display group or mesh names, current interpretation
crosswalk="""CC-001|101-05 101-10|CaseL CaseR Saddles Fastening|Split crankcase and through bolts
CC-002|104-00|Pumps Pickup|Oil pumps and pickup · housings only
CC-003|101-05 101-10|PressureRelief* OilSafety*|Pressure and safety valve plugs
CC-004|103-05|ChainBoxes|Timing cases and lids
CS-001|102-00|crank|Crankshaft
CS-002|103-15|Intermediate|Intermediate shaft
CR-001|102-00|rod|Six connecting rods
CR-002|||Excluded · aftermarket Pauter alternative
PS-001|102-05|piston|Six pistons, pins and rings
CY-001|102-05|Barrels liner|Finned barrels and liner cutaways
HD-001|103-00|Heads|Six heads · ports represented by faces
VT-001|103-00|ValveI?|Intake valves · 993 105 409 02
VT-002|103-00|ValveE?|Exhaust valves · 993 105 419 52 · diameter proxy
VT-003|103-00|Spring*|Valve springs · schematic
VT-004|103-10 103-15|CamL CamR|Two camshafts and sprockets
VT-005|103-10 103-15|Follower*|Rockers and pivot axes
VT-006|103-07|Covers CamCoverSeals|Upper and lower covers
VT-007|103-10 103-15|Chains Guides Sprocket* Spokes*|Timing chains, rails and tensioners
IN-001|106-00 107-10|Runners Manifold IntakeTrumpet LowerCrossDuct UpperCouplers LowerCouplers RunnerCouplers|Intake trumpet and six runners
IN-002|107-15|Inlet|Throttle body · 993 110 026 54
IN-003|202-10|Headers Collectors Heating|Exhaust runners, collectors and heating
IN-004|202-15|Catalysts Silencers|Catalysts, mufflers and outlets
TR-001|202-16|CompressorL* TurbineL* CommonShaftL BearingHousingsL WastegatesL|Left K16
TR-002|202-16|CompressorR* TurbineR* CommonShaftR BearingHousingsR WastegatesR|Right K16
TR-003|202-16|Wastegates*|Two wastegate actuators
TR-004|202-16|TurbineGuards|Turbine guards · partial jackets
IC-001|107-45|Matrix Channels Endplates Tanks Centre|One cooler · 993 110 330 53 · two core proxies
IC-002|107-45|RisersL ClampsL|Left pressure hose and clamps
IC-003|107-45|RisersR ClampsR|Right pressure hose and clamps
IC-004|107-45|Guide|Cooler air guide · rim only
IC-005|107-45|CoolerMount|Cooler bridge and mounts
CL-001|105-00|CoolingBlades CoolingCentre|Cooling impeller · assumed 11 blades
CL-002|105-00|AccessoryLoops|Fan and generator belts · 760 and 753 mm
CL-003|105-00|PulleyHalves ShaftNuts|Pulley stack · belt centre assumptions
CL-004|105-00 902-05|Generator PulleyHalves|Alternator and pulley
CL-005|105-00 105-05|Duct|Fan ring and supports · partial duct
OL-001|104-01|Tank|Dry sump tank
OL-002|104-05|FrontCooler Radiator|Remote front oil cooler · displaced
FW-001|102-00|Flywheel|Dual mass flywheel · 996 114 012 50
FW-002|301-00||Excluded · Tiptronic drive plate
CT-001|301-00|PressureRing Diaphragm CoverFasteners|Clutch pressure plate and diaphragm
CT-002|301-00|DrivenDisc ClutchHub ReleaseBearing|Disc, hub and release bearing
MT-001|109-00|CarrierWeb CarrierLips CarrierBolts|Turbo carrier · 993 115 021 53
MT-002|109-00|SupportPlate SupportEnds|Engine bracket · 993 115 103 52
MT-003|109-00|Mount*|Engine mounts
FG-001|101-05 101-10|FastenersL FastenersR|24 cylinder studs · four per head
FG-002|102-05|CylinderBaseRings|Cylinder base rings · 102 × 2 mm
FG-003|102-05|HeadJointRings AirDeflectors|Head seals and six air guides
SN-001|107-20|Meter|Air meter · 993 606 124 01 through MY96
SN-002|107-45|ChargeSensor|Charge temperature sender · position assumed
SN-003|102-05 901-03|Knock* BridgeStuds PickupBolts|Knock sensors and bridges
SN-004|103-00|HeadNTC|Cylinder head temperature sensor
SN-005|202-15|LambdaProbes ProbeOutlets|Lambda probes · variant open
SN-006|901-01|Ignition|Six spark plugs
SN-007|107-20|BoostSender|Pressure sender · 993 606 103 00 or 01
AS-001|902-20|Wiring|Engine loom · schematic
AS-002|103-07 202-15 202-16|Shields TailShields|Cam, exhaust and outlet shields"""

def export(objects,pet):
    path=Path('../../twins/m64-engine-system/bom/m64-bom-v1.json')
    engine.checked(path,'960bdfc9b9f49e8e0551098931343ed0636fca7dd20536f834c7766f5ede2af7')
    register={p['bom_id_local']:p for p in json.loads(path.read_text())['parts']}
    plates={p['plate'] for p in pet}
    rows=[]
    for line in crosswalk.splitlines():
        key,lookup,patterns,label=line.split('|')
        part=register.pop('M64B-'+key)
        assert set(lookup.split())<=plates
        names=set()
        for pattern in patterns.split():
            matched=[m['name'] for m in objects if fnmatchcase(m['kind'],pattern) or fnmatchcase(m['name'],pattern)]
            assert matched,(key,pattern)
            names.update(matched)
        assert bool(names)==(key not in ('CR-002','FW-002'))
        rows.append(dict(id=part['bom_id_local'],label=label,plates=lookup,meshes=' '.join(sorted(names)),
                         status='illustration' if names else 'excluded',verified_fit=None))
    assert not register and len(rows)==57
    with open('assembly.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    return rows

def nominal(desc):
    """Only explicit sizes. Keep unlocated examples out of the installed scene."""
    import re
    import trimesh as tm
    text=desc.replace(',','.').upper()
    if text=='BALL 9.52 MM':
        return tm.creation.icosphere(subdivisions=3,radius=4.76),'Nominal ball diameter'
    if text=='GROMMET 15.0 X 23.5 X 1.0':
        return tm.creation.annulus(7.5,11.75,height=1.),'Envelope only · groove and compression unknown'
    match=re.fullmatch(r'(O-RING|SEALING RING [AD]|WASHER) ([\d.]+) X ([\d.]+)(?: X ([\d.]+))?',text)
    if match:
        category,a,b,h=match.groups()
        a,b=float(a),float(b)
        if category=='O-RING' and not h and a>b>0:
            return tm.creation.torus(major_radius=(a+b)/2,minor_radius=b/2),'ID and cord'
        if 0<a<b and (category.startswith('SEALING') or h):
            return tm.creation.annulus(a/2,b/2,height=float(h or 1.5)),('ID, OD and thickness' if h else 'ID and OD · 1.5 mm display thickness')
    match=re.fullmatch(r'(STUD|(?:HEXAGON(?: SOCKET)?[- ]HEAD BOLT|COMBINATION SCREW|PAN-HEAD SCREW|SCREW)) (?:B|A)?M ([\d.]+) X *([\d.]+)',text)
    if match:
        category,a,b=match.groups()
        d,length=float(a),float(b)
        if length<d:return None
        shank=tm.creation.cylinder(d/2,length)
        if category=='STUD':
            return shank,'Nominal stud size · thread and engagement unknown'
        # shortcut: head profiles are symbols until the drawing or standard is identified.
        head=tm.creation.cylinder(d*.87,d*.65,sections=6 if category=='HEXAGON-HEAD BOLT' else 24)
        return tm.util.concatenate([shank,head.apply_translation((0,0,(length+.65*d)/2))]),'Shank only dimensioned · illustrative head'

def links(objects,pet):
    from scene import display_mesh
    audit={}
    loose={}
    index=[]
    for row in csv.DictReader(open('pet_gaps.csv')):
        i=int(row['pet_row'])
        assert all(row[k]==v for k,v in pet[i-1].items())
        refs=row['scene_ref'].split()
        names=set(refs)
        assert names<={m['name'] for m in objects},(i,refs)
        kind=row['status']
        note=row['gap_or_limit']
        if kind=='detail' and not names:
            desc=row['description']
            if desc not in loose:
                shape=nominal(desc)
                if shape:
                    m,scope=shape
                    assert m.is_volume and m.extents.max()<200
                    loose[desc]=display_mesh('Loose','Sample'+str(i),'cbb084',m.smooth_shaded),scope
            if desc in loose:
                mesh,note=loose[desc]
                names={mesh['name']}
                kind='loose'
                index.append(dict(pet_row=i,plate=row['plate'],number=row['part_number'],description=desc,mesh=mesh['name'],scope=note,pose_mm=None))
        assert i not in audit
        audit[i]=dict(meshes=' '.join(sorted(names)),status=kind,note=note)
    assert len(audit)==963 and index
    with open('loose.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=index[0]);w.writeheader();w.writerows(index)
    print(len(index),'unlocated catalogue records,',len(loose),'nominal examples')
    return audit,[item[0] for item in loose.values()]
