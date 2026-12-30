"""Keep service features, the repair drawing, and the donor in separate frames."""
import csv
from itertools import product
from math import hypot, sqrt, isclose
import re
import subprocess
import numpy as np
import trimesh as tm
from pxr import Usd, UsdGeom
from references import OUT, check, write_csv

def drawing_offsets(rows):
    # Workshop 5-9 gives direct and projected centre distances, each ±3 mm.
    # Height magnitudes follow from the two readings without choosing a Z sign.
    offsets=[]
    points={p['point']:p for p in rows}
    for label,a,b,direct,plan in [
            ('N','P3','P18',1199,1195),('P','P19','P22',1689,1654),
            ('R','P12','P22',1447,1414),('S','P13','P14',1143,1122),
            ('T','P13','P22',1372,1344)]:
        start,end=points[a],points[b]
        ds=end['drawing_s_mm']-start['drawing_s_mm']
        transverse=(start['span_mm']+end['span_mm'])/2
        drawn=hypot(ds,transverse)
        assert abs(drawn-plan)<=3
        dz=sqrt(direct**2-plan**2)
        low=sqrt(max(0,(direct-3)**2-(plan+3)**2))
        high=sqrt((direct+3)**2-(plan-3)**2)
        assert low<=dz<=high and isclose(hypot(plan,dz),direct)
        offsets.append(dict(label=label,start=a,end=b,direct_mm=direct,horizontal_mm=plan,
            tolerance_each_mm=3,drawing_run_mm=ds,opposite_side_across_mm=transverse,
            drawing_plan_mm=drawn,abs_dz_mm=dz,abs_dz_min_mm=low,abs_dz_max_mm=high,
            signed_dz_mm=None,turbo_xyz_mm=None))
    write_csv('mount-offsets.csv',offsets)
    return offsets

def repair_plan(rows,offsets):
    import ezdxf
    old=OUT.parent/'993-turbo-chassis-20261227/993-drawing.dxf'
    check(old,'6e87b4417936b0ba39524139dd4fab53d2b61a853ef59314f88a883239d6624c')
    doc=ezdxf.readfile(old)
    doc.layers.get('P12_DISPUTED').rename('R_FROM_WORKSHOP')
    for item in doc.modelspace():
        d=item.dxf
        if item.dxftype()=='TEXT' and d.text.startswith('P12 depends'):
            d.text='R = P12 to P22 (workshop 5-9). P17 span 1008. Crosses are reference marks only.'
        if item.dxftype()=='LINE' and d.layer=='PRINTED_CHAIN' and 3016<=d.start.x<=3036:
            assert abs(d.start.y)==503 and abs(d.end.y)==503
            d.start=(d.start.x,d.start.y*504/503)
            d.end=(d.end.x,d.end.y*504/503)
    points={p['point']:p for p in rows}
    for q in offsets:
        layer='PLAN_'+q['label']+'_'+q['start']+'_'+q['end']
        doc.layers.add(layer,color=4)
        a,b=points[q['start']],points[q['end']]
        doc.modelspace().add_line((a['drawing_s_mm'],a['span_mm']/2),
                                  (b['drawing_s_mm'],-b['span_mm']/2),dxfattribs={'layer':layer})
    dest=OUT/'993-reference.dxf'
    doc.saveas(dest)
    copy=ezdxf.readfile(dest)
    assert copy.units==4 and not copy.audit().has_errors
    checks=[e.dxf for e in copy.modelspace().query('LINE') if e.dxf.layer.startswith('PLAN_')]
    assert len(checks)==len(offsets)
    for e,q in zip(checks,offsets):
        assert isclose(e.start.distance(e.end),q['drawing_plan_mm'])
    for row in rows:
        if row['drawing_s_mm'] is None: continue
        lines=[e.dxf for e in copy.modelspace().query('LINE') if isclose(e.dxf.start.x,row['drawing_s_mm'])
               and isclose(e.dxf.end.x,row['drawing_s_mm'])]
        assert len(lines)==1 and isclose(lines[0].end.y-lines[0].start.y,row['span_mm'])

def drawing():
    spans=OUT.parent/'993-turbo-20261227/manual-spans.csv'
    stations=OUT.parent/'993-turbo-chassis-20261227/drawing-stations.csv'
    check(spans,'25e2e2724a9ae4e65023d2d023eaae404d25d2b386c6e33f4e3e0e674b28264a')
    check(stations,'0d3b2bbe806ccbeda5532af3999a20d527eaf29dccff5caffe1bb7ab9e4a91c2')
    with spans.open() as f:
        byid={p['point'][4:]:p for p in csv.DictReader(f)}
    with stations.open() as f:
        pos={p['id']:p for p in csv.DictReader(f)}
    # Visually transcribed from workshop III, PDF pp.36–38. These holes do not locate axes.
    limits=[
        ('P3',670,.5,'M12 × 1.5'),('P4',869,2,'reference bore'),
        ('P5',770,2,'M12 × 1.5'),('P6',204,2,'M10'),
        ('P12',278,1,'M10'),('P13',935,1.5,'M12 × 1.5'),('P14',973,1.5,'M12 × 1.5'),
        ('P15',893.4,1.5,'reference bore'),('P16',748,1,'reference bore'),
        ('P17',1008,1,'M8'),('P18',1330,1,'reference bore'),('P19',1236,1,'reference bore'),
        ('P22',640,1,'reference bore')]
    rows=[]
    for key,span,tol,hole in limits:
        record=byid[key]
        assert float(record['span_mm'])==(1006 if key=='P17' else span)
        assert float(record['tolerance_mm'])==tol
        p=pos.get(key,{})
        rows.append(dict(point=key,feature=record['feature'],hole=hole,span_mm=span,tolerance_mm=tol,
                         drawing_s_mm=float(p['s_mm']) if p else None,
                         drawing_s_min_mm=float(p['min_mm']) if p.get('min_mm') else None,
                         drawing_s_max_mm=float(p['max_mm']) if p.get('max_mm') else None,
                         drawing_half_span_mm=span/2,
                         basis='R via P22' if key=='P12' else p.get('basis','span only'),
                         turbo_xyz_mm=None,axis=None))
    # The opposing-side R and T diagonals share P22. Use horizontal lengths.
    def run(h,a,b):
        return sqrt(h*h-((a+b)/2)**2)
    gap=run(1414,278,640)-run(1344,935,640)
    assert isclose(float(pos['P13']['s_mm'])-float(pos['P12']['s_mm']),gap,abs_tol=1e-6)
    diagonal=hypot(590.6,(935+973)/2)
    assert abs(diagonal-1122)<3
    dz=sqrt(1143**2-diagonal**2)
    assert abs(float(pos['P14']['s_mm'])-float(pos['P13']['s_mm'])-590.6)<1e-6
    # P and R share P22. Vary its width only once in each combination.
    jack_gap=run(1654,1236,640)-run(1414,278,640)
    assert isclose(jack_gap,float(pos['P12']['s_mm'])-float(pos['P19']['s_mm']))
    limits_pr=[run(p,w19,w22)-run(r,w12,w22) for p,r,w19,w12,w22 in
               product([1651,1657],[1411,1417],[1235,1237],[277,279],[639,641])]
    assert 17.36<min(limits_pr)<jack_gap<max(limits_pr)<32.38
    offsets=drawing_offsets(rows)
    repair_plan(rows,offsets)
    write_csv('mounts.csv',rows)
    return dict(scope='993 Carrera repair drawing, Turbo transfer unverified',pairs=rows,offsets=offsets,
                P12_aft_of_P19_mm=jack_gap,P12_aft_of_P19_limits_mm=[min(limits_pr),max(limits_pr)],
                P12_forward_of_P13_mm=gap,P13_P14_plan_diagonal_mm=diagonal,
                P13_P14_unsigned_height_mm=dz,body_to_vehicle=None)

def carrier_surface(v,ids,patch):
    # Exploratory windows around four visible raised features in this 964 crop.
    # No body plane or nominal part size enters the patch statistic.
    pts=v[ids].astype(float)
    split=np.random.default_rng(993).integers(2,size=len(ids))
    summaries=[]
    for band in (1,2,3):
        for group in ('all',0,1):
            yspans=[]
            means=[]
            for x in (-1736,-1697):
                for y in (-132,144):
                    inside=(pts[:,0]-x)**2+(pts[:,1]-y)**2<18**2
                    if group!='all': inside &= split==group
                    local=pts[inside]
                    subset=local[local[:,2]<=np.percentile(local[:,2],5)+band]
                    assert len(subset)>12
                    means.append(subset.mean(axis=0))
                    if group=='all' and band==2:
                        patch['witnesses'].append(dict(surface_mean_mm=means[-1].tolist(),vertices=len(subset)))
                yspans.append(float(means[-1][1]-means[-2][1]))
            summaries.append(dict(band_mm=band,sample=group,CD_span_mm=yspans[0],EF_span_mm=yspans[1],
                                  row_delta_x_mm=float(np.diff(np.array(means)[:,0].reshape(2,2).mean(axis=1))[0])))
    write_csv('carrier-sensitivity.csv',summaries)
    patch['surface_spacing']=summaries

def scan():
    root=OUT.parents[1]/'twins/964-chassis'
    front=check(root/'front-seating-20261106/review.json','eea8244151cd8a05c82d84f8556b3c4b6da22a3f42f770e98448c4ad0db88134')
    audit=check(root/'fastener-visibility-20261106/findings.json','de360736428d512943a3d3aad5550aad06eb1a4856980c3e14995e910b7f0a54')
    assert front['decision']['active_D_E_hypotheses_withdrawn']
    file=OUT.parent/'993-turbo-20261227/Comparison.usdc'
    check(file,'0763f8336c57556a933c0fff5191ddebb1124edd51d836b0b737b2c522c0241f')
    stage=Usd.Stage.Open(str(file))
    assert UsdGeom.GetStageMetersPerUnit(stage)==.001 and UsdGeom.GetStageUpAxis(stage)=='Z'
    mesh=UsdGeom.Mesh.Get(stage,'/Comparison/Donor964_OpenScan')
    v=np.asarray(mesh.GetPointsAttr().Get())
    f=np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
    assert v.shape==(2400031,3) and f.shape==(4684929,3)
    assert np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get())==3)
    for p in front['observations']:
        assert f[p['original_face_id']].tolist()==p['original_vertex_ids']
    # Recheck the two original four-round neighbourhoods. No circle fit to partial caps.
    for p in audit['candidates']:
        fid=p['observed_seed_original_face_id']
        ids=f[fid]
        for _ in range(4):
            keep=np.zeros(len(v),bool)
            keep[ids]=True
            around=f[keep[f].any(axis=1)]
            ids=np.unique(around)
        assert (len(around),len(ids))==(p['neighborhood_original_faces'],p['neighborhood_original_vertices'])
        assert not p['metric_contact_admitted']
    out=[]
    patches={}
    for label,x0,x1,y0,y1,seeds in [
        ('ScanFront',-360,-60,-438,-53,[574508,537229]),
        ('ScanGear',-1920,-1570,-307,307,[1601878,1618446])]:
        # Whole triangles only, all elevations, original topology and no patch alignment.
        x,y=v[:,:2].T
        inside=(x>=x0)&(x<=x1)&(y>=y0)&(y<=y1)
        selected=np.flatnonzero(inside[f].all(axis=1))
        source,inverse=np.unique(f[selected].ravel(),return_inverse=True)
        patch=tm.Trimesh(vertices=v[source],faces=inverse.reshape(-1,3),process=False)
        assert np.array_equal(source[patch.faces],f[selected])
        assert np.array_equal(patch.vertices,v[source])
        assert set(seeds)<=set(selected.tolist())
        np.save(OUT/(label+'-faces.npy'),selected.astype('<u4'),allow_pickle=False)
        patches[label]=dict(faces=len(selected),witnesses=[dict(face=i,triangle_centroid_mm=v[f[i]].astype(float).mean(0).tolist()) for i in seeds],
                            measured_mounts=None,registration=None)
        if label=='ScanGear': carrier_surface(v,source,patches[label])
        out.append((label,'a0b5c0',patch))
    return patches,out

def axis_study(spec):
    """Local axis distance gauges. Display lengths and station spacing are arbitrary."""
    out=[]
    for end,x,offset,bore,od,width in [
            ('Rear',-122,spec['rear_hypoid_offset_magnitude_mm'],48,68,10),
            ('Front',122,spec['front_hypoid_offset_mm'],40,60,9)]:
        # The local positive normal only illustrates the unsigned separation.
        a=np.array([x,0.,0.])
        b=a+[0,0,offset]
        cross=np.array([0,101,0])
        along=np.array([83,0,0])
        for name,center,unit,color in [('Pinion',b,along,'ffad4c'),('Output',a,cross,'55bcb7')]:
            rod=tm.creation.cylinder(radius=2,segment=[center-unit,center+unit],sections=28)
            out.append(('Gauge'+end+name,color,rod))
        for sign in [-1,1]:
            p=a+[0,sign*61,0]
            ring=tm.creation.annulus(r_min=bore/2,r_max=od/2,segment=[p,p+[0,sign*width,0]],sections=88)
            d=2*np.linalg.norm(ring.vertices[:,[0,2]]-[x,0],axis=1)
            assert np.allclose([d.min(),d.max(),np.ptp(ring.vertices[:,1])],[bore,od,width])
            out.append(('Gauge'+end+'Seal','a4b8c6',ring))
        if end=='Front':
            out.append(('GaugeFrontInputSeal','71bafe',tm.creation.annulus(r_min=12.5,r_max=32.5,
                       segment=[a-[64,0,0],a-[54,0,0]],sections=88)))
    return out

def check_detail(items):
    def one(tag):
        return next(m for name,_,m in items if name==tag)
    for end,want in [('Rear',10),('Front',0)]:
        rods=[one('Gauge'+end+k).vertices for k in ('Pinion','Output')]
        u,v=[np.linalg.eigh(np.cov(r.T))[1][:,-1] for r in rods]
        assert abs(u@v)<1e-6
        actual=abs((rods[0].mean(0)-rods[1].mean(0))@np.cross(u,v))
        assert abs(actual-want)<1e-6
    seals=one('GaugeFrontInputSeal').vertices
    assert np.allclose([np.ptp(seals[:,0]),2*np.linalg.norm(seals[:,1:],axis=1).min(),np.ptp(seals[:,2])],[10,25,65])
    assert {n for n,c,m in items if n.startswith('RearArm')}=={'RearArm'+str(j) for j in range(1,6)}
    for side in (1,-1):
        def vertices(name):
            pts=one(name).vertices
            return pts[side*pts[:,1]>0]
        # The outer cap centres of arm 1 and arm 5 must coincide at the lower joint.
        contact=[]
        for k in ('RearArm1','RearArm5'):
            v=vertices(k)
            r=np.linalg.eigh(np.cov(v.T))[1][:,-1]
            t=v@r*np.sign(r[1])*side
            contact.append(v[np.isclose(t,t.max())].mean(0))
        assert np.linalg.norm(contact[0]-contact[1])<.001
        # The bearing and drop link share the outboard hardware's illustrated eye.
        joint=vertices('RearJointBearing')
        r=np.linalg.eigh(np.cov(joint.T))[1][:,-1]
        t=joint@r*np.sign(r[0])
        eye=joint[np.isclose(t,t.min())].mean(0)
        assert any(np.min(np.linalg.norm(m.vertices-eye,axis=1))<.001 for tag,c,m in items if tag=='RearDropLink')

def shaft_references(rows):
    src=OUT/'sources'
    check(src/'shaft-references.csv','75fd385c0001c1763f81a246691b3a3c6b4e60e40d161161967e0861b7f6b676')
    check(src/'gkn.pdf','b6f1f3159ce716cff22e26ff3b6d2625d828606f14675368ff01dcae9961e160')
    check(src/'porsche-atk.pdf','1ce7f4a5cd095f65fbd8d87faeb63202be085c8f68869dba8271d441bd559a57')
    check(src/'atk.pdf','2a9ea08eee7568684366aa5a721fca55ec42671b527b7fe4a6341cb6178f8962')
    def page(name,n):
        text=subprocess.check_output(['pdftotext','-q','-layout','-f',str(n),'-l',str(n),str(src/name),'-'],text=True)
        return ' '.join(text.split())
    with (src/'shaft-references.csv').open() as f:
        refs=list(csv.DictReader(f))
    for r in refs:
        r['catalogue_length_mm']=float(r['catalogue_length_mm'])
        if r['explicit_oe']:
            assert any(p['role']==r['axle']+' shaft' and p['number']==r['explicit_oe'] for p in rows)
        else:
            r['explicit_oe']=None
    turbo=page('gkn.pdf',387).split('3.6 Turbo 4 (300 kW)')[1].split('3.6 Turbo GT2')[0]
    assert '03.95 - 09.97' in turbo and '302361 l Joint w. Shaft l L/R l R' in turbo
    assert '25 l L:'+str(refs[3]['catalogue_length_mm']) in turbo
    assert '302372 l Joint' in turbo and 'A:26/F:25/ABS:48' in turbo
    for name,n in [('porsche-atk.pdf',214),('atk.pdf',86)]:
        old,new=page(name,n).split('2 964 421 012 AX')
        assert '1401MM' in old and '964.421.012.21' in old
        assert '964.421.012.24' in new and '1401MM' not in new
    return dict(shaft_references=refs,front_outer_joint=dict(part='GKN 302372',
                external_teeth=26,internal_gaps=25,abs_teeth=48),
                central_tube=dict(parts=['964 421 012 24','964 421 012 AX'],
                shared_c4_wall_reference_mm=2.5,source='Service Information 1995 §3903 via PET 301-10',
                confirmed_turbo_wall_mm=None,excluded_1401_mm_core='964.421.012.21',
                inner_shaft_length_mm=None,flange_separation_mm=None))

def verify(vehicle,wheels,rows):
    manifest=OUT/'review/sources.sha256'
    check(manifest,'cdc2526eb444355209cc2d236846f8f476983c86ddc2d5a5b2285c3af7f074c2')
    for line in manifest.read_text().splitlines():
        sha,source=line.split('  ')
        check(OUT/source,sha)
    ti=subprocess.check_output(['pdftotext','-layout',str(OUT/'review/TI7-16.pdf'),'-'],text=True)
    assert all(t in ti for t in ('911 Turbo (993)','993.333.073.04','993.333.051.39','21°','without tension'))
    jl=' '.join(re.sub('<[^>]*>',' ',(OUT/'review/jl.html').read_text().replace('&nbsp;',' ')).split())
    assert '911 TURBO (993)' in jl and all(side+' Camber -0.5 -0.2' in jl for side in ['FL','FR'])
    assert [round(x/60,1) for x in (-30,-10)]==[-.5,-.2]
    assert [w['bar_mm'] for w in wheels]==[22,21] and wheels[0]['camber_minutes']==-20
    assert vehicle['transmission']['teeth_forward']==[[42,11],[43,20],[39,25],[40,33],[36,37],[30,40]]
    vehicle['transmission'].update(reverse_teeth=[40,14],rear_hypoid_offset_magnitude_mm=10,
        rear_offset_direction=None,front_hypoid_offset_mm=0,centring_pin_diameter_length_mm=[12,14],
        pin_projection_mm=[5,5.5],tube_length_mm=None,tube_od_mm=None,axle_shaft_lengths_mm=None)
    vehicle['transmission']['catalogue']=shaft_references(rows)
    data,patches=scan()
    return dict(drawing=drawing(),donor=data,front_camber_reference_minutes=-20,front_tolerance_minutes=10,
        max_front_difference_minutes=10,actual_alignment=None,
        rear_link='993 333 073 04, anti-roll bar to strut joint bearing, TI 7/16 replacement'),patches
