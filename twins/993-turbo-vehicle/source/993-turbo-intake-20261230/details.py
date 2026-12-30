"""Attach the reviewed callouts to the study and retain every catalogue alternative."""
import csv
from pathlib import Path

import numpy as np
import trimesh as tm

import engine
import case_details
import intake_details
import intake_routes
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


def export_routes(base,hosts):
    pieces={n:p for _,n,_,p in base}
    paths={k:(p,d) for k,(_,p,_,d) in intake_routes.paths.items()}
    paths.update({n:(accessories_details.path(p),d) for _,n,_,_,d,p in accessories_details.lines})
    flex=pieces['CleanerFlex'][0].vertices.reshape(-1,48,3).mean(axis=1)
    paths['Cleaner to clutch vent']=(flex,46)
    rows=intake_routes.records()+accessories_details.routes()+[
        dict(mesh='CleanerFlex',name='Cleaner to clutch vent',nominal_mm=300,
             model_mm=round(float(np.linalg.norm(np.diff(flex,axis=0),axis=1).sum()),3),
             start='106-00 elbow',end='G64.51 vent candidate',
             note='106-00/11. 41 × 46 × 300. Both seats and routing inferred.')]
    assert {row['name'] for row in rows}==paths.keys() and len(rows)==len(paths)
    stations=[]
    display=[]
    cursor={}
    for line in rows:
        mesh=line['mesh']
        points,od=paths[line['name']]
        assert mesh in hosts and line['model_mm']>0,line
        line['frame']='rack-local' if hosts[mesh]=='Vehicle' else 'engine study'
        line['verified_route']=None
        line['display_od_mm']=od
        distance=np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        assert abs(distance[-1]-line['model_mm'])<.006,line
        for i,(x,y,z) in enumerate(points):
            stations.append(dict(name=line['name'],station=i,frame=line['frame'],arc_mm=round(distance[i],5),
                                 x_mm=round(x,5),y_mm=round(y,5),z_mm=round(z,5)))
        # Hollow swept runs occupy one mesh each. The legacy tube helper emits
        # one cylinder per span plus one spherical elbow per interior point.
        start=cursor.get(mesh,0)
        count=2*len(points)-3 if mesh.startswith(('SecondaryHoses','Assist','Rack')) else 1
        part=pieces[mesh][start:start+count]
        assert len(part)==count
        cursor[mesh]=start+count
        box=np.array([m.bounds for m in part])
        display.append(dict(line,first=sum(len(m.faces)*3 for m in pieces[mesh][:start]),
                            indices=sum(len(m.faces)*3 for m in part),
                            bounds=[box[:,0].min(0).tolist(),box[:,1].max(0).tolist()]))
    write('routes.csv',rows)
    write('stations.csv',stations)
    return display


def integrate(base,pet):
    engine.checked(reference,'48222293c9f8b7ed52e3c9b0deb895155ab21a2dbb6893874f79e84ecf9317df')
    prior=list(csv.DictReader(reference.open()))
    remaining={r['pet_row']:r for r in prior if r['status']=='detail'}
    with open('edition_check.csv') as f:
        edition={r['pet_row']:r for r in csv.DictReader(f)}
    assert len(remaining)==180 and remaining.keys()==edition.keys()
    assert all(all(pet[int(k)-1][a]==v for a,v in record.items() if a!='pet_row' and a!='pdf_2010_same_plate_pages') for k,record in edition.items())
    archive=Path('../993-turbo-details-20261229/loose.csv')
    engine.checked(archive,'5d9bdd19d1ef90a4b7a98e53dac9b8f1191ceeaca2aa9ff8c6dce45af76b93f1')
    with archive.open() as f:
        loose={r['pet_row']:r for r in csv.DictReader(f)}
    placements=[]
    hosts={name:group for group,name,_,_ in base}
    assert len(hosts)==len(base)
    # A primary host defines the moving frame. Include both banks and mating pieces when isolating.
    neighbours={}
    for group,context in [
        ('710 712','PET710 PET712'),('931 932','Manifold PET931 PET932'),
        ('1767 1768','Catalysts PET1767 PET1768'),
        ('1935 1937','RackPressure RackReturn PET1935 PET1937'),
        ('1951 1953 1954','HydraulicPump AssistDrive PET1951 PET1953 PET1954'),
        ('1088 1090 1091 1092 1094','BleedHoses BleederValve PET1090 PET1091 PET1094'),
        ('1110','VacuumLines'),('1132','FreshAir BypassPilots'),
        ('1145 1147 1159','InletBreathers PET1147 PET1159'),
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
        assert host in hosts and state in ('placed','vehicle','option') and parts and note,(keys,host,state)
        qty=copies if copies is not None else len(parts)
        assert all(r['qty']=='X' or int(r['qty'])==qty for r in records),(keys,qty,[r['qty'] for r in records])
        assert len(color)==6 and int(color,16)>=0
        assert all(m.is_volume and np.isfinite(m.vertices).all() for m in parts),keys
        name='PET'+ids[0]
        mates=neighbours.get(ids[0],'')
        kind=hosts[host]
        assert {'Vehicle':'vehicle','Option':'option'}.get(kind,'placed')==state,(name,host,kind)
        if ids[0] in loose:
            assert qty==len(parts)==int(loose[ids[0]]['group_examples'])
            assert all(loose[k]['group']==name for k in ids)
            for i,part in enumerate(parts,1):
                x,y,z=part.bounds.mean(axis=0).round(3)
                placements.append(dict(piece=f'{name}-{i}',group=name,pet_rows=keys,
                    references=' / '.join(r['part_number'] for r in records),label=label,
                    status=state,host=host,frame='rack-local' if state=='vehicle' else 'engine study',
                    box_center_x_mm=x,box_center_y_mm=y,box_center_z_mm=z,
                    evidence_limit=note,verified_position_mm=None,verified_fit=None))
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
            r.update(status=state,scene_ref=name,gap_or_limit=note)
            audit[key]=dict(former_loose=key in loose,status=state,meshes=name,note=note,host=host,related=mates,label=label,count=qty,rows=keys,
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
        a=audit[name[3:]]
        targets=({a['host']}|set(a['related'].split()))-{name}
        boxes=np.concatenate([bounds[t] for t in targets])
        for piece in pieces:
            low,high=piece.bounds
            assert ((boxes[:,0]<=high+.01)&(boxes[:,1]>=low-.01)).all(axis=1).any(),name
    rows.sort(key=lambda r:int(r['pet_row']))
    layouts={}
    for keys,names in [
        ('789','CleanerBody'),('797','CleanerElbow CleanerBody'),('803','CleanerFlex CleanerElbow ClutchVent'),
        ('1089','BleederValve'),('1095 1096','BleedHoses ControlHoses'),('1097 1107 1108 1109','BleedHoses'),
        ('1098 1102','ControlHoses'),('1103 1104','WastegateHoseL WastegateHoseR'),
        ('1105','WastegateClamps'),('1106','WastegateTee'),('1117','FreshAir MeterBend'),
        ('1148 1149 1150 1151 1160 1161','InletBreathers'),('1154 1155 1156','BypassPilots'),
        ('1129 1130 1157 1158','Recirculation'),('1922','AssistReturn'),('1926','AssistPressure'),
        ('1927','VehicleCouplings'),('1929','RackReturn'),('1931','RackPressure'),
        ('1938','VehicleCouplings'),('1950','PumpSupportBridge HydraulicPump')]:
        layouts.update(dict.fromkeys(keys.split(),names))
    for r in prior:
        k=r['pet_row']
        assert all(r[a]==v for a,v in pet[int(k)-1].items())
        if k in layouts:
            note='Estimated placement. See route register and source notes. Endpoints and clearances unmeasured.'
            if k=='803':note='41 × 46 × 300 mm. Provisional clutch ventilation path to G64.51. Terminal assignment unverified.'
            if k in ('1927','1929','1931','1938'):note='LHD rack-side illustration only. No measured rack frame or chassis tube span.'
            if k in ('1922','1926'):note='Estimated engine bay segment only. Chassis span unknown.'
            r.update(status='partial',scene_ref=layouts[k],gap_or_limit=note)
        if k in {'1806','1807','2125','2126'}:
            r.update(scene_ref='ACSupport RecoveryPump',gap_or_limit='One combined bracket and recovery pump across both plates. Foot and drive alignment estimated.')
        if k=='2124':
            r.update(status='context',scene_ref='',gap_or_limit='Plain bracket excluded. Use the M64.60 oil pump bracket at (1).')
        if k=='303':
            r.update(gap_or_limit='Six upper guides. Turned edges and slots follow product photographs. Fasteners on row 304. Seat and exact profile unknown.')
        if k not in audit:
            assert set(r['scene_ref'].split())<=hosts.keys(),r
            audit[k]=dict(status=r['status'],meshes=r['scene_ref'],note=r['gap_or_limit'])
    write('pet_gaps.csv',prior)
    write('details.csv',rows)
    assert len(placements)==24 and {k for p in placements for k in p['pet_rows'].split()}==loose.keys()
    write('assembly24.csv',placements)
    routes=export_routes(base,hosts)
    totals={}
    for s in ['placed','vehicle','option']:
        selected=[r for r in rows if r['status']==s]
        groups={r['group']:r['group_examples'] for r in selected}
        totals[s]=dict(rows=len(selected),groups=len(groups),examples=sum(groups.values()))
    print('Detail coverage',totals)
    return components,audit,totals,routes
