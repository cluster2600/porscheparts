"""993 GT body and interior packaging. Car coordinates and trial dimensions in mm."""
import csv
import hashlib
import subprocess
from pathlib import Path
import os

import numpy as np
import trimesh as tm
from pxr import UsdGeom as G
from build import attr

ROOT=Path(__file__).resolve().parent
PET=Path(os.environ['TWIN_993_PET'])
PAGES={364:'993 503 031 02',367:'993 503 087 00',369:'993 503 901 02',380:'993 505 011 00',
       388:'Bumper reinforcement',394:'993 511 010 31',397:'993 512 010 00',404:'993 512 511 00',
       410:'993 531 005 02',450:'Seat rail support',494:'Sound absorber',648:'993 631 031 00',670:'993 645 506 00'}
def inputs():
    assert hashlib.sha256(PET.read_bytes()).hexdigest()=='b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa'
    for page,mark in PAGES.items():
        assert mark in subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(PET),'-'],text=True)

def read(stage,name):
    g=G.Mesh.Get(stage,'/Turbo/'+name)
    assert set(g.GetFaceVertexCountsAttr().Get())=={3}
    v=np.array(g.GetPointsAttr().Get(),float)
    T=np.asarray(G.XformCache(0).GetLocalToWorldTransform(g.GetPrim()))
    return tm.Trimesh((v@T[:3,:3]+T[3,:3])*1000,np.asarray(g.GetFaceVertexIndicesAttr().Get()).reshape(-1,3),process=False)

def lining(m,ids,t):
    # Use continuous normals from the complete body at the boundaries.
    idx,faces=np.unique(m.faces[ids],return_inverse=True)
    f=faces.reshape(-1,3)
    edge=np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    _,pick,count=np.unique(np.sort(edge,axis=1),axis=0,return_index=True,return_counts=True)
    a,b=edge[pick[count==1]].T
    k=len(idx)
    v=m.vertices[idx]; n=m.vertex_normals[idx]
    points=np.vstack([v-1.5*n,v-(1.5+t)*n])
    faces=np.vstack([f,(f+k)[:,::-1],np.c_[b,a,a+k],np.c_[a+k,b+k,b]])
    out=tm.Trimesh(points,faces,process=False)
    assert out.is_watertight and out.is_winding_consistent and out.volume>0
    return out

def panels(stage):
    m=read(stage,'Exterior/body')
    assert m.is_volume and len(m.vertices)==170980 and np.allclose(m.bounds[1],[923,896,1260],atol=1.)
    x,y,z=m.triangles_center.T
    mask={q.GetName():np.asarray(G.Subset(q).GetIndicesAttr().Get()) for q in stage.GetPrimAtPath('/Turbo/Exterior/body').GetChildren()}
    used=np.concatenate(list(mask.values()))
    assert len(np.unique(used))==len(used)
    painted=(np.asarray(G.Mesh.Get(stage,'/Turbo/Exterior/body').GetDisplayColorAttr().Get())[m.faces,0]>.35).all(1)
    free=painted.copy();free[used]=False
    mask['Doors']=np.flatnonzero(free&(x>-1650)&(x<-590)&(abs(y)>740)&(z<740)&(z>271))
    assert (m.face_normals[mask['Doors'],1]*np.sign(y[mask['Doors']])>.6).mean()>.97
    for key,subset in [('Roof','SlickRoof'),('Quarters','RearQuarters'),('Spoiler','StockSpoiler'),
                       ('FrontWings','FrontWings'),('Bonnet','Bonnet'),('Doors','Doors')]:
        ids=mask[subset]
        if key in ('Quarters','FrontWings','Doors'):
            for side,tag in ((1,'Left'),(-1,'Right')):
                yield key,tag,m,ids[side*y[ids]>0]
        else:yield key,'Centre',m,ids

def box(center,dims):
    return tm.creation.box(dims).apply_translation(center)

def strut(a,b,w,h):
    vec=np.subtract(b,a)
    m=tm.creation.box([w,h,np.linalg.norm(vec)])
    return m.apply_transform(tm.geometry.align_vectors([0,0,1],vec)).apply_translation(np.mean([a,b],axis=0))

def ring(a,b,r,R):
    return tm.creation.annulus(r,R,segment=[a,b],sections=40)

def can(a,b,r):
    return tm.creation.cylinder(r,segment=[a,b],sections=40)

def group(items):
    return tm.util.concatenate(items)

def install(b):
    dark='47535c'; carbon='354449'; silver='9ba9b0'; felt='85837a'
    for key,tag,body,faces in panels(b.stage):
        th={'Doors':1.8 if b.alternate else .85,'Bonnet':1.6 if b.alternate else 1.1}.get(key,1.5)
        color=carbon if key not in ('Doors','Bonnet') or b.alternate else silver
        panel=lining(body,faces,th)
        area=body.area_faces[faces].sum()/1e6
        p=b.mesh(key,tag+'Backing',panel,color)
        attr(p,'templateAreaM2',float(area))
        attr(p,'trialGaugeMm',float(th))
        assert abs(panel.volume/(area*th*1e6)-1)<.04
    for key in ('Roof','Quarters','Spoiler','Bonnet','FrontWings','Doors'):
        spec={
            'Roof':('Smooth roof cassette','Cantrails, screen flanges and transverse headers','Rollover, adhesive durability and drain paths'),
            'Quarters':('Separate Turbo widebody returns','B pillars, sill flanges, arches and rear panel','Arch sweep, glass flange and seam continuity'),
            'Spoiler':('Fixed profile with twin lid stays','Deck frame, grille, heat shield and intercooler seals','Lift loads and seal compression'),
            'Bonnet':('Front lid and diagonal stiffeners','Hinges, secondary catch and latch support','Actual RS revision, lock geometry and stiffness'),
            'FrontWings':('Painted arch pair','Wing joining plates, valance, lamp buckets and fuel flap','Wheel trajectory and service cutouts'),
            'Doors':('Paired skins, protection bars and end pads','A pillar hinges, beam ends and B pillar strikers','Crash response, glass travel, seals and latch retention')
        }[key]
        mat='Painted composite study'
        if key=='Doors':mat='Carbon and aramid street option with beams' if b.alternate else 'Steel door reference with beams'
        if key=='Bonnet':mat='Composite alternative' if b.alternate else 'Aluminium RS candidate'
        b.info(key,spec[0],mat,spec[1],'Derived conformal skins with area, gauge and axle reaction sensitivity.',spec[2])
    # The lid frame is left open over the reference grille and beneath the fixed spoiler.
    for sign,tag in ((1,'Left'),(-1,'Right')):
        rail=[(-3090,460*sign,699),(-2970,460*sign,751),(-2800,460*sign,795),(-2660,460*sign,852)]
        b.mesh('Decklid',tag+'Rail',group([strut(a,c,24,16) for a,c in zip(rail,rail[1:])]),carbon)
        b.mesh('Spoiler',tag+'Stay',strut((-2970,460*sign,761),(-2920,460*sign,799),15,21),dark)
        b.mesh('Bonnet',tag+'Brace',group([strut((-393,sign*355,805),(62,sign*270,744),14,12),
            strut((62,sign*270,744),(553,sign*65,635),14,12)]),carbon if b.alternate else silver)
        y=sign*763
        b.mesh('Doors',tag+'IntrusionTube',ring((-1530,y,458),(-673,y,549),13,16),dark)
        b.mesh('Doors',tag+'EndPads',group([box([-1550,y,458],[40,38,95]),box([-653,y,549],[40,38,95])]),silver)
        # Four side cheeks, two pivot centres and two synchronizer tubes across the seat pair.
        y=sign*350
        pivot=-1215
        for edge in (-1,1):
            d=y+edge*221
            label=tag+('Outer' if sign==edge else 'Inner')
            b.mesh('FrontSeats',label+'Cheek',strut((pivot,d,430),(-1020,d,294),7,34),dark)
            b.mesh('FrontSeats',label+'Recliner',ring((pivot,d-9,430),(pivot,d+9,430),9,32),silver)
        b.mesh('FrontSeats',tag+'ReclineAxis',ring((pivot,y-232,430),(pivot,y+232,430),5,9),dark)
        # Interior trim substrates and pads. Divider planes are trial only.
        b.mesh('TrimSupports',tag+'Card',box((-1100,sign*728,528),(1000,3,446)),carbon)
        b.mesh('TrimSupports',tag+'Floorboard',box((-684,sign*362,204),(496,510,5)),dark)
        b.mesh('TrimSupports',tag+'ConsoleSide',box((-1110,sign*105,290),(864,3,86)),carbon)
        b.mesh('Acoustics',tag+'FloorFibre',box((-962,sign*365,197),(1020,500,8)),felt)
        b.mesh('Acoustics',tag+'QuarterFibre',box((-1800,sign*650,585),(274,18,306)),felt)
        # Sealed shallow speaker baskets fit between door card and the impact bar.
        y=sign
        b.mesh('Audio',tag+'Midbass',group([ring((-832,y*730,384),(-832,y*750,384),63,71),
            can((-832,y*750,384),(-832,y*772,384),41)]),dark)
        b.mesh('Audio',tag+'Cone',
            tm.creation.revolve([(0,0),(26,0),(63,-20),(63,-18),(26,2),(0,2),(0,0)],sections=36)
            .apply_transform(tm.transformations.rotation_matrix(-sign*np.pi/2,[1,0,0])).apply_translation([-832,sign*750,384]),'292f35')
        b.mesh('Audio',tag+'Tweeter',can((-726,y*730,665),(-726,y*763,665),21),dark)
        # Derive support alignment from the existing optical plane.
        ref=read(b.stage,'Trim/Reflector')
        v=ref.vertices[sign*ref.vertices[:,1]>0]
        normal=np.linalg.eigh(np.cov(v.T))[1][:,0]
        if normal[0]<0:normal*=-1
        assert abs(normal[1])<.001 and .89<normal[0]<.92
        c=v.mean(0)
        def point(d):return c-normal*d
        b.mesh('LampCarriers',tag+'Bucket',group([ring(point(112),point(46),70,73),
            ring(point(112),point(109),30,70),ring(point(46),point(43),70,91)]),silver)
        b.mesh('LampCarriers',tag+'AdjusterSleeves',group([ring(point(78)+r,point(46)+r,3,5)
            for r in [np.array([0,81,0]),np.array([0,-81,0]),81*np.cross(normal,[0,1,0])]]),dark)
    b.mesh('TrimSupports','ParcelBoard',box((-2025,0,760),(218,1100,4)),carbon)
    b.mesh('Acoustics','ParcelFibre',box((-2025,0,748),(218,1070,18)),felt)
    b.mesh('Audio','Amplifier',group([box((-1988,0,722),(120,210,26))]+
        [box((-1988,y,705),(115,3,8)) for y in range(-96,97,12)]),dark)
    for tag,x,h in [('Leading',-2660,852),('Trailing',-3090,699)]:
        b.mesh('Decklid',tag+'Sill',box((x,0,h),(21,920,14)),carbon)
    for tag,sign,nodes in [('Front',1,[787,786,784,778,762,722,660]),('Rear',-1,[-3180,-3180,-3177,-3170,-3160,-3140,-3096])]:
        # Two thin face members and a pair of webs trace a swept box section.
        points=[(nodes[abs(i)],i*100,414) for i in range(-6,7)]
        beam=[]
        for a,c in zip(points,points[1:]):
            vec=np.subtract(c,a)
            rot=tm.transformations.rotation_matrix(np.arctan2(-vec[0],vec[1]),[0,0,1])
            center=np.mean([a,c],axis=0)
            for x,z,w,h in [(-24,0,3,65),(24,0,3,65),(0,31,45,3),(0,-31,45,3)]:
                beam.append(box([x,0,z],[w,np.linalg.norm(vec),h]).apply_transform(rot).apply_translation(center))
        b.mesh('Beams',tag+'Reinforcement',group(beam),carbon)
        x=nodes[4]-sign*26
        b.mesh('Beams',tag+'AbsorberPair',group([ring((x,y,414),(x-sign*147,y,414),24,29) for y in [-400,400]]),silver)
    for key,paths in {'FrontSeats':['Cabin/SeatsLeather','Cabin/SeatsSquabs','Cabin/SeatsBases','Cabin/ReclineRelease'],
                      'LampCarriers':['Trim/Headlight','Trim/Reflector'],'Spoiler':['Trim/RearMetalGrille'],
                      'Doors':['Trim/PaintHandle','Cabin/CardsLeather']}.items():
        for path in paths:b.link(key,'/Turbo/'+path)
    b.info('Decklid','Open lid frame beneath the tea tray','Carbon and aramid trial','Hinge rail, latching rail, stays and grille aperture','Measures clear opening in plan and screens external shell overlap.','Exact lid perimeter, hinges, latch and shields')
    b.info('FrontSeats','Paired hollow recline axes, bushes and cheeks','Metal joint study under matching upholstery','Backrest to seat base, sliding rails, floor and restraints','Samples forward folding against dashboard and steering obstacles.','Seat pivot and rail patterns, release geometry, access and restraint test')
    b.info('LampCarriers','Paired return buckets and three aiming sleeves per lamp','Light alloy trial','Reflector, mounting frame, adjusters and service access','Follows the two inherited reflector axes and screens for body contact.','Aiming travel, vibration response, temperature and beam pattern')
    b.info('TrimSupports','Door card backing pair, detachable floorboards, tunnel sides and shelf','Composite under original upholstery','Retained trim, floor, tunnel, rear body and belt paths','Screens internal envelope and reports occupied bounds.','Fasteners, flammability, padding and airbag clearances')
    b.info('Acoustics','Floor, rear quarter and parcel absorber pads','TAI3047 fibre study','Underlay and moisture barrier, shelf, rear trim','Calculates fibre mass from nominal basis weight and cut area.','Installed compression, moisture, heat and measured cabin noise')
    b.info('Audio','Two midbass baskets and cones, tweeters and finned amplifier','Concealed audio package','Door cards, rear shelf, power and signal branches','Estimates DC load for three assumed audio output levels.','Enclosure, impedance, thermal reserve, fuse and service access')
    b.info('Beams','Front and rear swept box sections with crush tube pairs','Composite reinforcement study and metal tubes','Cover, beam, impact tubes and body rails','Checks model bounds and shell crossings only.','Crash response, actual tube and rail interfaces and mandatory review')

def check():
    """Inspect serialized meshes in the live stage independently of the construction arrays."""
    import fcl,sys
    from build import Builder,source
    sys.path.insert(0,str(ROOT.parent/'993-turbo-mounts-20261230'))
    from clash import Surface
    inputs()
    def obj(m):return Surface(m.vertices,m.faces).obj
    def contact(a,b):return bool(fcl.collide(a,b,fcl.CollisionRequest(),fcl.CollisionResult()))
    def save(name,rows):
        with (ROOT/('shell_'+name+'.csv')).open('w',newline='') as stream:
            w=csv.DictWriter(stream,fieldnames=rows[0].keys())
            w.writeheader(); w.writerows(rows)
    parts=[]; masses=[]; reference=None; joins=[]
    for alt in (False,True):
        s=source();builder=Builder(s,alternate=alt)
        body=read(s,'Exterior/body')
        envelope=obj(body)
        install(builder)
        assert len(builder.records)==13 and len(builder.new)==58
        group_objects={}
        for p,k in builder.new.items():
            q=read(s,p[7:])
            node=s.GetPrimAtPath(p)
            candidate=obj(q)
            isect=contact(candidate,envelope)
            for prior,other in group_objects.items():
                if contact(candidate,other):
                    systems={k,builder.new[prior]}
                    if len(systems)==1:role='assembly'
                    elif systems=={'Decklid','Spoiler'}:role='lid to stay'
                    elif systems in ({'Doors','FrontWings'},{'Quarters','Spoiler'}):role='adjacent panel edges'
                    else:role='unclassified'
                    joins.append(dict(alternative=int(alt),a=prior,b=p,context=role,verified_interface=None))
            group_objects[p]=candidate
            if isect:print('Body surface crossing',p)
            assert q.is_volume, p
            parts.append(dict(alternative=int(alt),id=k,path=p,triangles=len(q.faces),
              min_mm=' '.join(f'{x:.2f}' for x in q.bounds[0]),max_mm=' '.join(f'{x:.2f}' for x in q.bounds[1]),
              body_crossing=int(isect),physical_clearance_mm=None))
            area=node.GetAttribute('study:templateAreaM2').Get()
            if area is not None:
                t=node.GetAttribute('study:trialGaugeMm').Get()
                assert abs(q.volume/(area*t*1e6)-1)<.04
                density={'Doors':7850,'Bonnet':2700}.get(k,1550) if not alt else 1550
                kg=area*t*density/1000
            elif k=='Acoustics':
                t=8 if 'Floor' in p else 18
                area=q.volume/(t*1e6)
                density=315/t
                kg=area*.315
            else:continue
            x=q.center_mass[0];rear=-kg*x/2272
            masses.append(dict(alternative=int(alt),id=k,name=node.GetName(),area_m2=round(area,6),trial_thickness_mm=t,
                density_kg_m3=density,skin_or_pad_kg=round(kg,6),moment_arm_mm=round(x,3),front_kg=round(kg-rear,6),rear_kg=round(rear,6),
                measured_assembly_kg=None))
        if not alt:reference=s
    save('parts',parts); save('layers',masses); save('joins',joins)
    assert all(r['context']!='unclassified' for r in joins)
    assert all(x['body_crossing']==0 for x in parts)
    print('Pairwise shell contacts',len(joins))
    assert len(masses)==28
    assert np.isclose(sum(r['area_m2'] for r in masses if not r['alternative'] and r['id']=='Acoustics'),
                      (1020*500*2+274*306*2+218*1070)/1e6,atol=1e-5)
    assert all(np.isclose(r['front_kg']+r['rear_kg'],r['skin_or_pad_kg'],atol=.000002) for r in masses)
    assert all(np.isclose(r['rear_kg']*(-2272),r['moment_arm_mm']*r['skin_or_pad_kg'],atol=.01) for r in masses)
    folded=[]
    obstacles=['DashShell','ControlsRim','ControlsPad','SeatsRear','SeatsRearPads']
    fixed={name:obj(read(reference,'Cabin/'+name)) for name in obstacles}
    pieces=[q for key in ('SeatsLeather','SeatsSquabs','SeatStitch','ReclineRelease')
            for q in read(reference,'Cabin/'+key).split(only_watertight=False) if q.bounds[1,2]>475]
    for side,sign in (('L',1),('R',-1)):
        back=group([q for q in pieces if q.centroid[1]*sign>0])
        assert len(back.faces)>2000
        pivot=np.array([-1215.,350.*sign,430.])
        for angle in range(0,61,2):
            xf=tm.transformations.rotation_matrix(np.radians(angle),[0,1,0],point=pivot)
            moved=back.copy().apply_transform(xf)
            assert np.allclose(np.linalg.norm(moved.vertices-pivot,axis=1),np.linalg.norm(back.vertices-pivot,axis=1))
            test=obj(moved)
            for name,other in fixed.items():
                gap=fcl.distance(test,other,fcl.DistanceRequest(),fcl.DistanceResult())
                assert np.isfinite(gap)
                folded.append(dict(side=side,forward_fold_deg=angle,against=name,gap_mm=round(max(0.,gap),4),
                                   mesh_contact=int(gap<=.001),verified_limit_deg=None))
    assert len(folded)==310 and not any(r['mesh_contact'] for r in folded if r['forward_fold_deg']<50)
    assert any(r['mesh_contact'] and r['side']=='L' and r['against']=='ControlsRim' and r['forward_fold_deg']==50 for r in folded)
    assert not any(r['mesh_contact'] for r in folded if r['side']=='R')
    save('fold',folded)
    print('First contact samples',[(side,min((x['forward_fold_deg'] for x in folded if x['side']==side and x['mesh_contact']),default=None)) for side in 'LR'])
    print('Pad mass',sum(r['skin_or_pad_kg'] for r in masses if r['id']=='Acoustics' and not r['alternative']))
    lid=[read(reference,x['path'][7:]) for x in parts if not x['alternative'] and x['id']=='Decklid']
    left,right,lead,tail=lid
    width=left.bounds[0,1]-right.bounds[1,1]
    length=lead.bounds[0,0]-tail.bounds[1,0]
    assert min(width,length)>0
    print('Open lid frame in projection, mm',width,length)
    audio=[dict(nominal_output_W=w,terminal_V=v,efficiency=.8,assumed_idle_W=4.,input_A=round((w/.8+4.)/v,3),
                 verified_fuse_A=None) for w in (0,30,90) for v in (12.,14.)]
    assert all(abs((r['input_A']*r['terminal_V']-4)*.8-r['nominal_output_W'])<.01 for r in audio)
    save('audio',audio)

if __name__=='__main__':check()
