"""Pinhole + shared radial term. Coordinates in mm in the 993 front axle frame."""
from pathlib import Path
import json, hashlib, csv
import numpy as np
from scipy.optimize import least_squares
from PIL import Image

obs=json.loads(Path('observations.json').read_text())
for i,item in enumerate(obs['source']):
    f=Path(f'photos/{i}.jpg')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==item['sha256']
    image=Image.open(f)
    assert image.size==(1200,803) and image.getexif().get_ifd(34665)[41989]==27
profile=json.loads(Path('../job/profile.json').read_text())
assert profile['id']=='993T-CH-1PF316-18'
assert [profile['summer'][k]['track_mm'] for k in ('front','rear')]==[1411,1504]
assert profile['envelope_mm']['wheelbase']==2272
# Registration priors only. Neither rim lip nor cap equals the track plane.
def wheels(lip=9,cap=91,height=305,radius=244):
    a=np.linspace(0,2*np.pi,96,endpoint=False)
    ax=np.array([[0.,705.5,height],[-2272.,752.,height]])
    rings=(ax+np.array([[0,101.6+lip,0],[0,127+lip,0]]))[:,None,:]+radius*np.stack((np.cos(a),0*a,np.sin(a)),axis=1)
    return rings,ax+[0,cap,0]

origin=np.array([-1136.,0,600])
def camera(p):
    az,el,roll,z,u,v=p
    sa,se,sr=np.sin([az,el,roll])
    ca,ce,cr=np.cos([az,el,roll])
    out=np.array([sa*ce,ca*ce,se])
    right=np.array([-ca,sa,0])
    up=np.cross(out,right)
    return np.stack((right*cr+up*sr,right*sr-up*cr,-out)),np.array([u,v,z])

def project(x,cam,fx):
    axes,offset=cam
    q=(x-origin)@axes.T+offset
    uv=q[...,:2]/q[...,2:]
    return [600,401.5]+fx[0]*uv*(1+fx[1]*np.sum(uv**2,axis=-1,keepdims=True))

def triangulate(views,cams,fx):
    used=[(cam,uv) for cam,uv in zip(cams,views) if uv]
    assert len(used)>=2
    def err(x):
        return np.concatenate([project(x,cam,fx)-uv for cam,uv in used])
    fit=least_squares(err,[-1000,800,650])
    return fit.x,fit.fun

def calibrate(controls,rig,radial=-.065):
    pix=np.array(obs['rim_edges_ltrb'])
    hubs=np.array(obs['hub'])
    rings,caps=rig
    def cams(p):
        return [camera(v) for v in p[:18].reshape(3,6)]
    def residual(p):
        cs=cams(p)
        f,k=p[18:20]
        ret=[(f-918)/27,(k-radial)/.078]
        for i,c in enumerate(cs):
            a=project(rings,c,(f,k))
            box=np.column_stack((a.min(1),a.max(1)))
            if i==1:
                ret.extend(((box-pix[i])/3).ravel())
            else:
                for rim,(u,v,r,s,theta) in zip(a,obs['rim_ellipses'][i]):
                    c0,s0=np.cos(np.radians(theta)),np.sin(np.radians(theta))
                    coords=(rim[::6]-[u,v])@np.array([[c0,-s0],[s0,c0]])
                    ret.extend((np.linalg.norm(coords/[r,s],axis=1)-1)*min(r,s)/1.8)
            ret.extend(((project(caps,c,(f,k))-hubs[i])/(4 if not i else 7)).ravel())
        for pt,uvs in zip(p[20:].reshape(-1,3),controls.values()):
            for c,uv in zip(cs,uvs):
                if uv:
                    ret.extend((project(pt,c,(f,k))-uv)/3)
        return ret
    # Initialize from a coarse fit to the rim bounding boxes.
    start=np.array([-.225,.171,-.019,4282,-98,-9,1.095,.311,.035,3875,359,-364,-.524,.228,-.015,4038,-511,-141,910,radial])
    fit=least_squares(residual,start,x_scale='jac',max_nfev=120)
    cs=cams(fit.x)
    points=[triangulate(v,cs,fit.x[18:20])[0] for v in controls.values()]
    fit=least_squares(residual,np.r_[fit.x,np.ravel(points)],loss='soft_l1',x_scale='jac',max_nfev=120)
    assert fit.success and all(fit.x[3:18:6]>2800)
    assert 840<fit.x[18]<990 and abs(fit.x[19])<.26 and min(fit.x[1:18:6])>0
    return fit.x[:20],cams(fit.x),fit.fun[:84]

if __name__=='__main__':
    p,cs,r=calibrate(obs['tie'],wheels())
    print(p.round(3))
    print('scaled control residuals rms',np.sqrt(np.mean(r*r)))
    for name,uvs in (obs['tie']|obs['check']).items():
        x,err=triangulate(uvs,cs,p[-2:])
        print(name,x.round(1),err.round(1))
