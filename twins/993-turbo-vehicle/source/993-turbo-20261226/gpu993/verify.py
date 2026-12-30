"""Verify GPU return and integrate independently by Gauss quadrature plus analytic coasting."""
from cases import *
import csv
import numpy as np

def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()

log=Path("receipt.txt").read_text()
meta=json.loads(next(row for row in log.splitlines() if row.startswith("{")))
assert log.endswith("PASS GPU return and cleanup\n") and "Simulation container absent" in log
assert "Docker image IDs and tags match baseline" in log
assert meta["device"]=="NVIDIA GeForce RTX 4080" and meta["levels"]==levels
assert meta["inputs"]==sha("inputs.bin") and meta["ptx"]==sha("pull.ptx")
assert pack()==Path("inputs.bin").read_bytes() and meta["experiments"]==7*len(cases)
assert meta["results"]==sha("returned.bin") and meta["bytes"]==Path("returned.bin").stat().st_size
assert len(meta["cuda_event_ms"])==3 and min(meta["cuda_event_ms"])>0
data=np.fromfile("returned.bin","<f8")
assert np.isfinite(data).all()
size=len(cases)*7*3*3
gpu=data[:size].reshape(3,7,len(cases),3)
hist=data[size:].reshape(7,1024,10)
fine=gpu[-1]
assert (gpu[:,:,:,:2]>0).all() and (gpu[:,1:,:,2]>0).all()
assert (gpu[:,1:,:,2]<gpu[:,1:,:,0]).all() and not gpu[:,0,:,2].any()

mass,circ,eta,cda,roll,rot,mu=np.array([row[:-1] for row in cases]).T
T=np.array([curves[row[-1]] for row in cases]).T
M=mass*(1+rot)
W=mass*9.80665
air=1.225*cda/2
xg,wg=np.polynomial.legendre.leggauss(16)
zero=np.zeros(len(cases))

def leg(q, v0, v1):
    # Work in road speed. Split the linear map at torque nodes and tyre-force limits.
    k=circ/(60*q)
    assert np.all((v0/k>=2999.99999)&(v1/k<=6250.00001)&(v1>v0))
    dt,dx=zero.copy(),zero.copy()
    maxT=mu*W*circ/(2*np.pi*q*eta)
    for j,(lo,hi) in enumerate(zip(nodes,nodes[1:])):
        if (v0>=hi*k).all() or (v1<=lo*k).all(): continue
        a=np.maximum(v0,lo*k)
        b=np.maximum(a,np.minimum(v1,hi*k))
        change=T[j+1]-T[j]
        root=lo*k+(hi-lo)*k*(maxT-T[j])/np.where(change==0,1.,change)
        split=np.clip(root,a,b)
        for u,v in ((a,split),(split,b)):
            if not (v>u).any(): continue
            speed=(u+v)/2+xg[:,None]*((v-u)/2)
            torque=T[j]+(speed/k-lo)*change/(hi-lo)
            force=np.minimum(mu*W,eta*torque*(2*np.pi*q/circ))
            inv=M/(force-air*speed**2-W*roll)
            assert inv.min()>0
            weights=wg[:,None]*((v-u)/2)*inv
            dt+=np.sum(weights,axis=0)
            dx+=np.sum(weights*speed,axis=0)
    return dt,dx

ref=np.zeros_like(fine)
v=4500*circ/(60*ratios[0])
for gear,q in enumerate(ratios,1):
    k=circ/(60*q)
    ref[gear,:,0],ref[gear,:,1]=leg(q,4500*k,5750*k)
    lo,hi=windows[gear-1]
    ref[gear,:,2]=leg(q,zero+lo/3.6,zero+hi/3.6)[0]
    stop=6250*k if gear<6 else zero+255/3.6
    t,d=leg(q,v,stop)
    ref[0,:,0]+=t
    ref[0,:,1]+=d
    if gear<6:
        a,b=air/M,W*roll/M
        p=np.arctan(stop*np.sqrt(a/b))
        e=p-.25*np.sqrt(a*b)
        v=np.sqrt(b/a)*np.tan(e)
        ref[0,:,0]+=.25
        ref[0,:,1]+=np.log(np.cos(e)/np.cos(p))/a
errors=np.max(np.abs(gpu-ref),axis=(1,2))
print("Max errors by resolution [s,m,window s]",errors)
assert (errors[-1]<[5e-5,.005,5e-5]).all()
assert (errors[-1]<errors[1]).all() and (errors[1]<errors[0]).all()
traces=[]
for mode,h in enumerate(hist):
    h=h[:np.nonzero(h[:,0]==-1)[0][0]].copy()
    gear,rpm,v,t,x,acc,torque,f,drag,fr=h.T
    assert np.all(np.diff(t)>0) and np.all(np.diff(x)>0)
    assert np.allclose([t[-1],x[-1]],fine[mode,base,:2],atol=1e-9,rtol=1e-10)
    engaged=gear!=0
    if mode:
        assert np.all(gear==mode) and np.array_equal(rpm,np.arange(4500,5751,25))
    else:
        assert np.array_equal(np.unique(gear),np.arange(7)) and (~engaged).sum()==45
        assert abs(v[-1]*3.6-255)<1e-8
    assert np.allclose(rpm[engaged],v[engaged]*60*np.array(ratios)[gear[engaged].astype(int)-1]/1.94)
    assert np.allclose(torque[engaged],np.interp(rpm[engaged],nodes,curves['anchored']))
    assert np.allclose(f,np.minimum(.90*W[base],.85*torque*2*np.pi*rpm/(60*v)))
    assert np.allclose(drag,air[base]*v*v) and np.allclose(fr,W[base]*roll[base])
    assert np.allclose(acc,(f-drag-fr)/M[base])
    v*=3.6
    traces.append(h)

for path,rows in (("drive.csv",traces[0]),("trace.csv",np.vstack(traces[1:]))):
    with open(path,"w",newline="") as f:
        w=csv.writer(f)
        w.writerow("gear rpm speed_kmh time_s distance_m accel_m_s2 torque_Nm tractive_N drag_N rolling_N".split())
        for row in rows:
            values=list(row)
            values[0]=int(values[0])
            if not row[0]: values[1]=values[6]=""
            w.writerow(values)
with open("scenarios.csv","w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["id",*grid,"drive_s","drive_m",*[f"gear{g}_{k}" for g in range(1,7) for k in ("s","m","window_s")]])
    for i,case in enumerate(cases):
        w.writerow([i,*case,*fine[0,i,:2],*fine[1:,i].flatten()])
summary=dict(cuda=meta,max_error_s_m_window_s=errors.tolist(),scenario_count=len(cases),
             drive_samples=len(traces[0]),nominal=fine[:,base].tolist(),
             minimum=fine.min(axis=1).tolist(),maximum=fine.max(axis=1).tolist(),
             speed_bounds_kmh=[[h[0,2],h[-1,2]] for h in traces])
Path("verified.json").write_text(json.dumps(summary,indent=2)+"\n")
print("Nominal",fine[:,base],"Drive span",fine[0,:,0].min(),fine[0,:,0].max(),"samples",len(traces[0]))
