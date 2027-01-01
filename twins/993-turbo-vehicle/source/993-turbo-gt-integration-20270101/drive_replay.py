"""Independent fit and speed checks against the source stage and Porsche PET. No hardware limits."""
import csv, hashlib, json, subprocess
from pathlib import Path
import os
from build import Builder, source, PRE, ROOT, HERE
from drive import install, E, R, source_mesh, X, Y, Z
import math
from pxr import UsdGeom as G
import numpy as np
import trimesh as tm

def rows(path):
    with path.open() as f:return list(csv.DictReader(f))

def save(name,rows):
    with (HERE/('drive_'+name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader()
        w.writerows({k:round(v,7) if isinstance(v,float) else v for k,v in row.items()} for row in rows)

def matrix(s,path,t):
    return np.array(G.Xformable(s.GetPrimAtPath(path)).GetLocalTransformation(t))

def gap(m,n):
    c=tm.collision.CollisionManager()
    c.add_object('outer',m)
    return c.min_distance_single(n)

def inside(m,p):
    a,b,c=(m.triangles-p).transpose(1,0,2)
    a,b,c=[v/np.linalg.norm(v,axis=1)[:,None] for v in (a,b,c)]
    angles=np.arctan2((a*np.cross(b,c)).sum(1),1+(a*b+b*c+c*a).sum(1))
    return abs(abs(angles.sum())-2*np.pi)<1e-4

def rollcheck(s):
    stats=[]
    for t in range(601):
        angle=[];residual=0.
        for side in 'LR':
            link=matrix(s,ROOT+'/RollBar/DropLink'+side,t)
            lever=matrix(s,ROOT+'/RollBar/Lever'+side,t)
            arm=matrix(s,R+'Front'+side+'FrontLeg',t)
            target=arm[3,:3]*1000+.44*arm[2,:3]
            upper=lever[3,:3]*1000+87.5*lever[2,:3]
            residual=max(residual,np.linalg.norm((upper+target)/2-link[3,:3]*1000))
            angle.append(math.atan2(lever[2,2],-lever[2,0]))
        assert residual<1e-6
        stats.append(dict(frame=t,left_deg=math.degrees(angle[0]),right_deg=math.degrees(angle[1]),
                          twist_deg=math.degrees(angle[0]-angle[1]),centre_error_mm=residual,
                          J_mm4=math.pi/32*(25.4**4-19.4**4),verified_wheel_rate=None))
    assert max(abs(row['twist_deg']) for row in stats[440:])<1e-6
    save('roll',stats)

def wheelcheck(s,alternate):
    results=[]
    for corner in ('FrontL','FrontR','RearL','RearR'):
        path=R+corner+'/'
        tw=source_mesh(s,path+'RimTwists')
        pieces=tw.split(only_watertight=False)
        assert len(pieces)==(7 if alternate else 12)
        walls=[]
        for outer,inner in zip(pieces[2:7],pieces[7:]):
            assert outer.volume>0 and inner.volume<0 and inside(outer,inner.vertices[0])
            walls.append(gap(outer,inner))
            assert walls[-1]>0
        pads=source_mesh(s,path+'PadSet'+corner)
        rotor=source_mesh(s,path+'BrakeRotor')
        g=gap(pads,rotor)
        assert abs(g-.25)<.002
        parts=tm.util.concatenate([tw,source_mesh(s,path+'RimBarrel'),source_mesh(s,path+'RimLip')])
        points=source_mesh(s,path+'RimNuts').vertices
        axis=np.linalg.svd(points-points.mean(0))[-1][-1]
        parts.apply_translation(-points.mean(0))
        parts.density=(1800 if alternate else 2700)*1e-9
        results.append(dict(construction='solid_Mg' if alternate else 'hollow_Al',corner=corner,
           signed_volume_l=parts.volume/1e6,density_kg_m3=parts.density*1e9,gross_proxy_kg=parts.mass,
           proxy_axis_kg_m2=axis@parts.moment_inertia@axis*1e-6,
           cavities=len(walls),min_shell_distance_mm=min(walls) if walls else None,pad_gap_mm=g,
           measured_wheel_mass_kg=None,verified_mass_saving_kg=None))
    return results

def linkage(s):
    rows=[]
    for side in 'LR':
        corner=R+'Front'+side
        for link in ['TieRod','RearLeg','Damper']+['Arm'+str(i) for i in range(1,6)]:
            wheel=corner if not link.startswith('Arm') else R+'Rear'+side
            e=-1 if link=='Damper' else 1
            errors=[]; lengths=[]
            for t in range(601):
                W=matrix(s,wheel,t); L=matrix(s,wheel+link,t)
                end=L[3,:3]*1000+e*L[2,:3]
                if t==0:start=end
                errors.append(np.linalg.norm(start@W[:3,:3]+W[3,:3]*1000-end))
                lengths.append(np.linalg.norm(L[2,:3])*2)
            assert max(errors)<.001
            rows.append(dict(corner=wheel.split('/')[-1],link=link,poses=601,max_endpoint_delta_mm=max(errors),
                             min_length_mm=min(lengths),max_length_mm=max(lengths),verified_compliance=None))
    save('links',rows)

def transforms(manager,values):
    for name,T in values.items():
        M=T.T.copy()
        M[:3,3]*=1000
        manager.set_transform(name,M)

def tyrecheck(s):
    out=[]
    for side in 'LR':
        wheel=R+'Front'+side
        tyre=tm.collision.CollisionManager()
        tyre.add_object('tyre',source_mesh(s,wheel+'/TyreWall'))
        for name in ['HollowBar','Lever'+side,'DropLink'+side]:
            path=ROOT+'/RollBar/'+name
            obj=tm.collision.CollisionManager()
            obj.add_object(name,source_mesh(s,path))
            contacts=[]
            for t in range(601):
                transforms(tyre,{'tyre':matrix(s,wheel,t)})
                transforms(obj,{name:matrix(s,path,t)})
                if obj.in_collision_other(tyre):contacts.append(t)
            out.append(dict(side=side,component=name,poses=601,tyre_crossings=len(contacts),
                            first_frame=contacts[0] if contacts else None,verified_clearance_mm=None))
    save('tyre',out)

def gears(s):
    out=[]
    for i,(d,a) in enumerate([(42,11),(43,20),(39,25),(40,33),(36,37),(30,40)],1):
        angles=[]
        pair=tm.collision.CollisionManager()
        poses={}
        for name in ('Driver','Driven'):
            p=ROOT+'/Gearbox/'+name+str(i)
            mats=np.array([matrix(s,p,t*2.5) for t in range(241)])
            pair.add_object(name,source_mesh(s,p))
            poses[name]=mats
            angles.append(np.unwrap(np.arctan2(mats[:,1,2],mats[:,1,1])))
        r,l=[v-v[0] for v in angles]
        assert np.max(abs(a*r+d*l))<1e-6 and abs(r[-1]-4*np.pi)<1e-7
        count=0
        for t in range(241):
            transforms(pair,{name:path[t] for name,path in poses.items()})
            count+=int(pair.in_collision_internal())
        assert count==0
        for torque in (712,890):
            out.append(dict(input_Nm=torque,gear=i,driver_teeth=a,driven_teeth=d,
             driver_turns=r[-1]/(2*np.pi),free_or_selected_turns=l[-1]/(2*np.pi),
             engaged_in_display=i==1,pair_crossings=count,if_selected_output_Nm=torque*d/a,
             if_selected_combined_at_rings_Nm=torque*d/a*31/9,
             verified_limit_Nm=None))
    save('gears',out)

def main():
    pet=Path(os.environ['TWIN_993_PET'])
    assert hashlib.sha256(pet.read_bytes()).hexdigest()=='b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa'
    assert hashlib.sha256((PRE/'Twins.usdc').read_bytes()).hexdigest()=='af2a598b25887b8ad0151b9cf117379c7acc64f1c973df9021e3dfa3ade66ac3'
    for n,part in {174:'964 302 911 74',188:'950 332 083 03',191:'964 339 021 01',193:'31 : 9',
                   232:'993 341 157 81',247:'993 347 031 81',276:'993 332 024 12',288:'999 182 003 36',
                   291:'993 351 045 10',295:'993 352 045 00'}.items():
        assert part in subprocess.check_output(['pdftotext','-layout','-f',str(n),'-l',str(n),str(pet),'-'],text=True)
    wheels=[]
    for alt in (False,True):
        s=source()
        assert s.GetSessionLayer().timeCodesPerSecond==s.GetTimeCodesPerSecond()==30
        b=Builder(s,alt)
        install(b)
        assert len(b.records)==14 and len(b.new)==62
        assert all(source_mesh(s,p).is_watertight for p in b.new)
        assert s.GetPrimAtPath(E+'Flywheel0/SingleMass').IsActive()!=alt
        assert s.GetPrimAtPath(E+'Clutch0/ClutchHub').IsActive()==alt
        for paths in b.links.values():
            assert all(s.GetPrimAtPath(p).IsActive() for p in paths)
        wheels+=wheelcheck(s,alt)
        if not alt:rollcheck(s);linkage(s);gears(s);tyrecheck(s)
    save('wheels',wheels)
    sites=json.loads((PRE.parent/'993-turbo-mounts-20261230/visual_parameters.json').read_text())
    assert sites['carrier_span']==748 and sites['torque'] is None
    forces=[]
    for record in rows(PRE/'awd_comparison.csv'):
        if record['configuration']!='G64.51':continue
        T=float(record['input_Nm'])
        forces.append(dict(input_Nm=T,gear=record['gear'],front_share=record['front_fraction'],
           pure_crank_couple_per_support_N=T/.748,
           equal_front_fastener_slip_load_N=float(record['front_equal_Nm'])/(5*.065),
           rear_61pct_fastener_slip_load_N=float(record['rear_61pct_Nm'])/(5*.065),
           sprung_listing_minus_T_Nm=790-T,rigid_listing_minus_T_Nm=1300-T,verified_limit_N=None))
    assert len(forces)==48
    save('forces',forces)
    print('14 drive entries, two builds, 62 new mesh groups each, 20 hollow spokes, 601 linkage poses, 241 gear poses, 48 force scenarios. Software checks only.')
if __name__=='__main__':main()
