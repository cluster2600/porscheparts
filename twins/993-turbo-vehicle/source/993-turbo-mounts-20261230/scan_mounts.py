"""Recheck the 964 donor at nominal 993 engine-support stations, with no datum transfer."""
import os
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "993-turbo-20261227"
INTAKE = HERE.parent / "993-turbo-intake-20261230"
RAW = Path(os.environ["TWIN_964_SCAN"])
ARRAYS = Path(os.environ["TWIN_964_REVIEW"])
STAGE = INPUT / 'Comparison.usdc'
PIN = '0763f8336c57556a933c0fff5191ddebb1124edd51d836b0b737b2c522c0241f'

def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def get_mesh():
    hashes = json.loads((INPUT/"comparison.json").read_text())["inputs_sha256"]
    raw = {p.name:sha(p) for p in [RAW,ARRAYS/"verts_vehicle.npy",ARRAYS/"faces.npy"]}
    assert all(v==hashes[k] for k,v in raw.items())
    assert sha(STAGE)==PIN
    s=Usd.Stage.Open(str(STAGE))
    assert UsdGeom.GetStageUpAxis(s)=='Z' and UsdGeom.GetStageMetersPerUnit(s)==.001
    m=UsdGeom.Mesh(s.GetPrimAtPath('/Comparison/Donor964_OpenScan'))
    assert np.array_equal(np.asarray(m.ComputeLocalToWorldTransform(0)),np.eye(4))
    assert np.all(np.asarray(m.GetFaceVertexCountsAttr().Get())==3)
    v=np.load(ARRAYS/"verts_vehicle.npy",allow_pickle=False)
    f=np.load(ARRAYS/"faces.npy",allow_pickle=False)
    assert v.shape==(2400031,3) and f.shape==(4684929,3)
    assert np.array_equal(v,np.asarray(m.GetPointsAttr().Get()))
    assert np.array_equal(f,np.asarray(m.GetFaceVertexIndicesAttr().Get()).reshape(-1,3))
    return v,f,raw

def local(v,f,sign):
    # Keep all triangles whose XY boxes could overlap either support neighbourhood.
    ids=np.flatnonzero((v[:,0][f].min(1)<=-2800) & (v[:,0][f].max(1)>=-3300))
    y=v[:,1][f[ids]]*sign
    ids=ids[(y.min(1)<=560)&(y.max(1)>=140)]
    q=v[f[ids]].astype(float)
    q[:,:,1]*=sign
    return ids,q

def ray_tri(tri, x, y):
    a,b,c=tri.transpose(1,0,2)
    u,v=b-a,c-a
    det=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    ok=abs(det)>1.e-10
    denom=np.where(ok,det,1)
    r=((x-a[:,0])*v[:,1]-(y-a[:,1])*v[:,0])/denom
    s=(u[:,0]*(y-a[:,1])-u[:,1]*(x-a[:,0]))/denom
    hit=ok & (r>=-1.e-10) & (s>=-1.e-10) & (r+s<=1+1.e-10)
    return hit,a[:,2]+r*u[:,2]+s*v[:,2]

def grid(q,ids,xx,yy):
    """Vertical intersections by bounded rasterization with barycentric tests."""
    ix0=np.searchsorted(xx,q[:,:,0].min(1))
    ix1=np.searchsorted(xx,q[:,:,0].max(1),side='right')
    iy0=np.searchsorted(yy,q[:,:,1].min(1))
    iy1=np.searchsorted(yy,q[:,:,1].max(1),side='right')
    nx,ny=ix1-ix0,iy1-iy0
    n=nx*ny
    which=np.repeat(np.arange(len(q)),n)
    local=np.arange(len(which))-(n.cumsum()-n)[which]
    x=ix0[which]+local%nx[which]
    y=iy0[which]+local//nx[which]
    ok,z=ray_tri(q[which],xx[x],yy[y])
    z=z[ok]
    cell=y[ok]*len(xx)+x[ok]
    idx=ids[which[ok]]
    order=np.lexsort((idx,z,cell))
    col=cell[order]
    pick=order[np.r_[True, col[1:]!=col[:-1]]]
    lower=np.full((len(yy),len(xx)),np.nan)
    upper=lower.copy()
    face=np.full(lower.shape,-1,dtype=int)
    lower.flat[cell[pick]]=z[pick]
    face.flat[cell[pick]]=idx[pick]
    pick=order[np.r_[col[1:]!=col[:-1],True]]
    upper.flat[cell[pick]]=z[pick]
    return lower,upper,face

def write(name, rows):
    with (HERE/name).open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def projected_ids(v,f,x,y):
    # Independent complete-mesh check for missed or wrongly mirrored ray candidates.
    selected=[]
    for start in range(0,len(f),200000):
        face=f[start:start+200000]
        X=v[:,0][face]
        Y=v[:,1][face]
        keep=np.flatnonzero((X.min(1)<=x)&(X.max(1)>=x)&(Y.min(1)<=y)&(Y.max(1)>=y))
        a=v[face[keep],:2].astype(float)
        b=np.roll(a,-1,axis=1)
        side=(b[:,:,0]-a[:,:,0])*(y-a[:,:,1])-(b[:,:,1]-a[:,:,1])*(x-a[:,:,0])
        inside=(side.min(1)>=0)|(side.max(1)<=0)
        selected.extend((keep[inside]+start).tolist())
    return selected

def run():
    v,f,raw=get_mesh()
    anchors=[r for r in read(INTAKE/"mounts.csv") if r["point"] in ("P16","P22")]
    assert len(anchors)==4 and all(a["status"]=="estimate" for a in anchors)
    rows=[]; cuts=[]; images=[]; strips=[]
    xx=np.arange(-3299.5,-2800,1)
    yy=np.arange(140.5,560,1)
    for side,sign in [('L',1),('R',-1)]:
        ids,t=local(v,f,sign)
        lower,upper,face=grid(t,ids,xx,yy)
        X,Y=np.meshgrid(xx,yy)
        # Post-selected for bilateral coverage. No feature identity is assumed.
        win=(X>=-3045)&(X<-3035)&(Y>=327)&(Y<347)
        assert win.sum()==200 and np.isfinite(lower[win]).all()
        strips.append(dict(side=side,sign_y=sign,x_from=-3045,x_to=-3035,abs_y_from=327,abs_y_to=347,
                           grid_probes=win.sum(),different_first_faces=len(np.unique(face[win])),
                           min_z_mm=round(lower[win].min(),4),median_z_mm=round(np.median(lower[win]),4),
                           max_z_mm=round(lower[win].max(),4),feature_identity='unknown'))
        targets=[]
        for a in anchors:
            if a['side']!=side:continue
            x,y,z=[float(a[w+'_mm']) for w in 'xyz']
            y*=sign
            targets.append((x,y,z,a['point']))
            ok,h=ray_tri(t,x,y)
            assert ids[ok].tolist()==projected_ids(v,f,x,y*sign)
            hits=sorted(zip(h[ok],ids[ok]))
            radius=25
            distances=np.hypot(X-x,Y-y)
            near=distances<=radius
            allz=upper[near]
            visible=lower[near]
            rows.append(dict(side=side,point=a["point"],nominal_x_mm=x,nominal_y_mm=y*sign,
                         estimated_z_mm=z,triangles_intersected=len(hits),
                         all_donor_z_mm=' '.join(f'{w[0]:.4f}'for w in hits),
                         all_donor_face_ids=' '.join(str(w[1])for w in hits),
                         nearest_grid_hit_xy_mm=round(distances[np.isfinite(lower)].min(),4),
                         nearest_grid_gap_xy_mm=round(distances[~np.isfinite(lower)].min(),4),
                         radius_mm=radius,grid_probes=int(near.sum()),hits=int(np.isfinite(visible).sum()),
                         underside_min_z_mm=round(np.nanmin(visible),3),underside_median_z_mm=round(np.nanmedian(visible),3),
                         underside_max_z_mm=round(np.nanmax(visible),3),
                         max_any_z_mm=round(np.nanmax(allz),3),
                         probes_any_hit_at_or_above_estimated_z=int(np.sum(allz>=z)),
                         surveyed_993_xyz_mm='',mount_axis_verified='no'))
            # Check the profile against face-plane equations and central hits with a 3x3 solve.
            j=np.abs(xx-x).argmin()
            for k,y_cut in enumerate(yy):
                id_=face[k,j]
                if id_>=0:
                    A,B,C=v[f[id_]].astype(float)
                    n=np.cross(B-A,C-A)
                    test=A[2]-((xx[j]-A[0])*n[0]+(sign*y_cut-A[1])*n[1])/n[2]
                    assert np.isclose(test,lower[k,j],atol=1.e-6,rtol=0)
                cuts.append(dict(side=side,point=a['point'],x_mm=xx[j],y_mm=sign*y_cut,
                         first_z_mm=round(lower[k,j],4) if id_>=0 else '',
                         last_z_mm=round(upper[k,j],4) if id_>=0 else '',
                         first_face_id=id_ if id_>=0 else ''))
            for zh,idx in hits:
                A,B,C=v[f[idx]].astype(float)
                coef=np.linalg.solve(np.stack([B-A,C-A,[0,0,-1.]],axis=1),[x-A[0],y*sign-A[1],-A[2]])
                assert np.isclose(coef[2],zh,atol=1.e-6,rtol=0)
                assert min(coef[:2])>=-1.e-9 and sum(coef[:2])<=1+1.e-9
        images.append((side,lower,upper,targets))
    assert [r['triangles_intersected'] for r in rows]==[0,2,1,3]
    assert len(cuts)==1680 and [r['hits'] for r in rows]==[1238,1680,1938,1728]
    write('scan_strips.csv',strips)
    write('scan_probes.csv',rows)
    write('scan_sections.csv',cuts)
    (HERE/'scan_sources.json').write_text(json.dumps(dict(raw_and_replay_sha256=raw,
        usd_sha256=PIN,mount_table_sha256=sha(INTAKE/"mounts.csv"),
        donor_frame="Tyre-based, X forward Y left Z up. Nominal millimetres. 964 Carrera 2.",
        transfer_964_to_993=None,measured_993_mount_sites=None,verified_993_interfaces=[]),indent=2))
    return xx,yy,images

def chart(xx,yy,images):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,
                         'font.family':'DejaVu Sans','text.color':'#17232b',
                         'axes.labelcolor':'#17232b','axes.edgecolor':'#a8b3b8',
                         'xtick.color':'#38444b','ytick.color':'#38444b'})
    fig,axes=plt.subplots(2,2,figsize=(12.5,9.25),height_ratios=[2.1,1],layout=None)
    fig.subplots_adjust(left=.075,right=.975,bottom=.13,top=.82,wspace=.16,hspace=.29)
    fig.text(.075,.946,'964 Carrera 2   /   Rear support coverage',fontsize=19,weight='bold')
    fig.text(.075,.914,'First surface from below, projected in the provisional donor frame. Empty cells show gaps in scan coverage.',fontsize=11)
    fig.text(.075,.89,'The markers are 993 study estimates. No mounting centre or vertical datum has been transferred.',fontsize=11)
    colors=['#f78d36','#008c84']
    for c,(side,lower,upper,targets) in enumerate(images):
        ax=axes[0,c]
        ax.set_title(('Left · Y positive' if side=='L' else 'Right · Y negative')+'     /     X forward →',loc='left',weight='bold')
        cmap=plt.get_cmap('bone').copy()
        cmap.set_bad('#d1dde4')
        ax.imshow(lower,origin='lower',extent=[xx.min()-.5,xx.max()+.5,yy.min()-.5,yy.max()+.5],vmin=240,vmax=610,cmap=cmap,aspect='equal')
        ax.add_patch(plt.Rectangle((-3045,327),10,20,fill=False,edgecolor='#ce1049',lw=1.3))
        ax.set_xlabel('X (mm)')
        ax.set_ylabel('Distance from centreline (mm)' if c==0 else '')
        a=axes[1,c]
        a.set_title('Transverse cuts at the nearest 1 mm grid station',loc='left',weight='bold')
        a.set_ylim(190,650); a.set_xlim(140,560)
        a.grid(color='#e5ebee',linewidth=.6);a.set_axisbelow(True)
        a.set_xlabel('Distance from centreline (mm)')
        if c==0: a.set_ylabel('Surface Z (mm)')
        for i,(x,y,z,name) in enumerate(targets):
            col=colors[i]
            ax.add_patch(plt.Circle((x,y),25,fill=False,edgecolor=col,lw=2))
            ax.scatter(x,y,s=50,color=col,marker='+',lw=2)
            ax.annotate(name,(x,y),xytext=(32 if i==0 else -52,15 if i==0 else -20),textcoords='offset points',
                        color='white',weight='bold',bbox=dict(boxstyle='round,pad=.24',fc='#192f38',ec=col),
                        arrowprops=dict(arrowstyle='-',color=col))
            j=np.abs(xx-x).argmin()
            a.plot(yy,upper[:,j],lw=.9,c=col,alpha=.6,linestyle='--')
            a.plot(yy,lower[:,j],lw=1.4,c=col)
            a.scatter(y,z,s=62,color=col,marker='+',lw=2)
    handles=[Line2D([0],[0],c=k,lw=2,label='Cut at '+lab) for k,lab in zip(colors,['P16','P22'])]
    handles += [Line2D([0],[0],c='#45545e',label='First intersection'),
                Line2D([0],[0],c='#45545e',ls='--',label='Last intersection'),
                Line2D([0],[0],c='#45545e',marker='+',lw=0,ms=9,label='Estimated 993 point')]
    fig.legend(handles=handles,ncol=5,loc='lower center',bbox_to_anchor=(.5,.037),frameon=False)
    fig.text(.075,.018,'Circles show 25 mm radii. Red rectangles mark paired strips. Greyscale spans 240 to 610 mm. Right view uses absolute Y.',fontsize=9)
    fig.savefig(HERE/'scan_coverage.png',dpi=120)
    plt.close(fig)

if __name__=='__main__':
    chart(*run())
    print("Checked 4 central rays, 2 paired strips and 1,680 profile samples. No registered 993 sites.")
