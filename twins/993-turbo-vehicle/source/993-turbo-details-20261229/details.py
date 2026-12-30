"""Attach the reviewed callouts to the study and retain every catalogue alternative."""
import csv
from pathlib import Path

import numpy as np
import trimesh as tm

import engine
import case_details
import intake_details
import exhaust_details
import accessories_details
from editions import reference

drawings={'101-05':34,'101-10':38,'102-05':48,'103-05':56,'103-07':58,'105-00':77,
          '105-10':82,'107-10':91,'107-15':100,'107-20':103,'107-45':105,'108-07':109,
          '202-10':138,'202-15':140,'202-16':143,'301-00':150,'403-02':251,'403-04':255,
          '813-20':579,'901-01':595}


def write(path,records):
    with open(path,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=records[0])
        out.writeheader()
        out.writerows(records)


def integrate(base,pet):
    engine.checked(reference,'48222293c9f8b7ed52e3c9b0deb895155ab21a2dbb6893874f79e84ecf9317df')
    prior=list(csv.DictReader(reference.open()))
    remaining={r['pet_row']:r for r in prior if r['status']=='detail'}
    with open('edition_check.csv') as f:
        edition={r['pet_row']:r for r in csv.DictReader(f)}
    assert len(remaining)==180 and remaining.keys()==edition.keys()
    assert all(all(pet[int(k)-1][a]==v for a,v in record.items() if a!='pet_row' and a!='pdf_2010_same_plate_pages') for k,record in edition.items())
    hosts={name:group for group,name,_,_ in base}
    assert len(hosts)==len(base)
    # A primary host defines the moving frame. Include both banks and mating pieces when isolating.
    neighbours={}
    for group,context in [
        ('161 162','PET161 PET162'),('165 166','PET165 PET166'),
        ('1071','SeparatorBracket'),('1073','BypassPilots'),
        ('1124 1125 1126','PET1124 PET1125 PET1126'),
        ('1165 1167','PET1165 PET1167'),('1170','ChargeSensor Centre'),
        ('1171 1172 1176','BridgeArch RubberMounts Sleeves PET1171 PET1172 PET1176'),
        ('1699 1700 1766 1780 1786','TurbineL TurbineR HotFlanges PET1699 PET1700 PET1766 PET1780 PET1786'),
        ('1706 1708','PET1706 PET1708'),('2144 2145 2146','PET2144 PET2145 PET2146'),
        ('1752','TailShields'),('1795 1796 1797','WastegatesR'),
        ('1808 1809 1810 2127 2128','ACSupport RecoveryPump PET2127 PET2128')]:
        neighbours.update(dict.fromkeys(group.split(),context))
    rows=[]
    components=[]
    audit={}
    def place(keys,host,label,parts,note,color='bcc6ce',state='placed',copies=None):
        ids=keys.split()
        records=[remaining.pop(k) for k in ids]
        assert host in hosts and state in ('placed','loose') and parts and note,(keys,host,state)
        qty=copies if copies is not None else len(parts)
        assert all(r['qty']=='X' or int(r['qty'])==qty for r in records),(keys,qty,[r['qty'] for r in records])
        assert len(color)==6 and int(color,16)>=0
        assert all(m.is_volume and np.isfinite(m.vertices).all() for m in parts),keys
        name='PET'+ids[0]
        mates=neighbours.get(ids[0],'')
        kind=hosts[host] if state=='placed' else 'Loose'
        if kind=='Bench':
            state='bench'
        assert kind not in ('rod','liner','piston','crank','CamL','CamR')
        components.append((kind,name,color,parts))
        plates={r['plate'] for r in records}
        numbers={r['part_number'] for r in records}
        mode='repeated plates' if len(plates)>1 else 'single callout'
        if len(numbers)>1:mode+=' · alternatives'
        if len(ids)>1:
            note+=' Shared display for rows '+', '.join(ids)+'.'
        for r in records:
            key=r['pet_row']
            d=dict(pet_row=key,plate=r['plate'],position=r['position'],drawing_page=drawings[r['plate']],
                   listing_page=r['page'],part_number=r['part_number'],catalogue_text=r['description'],
                   catalogue_qty=r['qty'],applicability=r['evidence'],model=r['model'],remark=r['remark'],
                   pdf_2010_pages=edition[key]['pdf_2010_same_plate_pages'],pf_hits=r['pf_hits'],
                   status=state,group=name,relation=mode,group_rows=keys,group_examples=qty,host=host,related_meshes=mates,
                   label=label,notes=note,verified_position_mm=None,verified_fit=None)
            rows.append(d)
            r.update(status=state,scene_ref=name if state!='loose' else '',gap_or_limit=note)
            audit[key]=dict(status=state,meshes=name,note=note,host=host,related=mates,label=label,count=qty,rows=keys,
                            plate=r['plate'],diagram=d['drawing_page'],historical=d['pdf_2010_pages'])
    for module in (case_details,intake_details,exhaust_details,accessories_details):
        module.apply(place)
    assert not remaining,remaining.keys()
    known=hosts.keys()|{item[1] for item in components}
    for key,extra in neighbours.items():
        assert audit[key]['related']==extra and set(extra.split())<=known
    # Reject obviously detached pieces. Overlapping axis-aligned boxes cannot prove contact.
    bounds={name:np.array([m.bounds for m in pieces]) for _,name,_,pieces in base+components}
    for kind,name,_,pieces in components:
        if kind=='Loose':continue
        a=audit[name[3:]]
        targets=({a['host']}|set(a['related'].split()))-{name}
        boxes=np.concatenate([bounds[t] for t in targets])
        for piece in pieces:
            low,high=piece.bounds
            assert ((boxes[:,0]<=high+.01)&(boxes[:,1]>=low-.01)).all(axis=1).any(),name
    rows.sort(key=lambda r:int(r['pet_row']))
    layouts={'1089':'BleederValve'}
    layouts.update(dict.fromkeys('1095 1096 1097 1107 1108 1109'.split(),'BleedHoses'))
    layouts.update(dict.fromkeys('1148 1149 1150 1151 1160 1161'.split(),'InletBreathers'))
    for r in prior:
        k=r['pet_row']
        assert all(r[a]==v for a,v in pet[int(k)-1].items())
        if k in layouts:
            note='Separate hose layout. Ends and installed routing unresolved.'
            if k in ('1095','1096'):
                note+=' One 350 mm cut shown here. The other control route is schematic.'
            if k=='1107':note+=' Only the terminal of hose 41 is shown.'
            r.update(scene_ref=layouts[k],gap_or_limit=note)
        if k in {'1806','1807','2125','2126'}:
            r.update(scene_ref='ACSupport RecoveryPump',gap_or_limit='One combined bracket and recovery pump across both plates. Foot and drive alignment estimated.')
        if k=='2124':
            r.update(status='context',scene_ref='',gap_or_limit='Plain bracket excluded. Use the M64.60 oil pump bracket at (1).')
        if k=='303':
            r.update(gap_or_limit='Six upper guides. Turned edges and slots follow product photographs. Fasteners on row 304. Seat and exact profile unknown.')
        if k not in audit:
            assert set(r['scene_ref'].split())<=hosts.keys(),r
            audit[k]=dict(status=r['status'],meshes=r['scene_ref'],note=r['gap_or_limit'])
    write('details.csv',rows)
    write('loose.csv',[row for row in rows if row['status']=='loose'])
    write('pet_gaps.csv',prior)
    totals={}
    for s in ['placed','bench','loose']:
        selected=[r for r in rows if r['status']==s]
        groups={r['group']:r['group_examples'] for r in selected}
        totals[s]=dict(rows=len(selected),groups=len(groups),examples=sum(groups.values()))
    print('Detail coverage',totals)
    return components,audit,totals
