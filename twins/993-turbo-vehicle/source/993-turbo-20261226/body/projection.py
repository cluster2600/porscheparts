"""A separate 2009 photograph tests the frozen 2013 reconstruction. No mesh edits."""
import csv,hashlib,json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from skimage.measure import find_contours, approximate_polygon
from PIL import Image, ImageDraw
import trimesh
from fit import camera,project

def rows(file):
    with open(file,newline='') as f:
        return list(csv.DictReader(f))

h=json.loads(Path('right.json').read_text())
assert hashlib.sha256(Path('photos/right.jpg').read_bytes()).hexdigest()==h['sha256']
assert Image.open('photos/right.jpg').size==(1066,800)
front={r['feature']:r for r in rows('features.csv') if r['method']=='reflected front'}
side={r['feature']:r for r in rows('landmarks.csv')}
points=[]
for name,views in (h['front']|{k:[None,v] for k,v in h['right'].items()}).items():
    if name.startswith('plate_'):continue
    pt=(front if name in h['front'] else side)[name]
    for sign,uv in zip([1,-1],views):
        if uv is not None:
            xyz=np.array([float(pt[k+'_mm']) for k in 'xyz'])*[1,sign,1]
            points.append((name,'left' if sign==1 else 'right',xyz,uv))
xyz=np.array([p[2] for p in points])
uv=np.array([p[3] for p in points])
reg=np.array([p[0] in h['pose'] for p in points])
assert reg.sum()==7 and len(points)==24
def predict(p,x):
    return project(x,camera(p[:6]),p[6:])-[67.,1.5]

def fit(f_prior):
    # Nominal 28 mm equivalent lens. Principal point and actual crop unknown.
    def residual(p):
        return np.r_[(predict(p,xyz[reg])-uv[reg]).flatten()/3,(p[6]-f_prior)/65,p[7]/.08]
    sol=least_squares(residual,[2.,.32,0.,3800,-110,-45,f_prior,0.],
                      bounds=([1.58,0.,-.3,2000,-400,-400,580,-.25],[2.5,.9,.3,6500,400,400,1300,.25]))
    assert sol.success and not sol.active_mask.any()
    return sol.x
p=fit(863.)
est=predict(p,xyz)
error=np.linalg.norm(est-uv,axis=1)
with open('right-check.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['feature','side','role','u_px','v_px','projected_u_px','projected_v_px','gap_px'])
    for i,(name,hand,_,(u,v)) in enumerate(points):
        w.writerow([name,hand,'camera' if reg[i] else 'check',u,v,*np.round(est[i],2),round(error[i],2)])

def silhouette(mesh,projected,size):
    # Rasterise projected triangles to an empty binary measurement mask.
    mask=Image.new('1',size)
    draw=ImageDraw.Draw(mask)
    t=np.rint(projected).astype(int)[mesh.faces]
    assert (t>=0).all() and (t<size).all()
    for coords in t.reshape(-1,6).tolist():
        draw.polygon(coords,fill=1)
    return np.asarray(mask)

body=trimesh.load('body-mm.ply',process=False)
mirrors=trimesh.load('mirrors-mm.ply',process=False)
assembly=trimesh.util.concatenate([body,mirrors])
scale=4
mask=silhouette(assembly,predict(p,assembly.vertices)*scale,(1066*scale,800*scale))
paths=sorted(find_contours(mask,.5),key=len,reverse=True)
edge=paths[0][:,::-1]/scale
dist=cKDTree(edge).query(h['outline'])[0]
def stats(x):return np.round(np.percentile(x,[50,95,100]),2).tolist()
out={'camera':p.tolist(),'n_pose':int(reg.sum()),'n_check':int((~reg).sum()),
     'camera_px':stats(error[reg]),'check_px':stats(error[~reg]),'n_outline':len(dist),'outline_px':stats(dist),
     'stat_order':['median','p95','maximum'],'physical_accuracy_mm':None,
     'check_with_other_focal_priors_px':{f:stats(np.linalg.norm(predict(fit(f),xyz[~reg])-uv[~reg],axis=1)) for f in [780,950]}}
print(out)
out['contours']=[approximate_polygon(path[:,::-1]/scale,.65).round(2).tolist() for path in paths if len(path)>200]
Path('projection.json').write_text(json.dumps(out,indent=1)+'\n')

# Resolution sensitivity for the geometric shadow only. No flow coefficient is inferred.
from display import wheel_set
wheels=trimesh.util.concatenate([m.apply_translation(t) for _,t,m in wheel_set()])
areas=[]
for n in [1,2,4]:
    def frontal(m):
        return silhouette(m,(m.vertices[:,1:]+[1000,40])*n,(2000*n,1400*n))
    shell=frontal(body)
    with_mirrors=shell|frontal(mirrors)
    complete=with_mirrors|frontal(wheels)
    areas.append([1/n,*[round(x.sum()/1e6/n**2,6) for x in (shell,with_mirrors,complete)]])
assert abs(areas[-2][-1]-areas[-1][-1])<.005
with open('areas.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['pitch_mm','shell_m2','with_mirrors_m2','with_display_wheels_m2'])
    w.writerows(areas)
print('Projected areas in m²',areas)
