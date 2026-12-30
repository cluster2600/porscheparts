"""Private study. Independent Carrera drawing, 964 scan, Turbo service references."""
from pathlib import Path
import csv, hashlib, json, math, os, sys
import numpy as np
from pxr import Usd, UsdGeom, Vt

os.umask(0o077)
OUT = Path(__file__).resolve().parent
PREV = OUT.parent / '993-turbo-20261227'
BASE = OUT.parent / '993-turbo-20261226'
ROOT = OUT.parents[1]
DOC = ROOT / 'twins/964-chassis'
inputs = {}

def verify(path, expected):
    with path.open('rb') as f:
        h = hashlib.file_digest(f, 'sha256').hexdigest()
    if h != expected:
        raise ValueError(f'Input changed: {path}')
    inputs[path.name] = h
    if path.suffix == '.json':
        return json.loads(path.read_text())

verify(PREV/'build.py','6fd7e3105e8b25c144068f2e5029a38d9eee396a44c0d1af882a20343291f7e4')
sys.path.insert(0,str(PREV))
import build as prior
assert prior.OUT == PREV

def table(name,rows):
    with (OUT/name).open('w', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

def paper():
    net=verify(DOC/'993-body-network-20261104/analysis.json','4b7bd4d76e0d31fd862cc2956890a035c461966c4125e6bcaf31450da31d6299')
    floor,body,contract,_=[verify(ROOT/i['path'],i['sha256']) for i in net['inputs']]
    tags={p['id']:p['role'] for p in contract['points']}
    values={v['value_id'][10:]:v['numeric_values'] for d in (floor,body) for v in d['declared_values']}
    assert len(values)==40 and values['P3-ZERO']==[215]
    # One sign per input preserves common terms, in particular the P22 span L.
    keys='P1-ZERO P1-P17 P13-P17 P13-P14 P18-P19 P18-P20 B-DIRECT E-DIRECT F-DIRECT G-DIRECT I-DIRECT K-DIRECT L-DIRECT N-HORIZONTAL P-HORIZONTAL R-HORIZONTAL T-HORIZONTAL'.split()
    signed=np.arange(2**len(keys),dtype=np.int32)
    d={k:float(v[0]) for k,v in values.items()}
    for i,k in enumerate(keys):
        mid,limit=values[k]
        d[k]=np.r_[mid,mid+limit*(2*((signed>>i)&1)-1)]
    def span(row):
        return d[row+'-DIRECT']
    def projection(row,a,b):
        return np.sqrt(d[row+'-HORIZONTAL']**2-((span(a)+span(b))/2)**2)
    n=projection('N','B','E')
    p=projection('P','F','L')
    r=projection('R','G','L')
    t=projection('T','I','L')
    s={1:-d['P1-ZERO'],3:-d['P3-ZERO'],5:d['ZERO-P5']}
    s[17]=s[1]+d['P1-P17']
    s[13]=s[17]-d['P13-P17']
    s[14]=s[13]+d['P13-P14']
    s[22]=s[13]+t
    s[12],s[19]=s[22]-r,s[22]-p
    s[18]=s[19]-d['P18-P19']
    s[20]=s[18]+d['P18-P20']
    rows=[]
    for j,raw in sorted(s.items()):
        tag=f'993:P{j}'
        row=next(q for q in net['pair_inventory'] if q['id']==tag)
        pos=float(np.atleast_1d(raw)[0])
        low,high=float(np.min(raw)),float(np.max(raw))
        if tag in net['drawing_stations']:
            ref=net['drawing_stations'][tag]
            assert abs(pos-ref['drawing_station_mm'])<1e-6
            tol=ref['worst_case_half_interval_mm']
            low,high=(pos-tol,pos+tol) if tol is not None else (None,None)
        rows.append(dict(id=tag[4:],feature={13:'rear subframe, front pair',14:'rear subframe, rear pair'}.get(j,tags[tag]),s_mm=pos,min_mm=low,max_mm=high,span_mm=row['span_mm'],
                         span_tolerance_mm=row['printed_half_tolerance_mm'],basis='printed chain' if tag in net['drawing_stations'] else 'conditional R' if j==12 else 'conditional',
                         turbo_xyz_mm=None))
    table('drawing-stations.csv',rows)
    def bounds(x):
        return [float(x[0]),float(x.min()),float(x.max())]
    predicted=s[3]+n+d['P18-P19']+p
    nominalN=math.hypot(s[18][0]-s[3],(span('B')[0]+span('E')[0])/2)
    diag=np.hypot(d['P13-P14'],(span('I')+span('K'))/2)
    diagO=np.hypot(d['P18-P19'],(span('E')+span('F'))/2)
    check=dict(corners=len(signed),via_front_p22_mm=float(predicted[0]),via_rear_p22_mm=float(s[22][0]),
               closure_mm=float(predicted[0]-s[22][0]),example_N_horizontal_mm=nominalN,
               rear_plan_diagonal_mm=bounds(diag),jack_plan_diagonal_mm=bounds(diagO),
               transmission_to_subframe_mm=bounds(s[13]-s[12]),
               jack_to_transmission_mm=bounds(s[12]-s[19]),platform_to_engine_mm=bounds(s[22]-s[20]),
               P23_identity=None,P3_printed_tolerance_mm=None,drawing_to_vehicle_transform=None)
    assert 1192<=nominalN<=1198 and abs(diag[0]-net['rear_subframe_projection_check']['predicted_horizontal_mm'])<1e-6
    assert min(s[22]-s[20])>sum(values['U-HORIZONTAL'])
    # Verify the nominal path lengths against all four opposite-side projections.
    for a,b,letter in [(3,18,'N'),(19,22,'P'),(12,22,'R'),(13,22,'T')]:
        lateral=sum(next(z['span_mm'] for z in rows if z['id']==f'P{j}') for j in (a,b))/2
        length=math.hypot(float((s[b]-s[a])[0]),lateral)
        assert abs(length-(nominalN if letter=='N' else values[letter+'-HORIZONTAL'][0]))<1e-6
    return rows,check

def scan():
    audit=verify(DOC/'dimensional-correction-20261106/scan-floor-audit.json','13221b1f7c85f1a7416c8c6b706f04e48b311868d2274a34df0a04c5c568652f')
    v,f,flanks=prior.source()
    inputs.update(prior.inputs)
    crop=next(p for p in audit['patches'] if p['name']=='CentralRouteSearch')
    a,b,c,d,e,g=crop['selection_bounds_provisional_frame_mm']
    keep=((v>=[a,c,e])&(v<=[b,d,g])).all(1)
    origin=np.flatnonzero(keep[f].all(1)).astype('<i4')
    assert len(origin)==157129 and hashlib.sha256(origin.tobytes()).hexdigest()==crop['source_face_ids_i32_sha256']
    assert not flanks[origin].any()
    centre=f[origin]
    plane=next(p for p in audit['patches'] if p['name']=='CombinedExteriorInspectionCrops')['plane_diagnostic']
    normal=np.array(plane['normal_in_provisional_frame'])
    offset=plane['offset_d_in_n_dot_p_plus_d_equals_zero']
    # Retain the original triangle winding and face order. The gap between regions stays empty.
    stage=Usd.Stage.CreateInMemory()
    stage.SetDefaultPrim(UsdGeom.Xform.Define(stage,'/Donor964').GetPrim())
    UsdGeom.SetStageMetersPerUnit(stage,0.001)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    stage.GetDefaultPrim().SetDocumentation('Private 964 underside. Visible exterior search windows only. No 993 alignment, tube, thickness or tunnel interior.')
    groups=[('CentreExterior',origin,(.95,.45,.085)),('FloorSamples',np.flatnonzero(flanks),(.05,.54,.52))]
    for name,ids,color in groups:
        verts,idx=np.unique(f[ids].ravel(),return_inverse=True)
        pts=v[verts]
        mesh=UsdGeom.Mesh.Define(stage,'/Donor964/'+name)
        mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(idx.astype('i4')))
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(ids),3,'i4')))
        mesh.CreateSubdivisionSchemeAttr('none')
        mesh.CreateDoubleSidedAttr(True)
        mesh.CreateExtentAttr([pts.min(0).tolist(),pts.max(0).tolist()])
        mesh.CreateDisplayColorAttr([color])
        mesh.GetPrim().SetCustomDataByKey('faceIndices','Zero-based OBJ faces, in ascending order')
        np.save(OUT/(name+'-faces.npy'),ids.astype('<i4'))
    usd=OUT/'964-exterior.usdc'
    stage.GetRootLayer().Export(str(usd))
    stage=Usd.Stage.Open(str(usd))
    for name,ids,_ in groups:
        mesh=UsdGeom.Mesh.Get(stage,'/Donor964/'+name)
        pts=np.asarray(mesh.GetPointsAttr().Get())
        idx=np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        assert np.array_equal(ids,np.load(OUT/(name+'-faces.npy')))
        assert np.array_equal(pts[idx],v[f[ids]])
    xx=v[centre,0]
    lo,hi=xx.min(1),xx.max(1)
    rays,all_hits,sections=[],[],[]
    for x in range(-1625,-500,25):
        ids,lines=prior.section(v,centre,lo,hi,x)
        # A separate barycentric test checks all intersections directly on the triangles.
        tt=v[centre[(lo<=x)&(hi>=x)]].astype(float)
        face_ids=origin[(lo<=x)&(hi>=x)]
        o,p,q=tt.transpose(1,0,2)
        mat=np.stack((p-o,q-o),axis=2)
        ok=np.abs(np.linalg.det(mat[:,:2]))>1e-12
        inv=np.linalg.inv(mat[ok,:2])
        profile=[]
        for y in range(-140,141,5):
            i,heights=prior.hits(lines,y)
            weights=(inv@([x,y]-o[ok,:2])[:,:,None])[:,:,0]
            take=(weights>=-1e-10).all(1)&(weights.sum(1)<=1+1e-10)
            zref=(o[ok,2]+(weights*mat[ok,2]).sum(1))[take]
            assert np.array_equal(face_ids[ok][take],origin[ids[i]]) and np.allclose(zref,heights,rtol=0,atol=1e-6)
            for index,h in zip(ids[i],heights):
                all_hits.append(dict(x_mm=x,y_mm=y,z_mm=round(float(h),6),face_index_0=int(origin[index])))
            h=round(float(heights[0]),6) if len(i)==1 else None
            z0=-(offset+normal[0]*x+normal[1]*y)/normal[2] if -1400<=x<=-700 else None
            dz=round(h-z0,4) if z0 is not None and h is not None else None
            rays.append(dict(x_mm=x,y_mm=y,hits=len(i),single_z_mm=h,relative_z_mm=dz))
            profile.append([len(i),h,dz])
        sections.append(dict(x=x,profile=profile,lines=np.round(lines,4).tolist()))
    assert len(rays)==2565
    table('centre-grid.csv',rays)
    table('centre-hits.csv',all_hits)
    diff=[r['relative_z_mm'] for r in rays if r['relative_z_mm'] is not None]
    info=dict(faces=len(origin),regions=crop['edge_connected_selected_surface_components'],sections=len(sections),
              rays=len(rays),hits=len(all_hits),single=sum(r['hits']==1 for r in rays),multiple=sum(r['hits']>1 for r in rays),
              empty=sum(r['hits']==0 for r in rays),matched=len(diff),vertical_p05_median_p95_mm=np.percentile(diff,[5,50,95]).tolist(),
              tunnel_interior=None,cover_thickness_mm=None,tube_clearance_mm=None)
    return sections,info

def catalogue():
    import re,subprocess
    pdf=Path.home()/'Documents/993-Turbo-Restomod-Research/2026-10-02-multilingual/missions/11-en-data/assets/pet-993-en.pdf'
    verify(pdf,'b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa')
    profile=verify(BASE/'job/profile.json','f4f5b6274e4cb48b7aa2b0ba3f79485a8e5a2cea3b2a6124420813e95de45da0')
    verify(BASE/'body/pf-all.csv','9f2d154c4d112ccaae8bc1d15a88f97237399a9c7424f8f2253f093ea58c50a5')
    with (BASE/'body/pf-all.csv').open() as f:
        pf=list(csv.DictReader(f))
    entries=[
        (155,'301-10',1,'964 421 012 24','Central tube','G64.51/52'),
        (155,'301-10',1,'964 421 012 AX','Central tube','Alternative catalogue reference'),
        (174,'303-03',8,'964 302 911 74','Rear final drive','G64.51 · 31:9'),
        (191,'305-10',1,'964 339 021 01','Viscous clutch','Torque curve unknown'),
        (193,'305-15',1,'964 349 010 22','Front final drive','Z64.20 · Turbo MY96 onward · 31:9'),
        (193,'305-15',1,'964 349 010 23','Front final drive','Alternative revision · 31:9'),
        (193,'305-15',1,'964 349 010 24','Front final drive','Alternative revision · 31:9'),
        (195,'307-00',1,'993 375 023 00','Bearing bracket','G64.51/52'),
        (195,'307-00',8,'993 375 313 01','Transmission bracket','G64.51/52'),
        (195,'307-00',9,'964 375 053 01','Bearing bracket','G64.51/52'),
        (195,'307-00',10,'964 375 183 01','Stop','G64.51/52'),
        (229,'401-00',1,'993 341 101 05','Front crossmember','MY95 onward'),
        (229,'401-00',6,'993 341 111 21','Left side member','M339 AWD'),
        (229,'401-00',6,'993 341 112 21','Right side member','M339 AWD'),
        (244,'402-05',1,'993 343 707 01','Front stabiliser','Turbo · 22 mm'),
        (268,'501-00',2,'993 331 051 00','Rear side section L','Base listing'),
        (268,'501-00',2,'993 331 052 00','Rear side section R','Base listing'),
        (268,'501-00',8,'993 331 131 05','Rear crossmember','Turbo row · revision unresolved'),
        (268,'501-00',9,'993 331 131 05','Rear crossmember','Turbo row · revision unresolved'),
        (268,'501-00',19,'999 072 003 09','Subframe fastener','M12 × 1.5 × 110 · axis unknown'),
        (271,'501-01',4,'993 333 701 04','Rear stabiliser','Turbo · 21 mm'),
        (353,'801-20',1,'993 501 501 00','Floor','Shared reference'),
        (375,'801-70',7,'993 504 043 00','Centre cover','Separate service part'),
        (375,'801-70',11,'993 331 080 02','Cover','M480 six-speed')]
    pages={}
    rows=[]
    for page,plate,item,pn,role,scope in entries:
        if page not in pages:
            pages[page]=subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(pdf),'-'],text=True)
        assert re.search(r'(?m)^ *\(?'+str(item)+r'\)? +'+re.escape(pn),pages[page]),(page,item,pn)
        links=[p for p in pf if (p['number'],p['figure'],p['position'])==(pn,plate,str(item))]
        rows.append(dict(role=role,number=pn,plate=plate,item=item,page=page,scope=scope,
                         pf_sources=' | '.join(p['pet_source_id'] for p in links),
                         pf_turbo=any('993-turbo' in p['fits_vehicle_ids'].split('|') for p in links)))
    assert profile['transmission']['type']=='G64.51' and profile['transmission']['rear_final']==[31,9]
    assert 'TURBO 96-' in pages[193] and 'Z64.20' in pages[193]
    for row in rows:
        if row['page'] in (174,193):
            assert re.search(re.escape(row['number'])+r'[^\n]*\n\s*31\s*:\s*9\b',pages[row['page']])
    assert '22 MM' in pages[244] and '21 MM' in pages[271]
    table('turbo-parts.csv',rows)
    return rows

def drawing_cad(rows):
    import ezdxf
    doc=ezdxf.new('R2010',units=ezdxf.units.MM)
    ms=doc.modelspace()
    for layer,color in [('PRINTED_CHAIN',4),('CONDITIONAL',30),('P12_DISPUTED',1),('ANNOTATION',7)]:
        doc.layers.add(layer,color=color)
    def label(x,y,txt,size):
        ms.add_text(txt,height=size,dxfattribs={'layer':'ANNOTATION','insert':(x,y)})
    label(-800,965,'993 CARRERA   /   DRAWING PLANE ONLY   /   mm   /   NO TURBO DATUM OR FIT',48)
    label(-800,850,'s increases rearward from drawing zero. Transverse signs are arbitrary. Z omitted.',32)
    label(-800,-940,'P12 depends on disputed diagonal R. Crosses mark reference points. No hole size implied.',32)
    for p in rows:
        x,t=p['s_mm'],p['span_mm']/2
        layer='PRINTED_CHAIN' if p['basis']=='printed chain' else 'P12_DISPUTED' if p['id']=='P12' else 'CONDITIONAL'
        ms.add_line((x,-t),(x,t),dxfattribs={'layer':layer})
        for y in (-t,t):
            ms.add_line((x-10,y),(x+10,y),dxfattribs={'layer':layer})
        label(x+15,t+15 if p['id'] not in ('P12','P20','P22') else -t-60,p['id'],34)
    path=OUT/'993-drawing.dxf'
    doc.saveas(path)
    copy=ezdxf.readfile(path)
    assert copy.units==ezdxf.units.MM and not copy.audit().errors
    for line,row in zip([l for l in copy.modelspace().query("LINE") if l.dxf.start.x==l.dxf.end.x],rows,strict=True):
        assert abs(line.dxf.start.x-row['s_mm'])<1e-7 and abs(line.dxf.end.y-line.dxf.start.y-row['span_mm'])<1e-7

if __name__=='__main__':
    rows,drawing=paper()
    drawing_cad(rows)
    parts=catalogue()
    views,coverage=scan()
    data=dict(drawing=drawing,stations=rows,coverage=coverage,parts=parts,sha256=inputs,
              front_final_candidate=[31,9],rear_final_reference=[31,9],installed_revision=None,
              stabiliser_diameters_mm=dict(front=22,rear=21),suspension_axes=None)
    (OUT/'review.json').write_text(json.dumps(data,indent=2)+'\n')
    html=(OUT/'viewer.html.in').read_text().replace('@@DATA@@',json.dumps(data)).replace('@@VIEWS@@',json.dumps(views,separators=(',',':')))
    assert '@@' not in html
    (OUT/'index.html').write_text(html)
    print(coverage,len(rows),len(parts))
