"""Fit a symmetric lateral correction on seams picked independently of the original landmarks."""
import csv, json
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.distance import cdist
from fit import project
from scipy.interpolate import PchipInterpolator

picks=json.loads(Path('traces.json').read_text())
edges=picks['edges']

def traces(cams,fx):
    result=[]
    for name,seam in edges.items():
        y,dy,*u=seam['rear']
        v=np.arange(len(u))*dy+y
        locus=PchipInterpolator(v,u)
        y0,step,*u0=seam['side']
        for j,x in enumerate(u0):
            a,b=x,y0+step*j
            def err(p):
                s=project(p,cams[0],fx)
                h,k=project(p,cams[2],fx)
                return [s[0]-a,s[1]-b,h-locus(np.clip(k,*v[[0,-1]]))]
            sol=least_squares(err,[-1200,800,510])
            h,k=project(sol.x,cams[2],fx)
            if sol.success and v[0]<=k<=v[-1] and np.linalg.norm(sol.fun)<.05:
                result.append([name,a,b,h,k,*sol.x])
    return result

def outer(mesh,points):
    # Ray along Y, retaining the outermost triangle crossing at each (X,Z).
    t=mesh.triangles
    xz=t[:,:,[0,2]]
    lo,hi=xz.min(1),xz.max(1)
    out=[]
    for p in points[:,[0,2]]:
        local=t[((lo<=p)&(hi>=p)).all(1)]
        a,b,c=local.transpose(1,0,2)
        A=np.stack([(b-a)[:,[0,2]],(c-a)[:,[0,2]]],axis=-1)
        good=np.abs(np.linalg.det(A))>1e-7
        u,v=(np.linalg.inv(A[good])@(p-a[good][:,[0,2]])[:,:,None])[:,:,0].T
        hit=(u>=-1e-6)&(v>=-1e-6)&(u+v<1.000001)
        out.append((a[good,1]+(b-a)[good,1]*u+(c-a)[good,1]*v)[hit].max())
    return np.array(out)

def correct(mesh,cams,fx):
    rows=traces(cams,fx)
    centres=np.array([r[-3:] for r in rows])
    assert len(rows)==63
    base=outer(mesh,centres)
    target=centres[:,1]-base
    # shortcut: smooth interpolation between image traces until the panels can be surveyed.
    # Reserve every third correspondence for testing and both original door corners for review.
    fit=np.arange(len(rows))%3!=0
    scale=[200.,90.,94.]
    centres[:,1]=base
    with open('landmarks.csv') as f:
        anchor=np.array([[float(r[k+'_mm']) for k in 'xyz'] for r in csv.DictReader(f) if r['camera_fit_role']=='tie'])
    assert len(anchor)==7
    goal=anchor[:,1].copy()
    anchor[:,1]=outer(mesh,anchor)
    constraints=np.vstack([centres[fit],anchor])
    movement=np.r_[target[fit],goal-anchor[:,1]]
    def kernel(x):
        return np.exp(-.5*cdist(x/scale,constraints/scale,'sqeuclidean'))
    coeff=np.linalg.solve(kernel(constraints)+np.diag([.35]*fit.sum()+[.12]*7),movement)
    old=mesh.face_normals.copy()
    v=mesh.vertices.copy()
    half=v.copy()
    half[:,1]=abs(half[:,1])
    shift=kernel(half)@coeff
    v[:,1]+=np.sign(v[:,1])*shift
    # Reject local reversals and a change to either the waist or centreline limit.
    assert (np.abs(v[:,1])<=897.5).all() and np.all(v[:,1]*mesh.vertices[:,1]>=0)
    mesh.vertices=v
    assert (mesh.face_normals*old).sum(axis=1).min()>.8
    delta=outer(mesh,centres)-base
    with open('seams.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['trace','role','side_u','side_v','rear_u','rear_v','x_mm','y_mm','z_mm','before_y_error_mm','after_y_error_mm'])
        for r,active,t,q in zip(rows,fit,target,delta):
            w.writerow([r[0],'fit' if active else 'check',*np.round(r[1:],3),round(-t,3),round(q-t,3)])
    return {name:{'count':int(sel.sum()),'before':np.percentile(abs(target[sel]),[50,100]).round(3).tolist(),
                  'after':np.percentile(abs(target[sel]-delta[sel]),[50,100]).round(3).tolist()}
            for name,sel in [('fit',fit),('check',~fit)]}
