"""Build the stock Turbo reference and check the prior run. No write to any input folder."""
import csv
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

os.umask(0o077)
OUT=Path(__file__).resolve().parent
BASE=OUT.parent/'993-turbo-20261226'
PF=Path.home()/'projects/porschefanatics.com/data'
PET=Path.home()/'Documents/993-Turbo-Restomod-Research/2026-10-02-multilingual/missions/11-en-data/assets/pet-993-en.pdf'
hashes={}
def check(path,sha):
    with path.open('rb') as f:
        actual=hashlib.file_digest(f,'sha256').hexdigest()
    if actual!=sha:
        raise ValueError(f'Changed input {path.name}')
    hashes[path.name]=actual
    if path.suffix=='.json':
        return json.loads(path.read_text())

def write_csv(name,rows):
    with (OUT/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def inputs():
    vehicle=check(BASE/'job/profile.json','f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0')
    ref=check(OUT.parent/'993-turbo-chassis-20261227/review.json','50e934e5abb70895884c8604811644cee805f01c16dc5dc2a8a91e328a603618')
    check(BASE/'body/body-mm.ply','7b9d6ca623dbc74cafc40199771b26b87b619f338d1dc282f5affe2330eab6db')
    check(BASE/'body/mirrors-mm.ply','97e9fcdefd697d92ec47d4162833743540d090c38eb8e895c94dee1ce588fa22')
    check(PET,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa')
    check(OUT/'review/booklet.pdf','573f48c564014f501691c17e7444800eaa146eec731f600b339b274fc86e20f2')
    fag=OUT/'review/FAG.pdf'
    check(fag,'fae3a68cc0b69c6e35ebc8f93b74a8e588f9193edca843b3c9ac135fb89e2ec9')
    def page_text(n):
        return ' '.join(subprocess.check_output(['pdftotext','-q','-layout','-f',str(n),'-l',str(n),str(fag),'-'],text=True).split())
    assert '3.6 Turbo 4 [04] 03.95-09.97 713 6122 80 713 6122 90 535, 535 (300kW)' in page_text(330)
    oe,sizes=page_text(482),page_text(519)
    check(BASE/'body/pf-all.csv','9f2d154c4d112ccaae8bc1d15a88f97237399a9c7424f8f2253f093ea58c50a5')
    tyres=check(PF/'tyre-approvals.json','7c5020eed9297e59300b14b2966e3ab3bbe079af38d8ee265a695b42d1eefe94')['entries']
    parts=check(PF/'oem-parts.json','8ca01c89d0931c2655e79de234dedc03ece2dec473f67f50b90ed260ff92e644')['oemParts']
    ocr=check(PF/'993-manual/torque-specs.json','152318a14137e37c609d010728567626f75140c1c385499fc34a71ab107dc04e')['entries']
    assert all(any(q['oemReference']==n and '993-turbo' in q['fitsVehicles'] for q in parts) for n in ('993 375 023 00','993 375 313 01'))
    assert all(word.lower() in ocr[i]['location'].lower() for i,word in [(106,'front-axle final drive'),(111,'A-arm'),(117,'wheel carrier'),(134,'subframe'),(137,'toe link'),(139,'camber link'),(141,'caster link')])
    assert ref['front_final_candidate']==vehicle['transmission']['rear_final']==[31,9]
    assert ref['suspension_axes'] is None and vehicle['transmission']['type']=='G64.51'
    additions=[
      (116,'109-00',17,'Engine carrier','993 115 021 53','Turbo'),
      (116,'109-00',18,'Engine bracket','993 115 103 52','Turbo'),
      (116,'109-00',21,'Engine mount','993 375 049 05','Standard configuration · pair'),
      (116,'109-00',22,'Mount to body','900 378 055 09','4 × M8 × 40'),
      (155,'301-10',2,'Shaft clamping sleeve','477 521 145 A','G64.51'),
      (155,'301-10',5,'Tube to front drive','900 378 059 02','4 × M10 × 25'),
      (155,'301-10',6,'Tube to gearbox','900 378 054 02','4 × M12 × 1.5 × 35'),
      (160,'302-01',20,'Rear output seal','999 113 347 40','48 × 68 × 10'),
      (165,'302-05',5,'Transfer housing pin','900 012 144 00','12 m6 × 14 · plate includes other joints'),
      (166,'302-05',40,'Transfer housing','964 301 104 09','G64.51'),
      (166,'302-05',42,'Transfer bearing','999 052 143 02','30 × 55 × 9'),
      (166,'302-05',43,'Transfer seal','999 113 386 40','30 × 47 × 7'),
      (191,'305-10',2,'Coupling shaft','964 302 112 06','G64.51'),
      (191,'305-10',4,'Needle cage','999 201 054 00','12 × 18 × 12'),
      (193,'305-15',2,'Front input seal','999 113 456 40','25 × 65 × 10'),
      (193,'305-15',5,'Front output seal','999 113 454 40|999 113 454 41','40 × 60 × 9 · alternatives'),
      (193,'305-15',6,'Output flange','964 332 209 05','TI 3/95'),
      (195,'307-00',2,'Transmission carrier pivot','900 075 455 09','1 × M10 × 100'),
      (195,'307-00',5,'Carrier to body','999 075 059 09|999 075 059 01','6 × M10 × 70 · alternatives'),
      (195,'307-00',11,'Forward support','900 075 073 09','2 × M8 × 45'),
      (195,'307-00',13,'Support at tube','900 083 074 09','M12 × 1.5 × 75'),
      (229,'401-00',2,'Outer crossmember bolt','900 082 128 09|999 074 055 09','M12 × 1.5 × 100 · before/after MY97 change'),
      (229,'401-00',4,'Inner crossmember bolt','900 075 041 09|900 075 481 01','M10 × 25 · alternatives'),
      (229,'401-00',4,'Inner crossmember bolt','999 072 026 09','M10 × 30 · MY97 onward'),
      (234,'401-10',3,'Front shaft screws','900 067 211 09','12 × M8 × 50 per axle'),
      (234,'401-10',8,'Front CV joint','964 349 030 00','M339'),
      (234,'401-10',10,'Front CV cap','993 349 267 00','MY96 onward · TI 3/95'),
      (242,'402-01',5,'Front coil','965 343 531 02','Includes Turbo'),
      (242,'402-01',10,'Front support nuts','900 380 005 09','8 × M8 per axle'),
      (276,'501-05',2,'Rear shaft screws','900 067 123 09','12 × M10 × 50 per axle'),
      (276,'501-05',13,'Rear CV joint','928 332 030 08','Turbo through MY96'),
      (276,'501-05',13,'Rear CV joint','993 332 030 00','Turbo MY97 onward'),
      (284,'502-02',3,'Rear coil','993 333 531 16','Turbo'),
      (284,'502-02',9,'Rear intermediate piece','993 333 511 00|993 333 511 01|993 333 511 02','3 / 5.5 / 8 mm · alternative thicknesses'),
      (284,'502-02',11,'Rear support nuts','900 380 005 09','8 × M8 per axle'),
      (284,'502-02',14,'Rear drop link','993 333 073 04','Pair · service strut TI 7/16'),
      (284,'502-02',15,'Rear drop link nuts','900 380 008 01','4 × M10 per axle'),
      (229,'401-00',12,'Front wishbone','993 341 017 02|993 341 018 02','Catalogue alternatives exist'),
      (232,'401-05',1,'Front upright','993 341 157 03|993 341 158 03','MY95 onward'),
      (232,'401-05',2,'Front bearing','999 053 041 03','Seat unknown'),
      (232,'401-05',8,'Front hub','993 341 065 01','MY95 onward'),
      (234,'401-10',1,'Front shaft','993 349 038 02|993 349 038 03','M339 AWD · 03 marked MY96 onward'),
      (240,'402-01',1,'Front strut','993 343 041 39|993 343 042 39','Turbo service design · TI 7/16'),
      (242,'402-01',9,'Front top mount','993 343 018 00','Service listing'),
      (246,'403-00',1,'Steering rack','993 347 011 00','LHD example only'),
      (247,'403-00',3,'Tie rod','993 347 031 03','Base listing'),
      (268,'501-00',1,'Rear upright','993 331 155 01|993 331 156 01','MY95 onward'),
      (268,'501-00',4,'Rear wishbone','993 331 045 03','MY96 onward'),
      (268,'501-00',5,'Rear wishbone','993 331 047 03','MY95 onward'),
      (268,'501-00',6,'Rear wishbone','993 331 041 02|993 331 042 02','MY96 onward'),
      (271,'501-01',3,'Rear wishbone','993 331 043 01','MY96 onward'),
      (274,'501-02',5,'Rear bearing','999 053 050 00|999 053 055 02','Alternatives'),
      (276,'501-05',1,'Rear shaft','993 332 024 10','Turbo through MY96'),
      (276,'501-05',1,'Rear shaft','993 332 024 12|993 332 024 13','Turbo MY97 onward · alternatives'),
      (276,'501-05',7,'Rear hub','993 331 065 01|993 331 065 02','Alternatives'),
      (283,'502-02',1,'Rear damper','993 333 051 39','Turbo service design · TI 7/16'),
      (284,'502-02',10,'Rear top mount','993 333 059 01','Service listing'),
      (291,'602-00',1,'Front rotor','993 351 045 10|993 351 046 10','Turbo'),
      (295,'603-00',1,'Rear rotor','993 352 045 00|993 352 046 00','Turbo'),
      (353,'801-20',1,'Body floor','993 501 501 00','Shared listing · no pickup coordinates'),
      (353,'801-20',10,'Gusset left / right','993 502 177 01|993 502 178 01','Turbo · left 177, right 178'),
      (356,'801-25',5,'Body rear axle crossmember','993 501 075 00|993 501 075 01','Body revisions · separate from 501-00'),
      (356,'801-25','-','Engine mounting left','993 501 045 00','Body side · no numbered callout'),
      (356,'801-25','-','Engine mounting right','993 501 046 00','Body side · no numbered callout')]
    with (BASE/'body/pf-all.csv').open() as f:
        pf=list(csv.DictReader(f))
    rows=ref['parts'].copy()
    for page,plate,item,name,numbers,status in additions:
        for pn in numbers.split('|'):
            hits=[p for p in pf if (p['number'],p['figure'],p['position'])==(pn,plate,str(item))]
            rows.append(dict(role=name,number=pn,plate=plate,item=item,page=page,scope=status,
                             pf_sources=' | '.join(p['pet_source_id'] for p in hits),
                             pf_turbo=any('993-turbo' in p['fits_vehicle_ids'].split('|') for p in hits)))
    pages=subprocess.check_output(['pdftotext','-layout','-f','116','-l','375',str(PET),'-'],text=True).split('\f')
    de=PET.parents[2]/'01-de-oem/assets/993-pet-de.pdf'
    check(de,'e83c176f5866dcbab401d8e27f0d10ef7b0a5141967ef0f40c4eb63bcd92fda2')
    other=subprocess.check_output(['pdftotext','-layout','-f','116','-l','375',str(de),'-'],text=True).split('\f')
    for q in rows:
        page=pages[q['page']-116]
        assert re.search(r'(?m)^ *\(?'+str(q['item'])+r'\)? +'+re.escape(q['number'])+r'\b',other[q['page']-116]),q
        assert re.search(r'(?m)^ *\(?'+str(q['item'])+r'\)? +'+re.escape(q['number'])+r'\b',page),q
    write_csv('parts.csv',rows)
    wheels=[]
    for i,axle in enumerate(['front','rear']):
        doc=vehicle['summer'][axle]
        pfwheel=next(t for t in tyres if t['model']=='993 Turbo' and t['wheel']['axle']==['VA','HA'][i] and t['tyre']['size']==doc['tyre'])
        rim=pfwheel['wheel']
        assert str(doc['ET_mm']) in rim['offsetMm'].split('/') and int(rim['diameterInch'])==18
        assert doc['rim']==rim['width']+' x 18'
        width,aspect,inch=map(int,re.findall(r'\d+',doc['tyre']))
        plane=doc['track_mm']/2+doc['ET_mm']
        winter=vehicle['winter_crosscheck_only'][axle]
        assert plane==winter['track_mm']/2+winter['ET_mm']
        bearing=['999 053 041 03','999 053 055 02'][i]
        kit=['713 6122 80','713 6122 90'][i]
        bore,od,length=[(42,75,37),(45,85,47)][i]
        assert any(r['number']==bearing for r in rows)
        assert bearing+' '+kit in oe and f'{kit} {bore},00 {od},00 ---- {length},00' in sizes
        wheels.append(dict(axle=axle,x_mm=-i*vehicle['envelope_mm']['wheelbase'],track_mm=doc['track_mm'],
                           tyre=doc['tyre'],part=doc['wheel'],width_mm=width,diameter_mm=round(inch*25.4+2*width*aspect/100,3),
                           rim_mm=round(int(rim['width'][:-1])*25.4,2),ET_mm=doc['ET_mm'],wheel_plane_abs_y_mm=plane,
                           rotor_od_mm=322,rotor_width_mm=[32,28][i],rotor_height_mm=[72,68][i],rotor_centring_mm=103,
                           bearing_reference=bearing,fag_kit=kit,bearing_id_mm=bore,bearing_od_mm=od,bearing_width_mm=length,
                           bar_mm=ref['stabiliser_diameters_mm'][axle],
                           toe_in_minutes=[2.5,10][i],camber_minutes=[-20,-70][i],pf_id=pfwheel['id']))
    return vehicle,wheels,rows

def replay(vehicle):
    params=check(BASE/'gpu993/inputs.json','74c69294978fe83d111c7dc3a3b2eea61bec016bdaea2a67ced1af874c36f29d')
    check(BASE/'gpu993/drive.csv','503291850101776ffdd4a0891736a247c3efc6fe5bbbb040f552372fab30cbb5')
    with (BASE/'gpu993/drive.csv').open() as f:
        points=list(csv.DictReader(f))
    out=[]
    c=params['grid']['circ_m'][1]
    assert c==1.94 and len(points)==445
    for p in points:
        gear=int(p['gear'])
        speed=float(p['speed_kmh'])
        n=speed/3.6*60/c
        pinion=n*31/9
        rpm=float(p['rpm']) if p['rpm'] else None
        if gear:
            a,b=vehicle['transmission']['teeth_forward'][gear-1]
            assert abs(pinion*a/b-rpm)<1.e-6
        else:
            assert rpm is None
        out.append(dict(t_s=float(p['time_s']),gear=gear,engine_rpm=rpm,kmh=speed,wheel_rpm=n,rear_pinion_rpm=pinion,
                        front_pinion_equal_roll_rpm=pinion,delta_if_front_roll_plus_1pct_rpm=pinion-pinion/1.01))
    assert {d['gear'] for d in out}==set(range(7)) and all(a['t_s']<b['t_s'] for a,b in zip(out,out[1:]))
    write_csv('shaft-speeds.csv',out)
    return out
