"""Reconstruct a silhouette volume. Its closure and reflection are modelling assumptions."""
from panels import correct, picks
from fit import obs, calibrate, wheels, origin, project, triangulate, profile
import csv,json,hashlib
from pathlib import Path
from PIL import Image
import numpy as np
import trimesh
from scipy import ndimage
from skimage.draw import polygon2mask
from skimage.measure import marching_cubes

def mask_field(paths):
    mask=np.zeros((803,1200),bool)
    for boundary in paths:
        mask |= polygon2mask(mask.shape, np.array(boundary)[:,::-1])
    return (ndimage.distance_transform_edt(mask)-ndimage.distance_transform_edt(~mask)).astype('f')

def field_at(field,uv):
    return ndimage.map_coordinates(field, uv[:,::-1].T,order=1,cval=-200.)

def symmetric(views,cam,fx):
    def err(p):
        return (project(np.array([p,p*[1,-1,1]]),cam,fx)-views).ravel()
    from scipy.optimize import least_squares
    sol=least_squares(err,[500,600,600])
    return sol.x,sol.fun

def deck_basis(x,y):
    # Low-order surface for the grille shadow centres. Keep track 2 out of the fit.
    u=(x+2900)/200
    t=(y/400)**2
    return np.column_stack([1+0*u,u,u*u,t,u*t])

def envelope(pts,deck):
    # shortcut: rounded display stations from the landmarks and published limits.
    # Replace this entire interpolation when a scaled shell scan becomes available.
    x,y,z=pts.T
    from scipy.interpolate import PchipInterpolator
    def curve(rows):
        return PchipInterpolator(*zip(*rows))(x)
    waist=curve([(-3640,0),(-3322,100),(-3260,455),(-3150,660),(-3000,785),
                 (-2670,874),(-2450,897.5),(-2210,890),(-1887,842),(-1650,815),
                 (-1100,803),(-720,807),(-415,825),(0,849),(291,825),(530,753),
                 (735,607),(854,390),(905,265),(923,110),(1240,0)])
    cabin=np.maximum(z-810.,0.)
    glass=curve([(-3640,0),(-2800,0),(-2330,1),(-2038,1),(-780,1),(-410,0),(1240,0)])
    taper=glass*(.41*cabin+np.minimum(np.maximum((z-720)*1.35,0.),125.))
    side=waist-y-0.00034*(np.maximum(430-z,0)**2)-taper
    # No underbody observations. Arbitrary closure behind the visible sill.
    low=curve([(-3640,250),(-2950,196),(-2660,190),(-1887,192),(-408,181),(300,165),(923,160),(1240,160)])
    # Centre of front bumper and leading edge follow the reflected plate and light pairs.
    bonnet=curve([(-3640,1500),(-1100,1450),(-720,880),(-324,837),(0,786),
                  (530,708),(630,635),(727,548),(854,465),(923,405),(1240,220)])
    # Bound the local compound curvature by the three reflected headlamp pairs.
    lamp=np.maximum(489,704-(x-530)*2.14)
    bonnet=np.minimum(bonnet,lamp+.004*(y-592)**2)
    # Only apply the deck height over the observed patch. Round the transition into the wing.
    local=(x<-2510)&(x>-3270)&(y<590)
    u=x[local]
    w=y[local]
    outside=np.maximum.reduce([u+2750,-3090-u,w-405,0*u])
    bonnet[local]=np.minimum(bonnet[local],deck_basis(u,w)@deck+.012*outside**2)
    return np.minimum.reduce([side,z-low,bonnet-z,923-x,x+3322,1285-z])*.23

def colors(m,cams,fx):
    pos=m.vertices.copy()
    norm=m.vertex_normals.copy()
    norm[:,1]*=np.sign(pos[:,1])
    pos[:,1]=np.abs(pos[:,1])
    rgb=np.zeros_like(pos)
    best=np.zeros(len(pos))
    for i,(axes,t) in enumerate(cams):
        uv=project(pos,(axes,t),fx)
        vec=origin-t@axes-pos
        score=(vec*norm).sum(axis=1)/np.linalg.norm(vec,axis=1)
        # Prefer the profile for side details, and the matching end for curved bumpers.
        if i==0: score+=.20*(norm[:,1]>.5)
        # The cabin hides the opposite end in the oblique views.
        if i==1:
            score+=.28*(pos[:,0]>290)
            score[pos[:,0]<-2090]=-1
        if i==2:
            score+=.27*(pos[:,0]<-2510)
            score[pos[:,0]>250]=-1
        img=np.asarray(Image.open(f'photos/{i}.jpg').convert('RGB'))
        u,v=np.rint(uv).astype(int).T
        mask=score>best
        rgb[mask]=img[v[mask],u[mask]]
        best[mask]=score[mask]
    rgb[(best<.17)|(norm[:,2]<-.69)]=[55,60,64]
    m.visual.vertex_colors=rgb.astype('u1')

def mirror(cams,fx):
    x,y,z=axes=[np.arange(i,j,4) for i,j in [(-1060,-530),(550,1070),(665,1040)]]
    pts=np.stack(np.meshgrid(*axes,indexing='ij'),-1).reshape(-1,3)
    fields=[mask_field([p]) for p in picks['mirror']]
    val=np.minimum.reduce([field_at(field,project(pts,cam,fx)) for field,cam in zip(fields,cams)])
    vol=ndimage.gaussian_filter(val.reshape(len(x),len(y),len(z)),1)
    assert all(np.take(vol,[0,-1],axis=j).max()<0 for j in range(3))
    v,f,_,_=marching_cubes(vol,0,spacing=(4,4,4),allow_degenerate=False)
    m=trimesh.Trimesh(v+[x[0],y[0],z[0]],f)
    m.fix_normals()
    assert m.is_watertight and m.volume>0 and m.body_count==1
    colors(m,cams,fx)
    twin=m.copy()
    twin.apply_transform(np.diag([1,-1,1,1]))
    return trimesh.util.concatenate([m,twin])

def extra(cams,fx):
    rows=[]
    for name,pair in obs['front_symmetry'].items():
        x,e=symmetric(pair,cams[1],fx)
        rows.append([name,'reflected front',*x.round(2),round(float(np.sqrt(np.mean(e**2))),2)])
    with open('grille.csv') as f:
        raw=list(csv.DictReader(f))
    assert len(raw)==28
    for r in raw:
        pair=[[float(r[k+'_u']),float(r[k+'_v'])] for k in ['side','rear']]
        x,e=triangulate([pair[0],None,pair[1]],cams,fx)
        rows.append(['slot_'+r['track']+'_'+r['index'],'two views',*x.round(2),round(float(np.sqrt(np.mean(e**2))),2)])
    with open('features.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['feature','method','x_mm','y_mm','z_mm','rms_component_px'])
        w.writerows(rows)
    return np.array([r[2:5] for r in rows[-28:]]).reshape(4,7,3)

def hull(cams,fx,pitch,deck):
    fields=[mask_field([p]) for p in obs['outlines']]
    arches=mask_field(obs['arch_cutouts'])
    x=np.arange(-3640,1240,pitch)
    y=np.arange(0,1320,pitch)
    z=np.arange(-240,1640,pitch)
    volume=np.empty((len(x),len(y),len(z)),np.float32)
    constrained=np.empty_like(volume)
    for a in range(0,len(x),16):
        same=volume[a:a+16]
        pts=np.stack(np.meshgrid(x[a:a+16],y,z,indexing='ij'),-1).reshape(-1,3)
        val=np.full(len(pts),999.,dtype='f')
        for side in [1,-1]:
            for i,(cam,field) in enumerate(zip(cams,fields)):
                uv=project(pts*[1,side,1],cam,fx)
                val=np.minimum(val,field_at(field,uv))
                if i==0 and side==1:
                    # shortcut: retain the image boundary until wheel-well scans replace the hidden depth.
                    front=pts[:,0]>-1136
                    opening=-field_at(arches,uv)
                    # Two voxel widths of numerical relief for smoothing and triangulation, never physical clearance.
                    radial=np.hypot(pts[:,0]+np.where(front,0,2272),pts[:,2]-305)
                    depth=np.where(front,705.5-225/2,752-285/2)
                    cut=np.minimum(opening,(radial-305-2*pitch)*.23)
                    val=np.minimum(val,np.maximum(cut,(depth-2*pitch-pts[:,1])*.23))
        same[:]=val.reshape(same.shape)
        constrained[a:a+16]=np.minimum(val,envelope(pts,deck)).reshape(same.shape)
    return extract(volume,x,y,z,pitch),extract(constrained,x,y,z,pitch)

def extract(volume,x,y,z,pitch):
    volume=np.concatenate([volume[:,1:][:,::-1],volume],axis=1)
    assert all(np.take(volume,[0,-1],axis=j).max()<0 for j in range(3))
    v,f,_,_=marching_cubes(ndimage.gaussian_filter(volume,.8),0,spacing=(pitch,)*3,allow_degenerate=False)
    mesh=trimesh.Trimesh(v+[x[0],-y[-1],z[0]],f)
    mesh.fix_normals()
    assert mesh.is_watertight and mesh.volume>0 and mesh.is_winding_consistent
    return mesh

def summary(m):
    lo,hi=m.bounds
    return dict(front_overhang=hi[0],rear_overhang=-2272-lo[0],length=hi[0]-lo[0],width=hi[1]-lo[1],roof_z=hi[2])

def outline_check(m,cams,fx):
    from scipy.spatial import cKDTree
    result=[]
    for i,(cam,path) in enumerate(zip(cams,obs['outlines'])):
        cloud=project(m.vertices,cam,fx)
        d=cKDTree(cloud).query(path)[0]
        result.append([round(float(x),2) for x in np.percentile(d,[50,95,100])])
    return result

def evidence(cams,fx):
    rows=[]
    for tag in ['tie','check']:
        for name,uvs in obs[tag].items():
            pt,e=triangulate(uvs,cams,fx)
            held=None
            if tag=='check' and all(uvs):
                # Reconstruct on the side and rear only. Predict the front view blind.
                pt2,_=triangulate([uvs[0],None,uvs[2]],cams,fx)
                held=round(float(np.linalg.norm(project(pt2,cams[1],fx)-uvs[1])),2)
            rows.append([name,tag,len(e)//2,*pt.round(2),round(float(np.sqrt(np.mean(e**2))),3),held])
    with open('landmarks.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['feature','camera_fit_role','views','x_mm','y_mm','z_mm','rms_component_px','blind_front_error_px'])
        w.writerows(rows)
    return {r[0]:r[-1] for r in rows if r[-1] is not None}

if __name__=='__main__':
    p,cams,res=calibrate(obs['tie'],wheels())
    fx=p[-2:]
    grille=extra(cams,fx)
    assert np.all(np.diff(grille[:,:,0],axis=1)<0) and np.all(np.diff(grille[:,:,1],axis=0)>0)
    train=grille[[0,1,3]].reshape(-1,3)
    deck=np.linalg.lstsq(deck_basis(*train[:,:2].T),train[:,2],rcond=None)[0]
    test=grille[2]
    err=deck_basis(*test[:,:2].T)@deck-test[:,2]
    shape,body=hull(cams,fx,12,deck)
    vals=summary(shape)
    ref=profile['envelope_mm']
    diff={k:round(v-ref['height' if k=='roof_z' else k],1) for k,v in vals.items()}
    info=dict(method='Three-image silhouette intersection with assumed bilateral symmetry. Approximate, no scan or measured tolerances.',
              pose=p.tolist(),grid_mm=12,vertices=len(shape.vertices),triangles=len(shape.faces),bounds_mm=shape.bounds.tolist(),
              outline_to_vertex_px_median_p95_max=outline_check(shape,cams,fx),estimate_mm=vals,minus_publication_mm=diff,
              held_out_front_px=evidence(cams,fx),physical_accuracy_mm=None,eligible_for_fitment_or_cfd=False)
    info['seam_abs_y_mm_median_max']=correct(body,cams,fx)
    pair=mirror(cams,fx)
    pair.export('mirrors-mm.ply')
    info['mirrors']=dict(bounds_mm=pair.bounds.tolist(),vertices=len(pair.vertices),triangles=len(pair.faces),grid_mm=4,
                         method='Three mirror silhouettes, left side reflected. Housings for display. No mounting data.')
    info['review_mesh']=dict(extents_mm=summary(body),bounds_mm=body.bounds.tolist(),
                             outline_to_vertex_px_median_p95_max=outline_check(body,cams,fx),vertices=len(body.vertices),
                             triangles=len(body.faces),assumptions='Interpolated transverse and hood limits, lateral correction from photo seams, mirrored body, schematic arch depths and arbitrary lower closure. No fitment or CFD.')
    info['deck_check']=dict(held_out_track=2,other_tracks_used=[0,1,3],surface_coefficients=deck.tolist(),
                            estimated_minus_observed_z_mm=err.round(2).tolist())
    print(info['review_mesh'],info['deck_check'])
    assert 3950<body.extents[0]<4300 and 1650<body.extents[1]<1825 and body.bounds[0,2]>0
    colors(body,cams,fx)
    body.export('body-mm.ply')
    Path('quality.json').write_text(json.dumps(info,indent=2)+'\n')
    shape.export('silhouette-mm.ply')
