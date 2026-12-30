"""Conditional 993 LH carrier triangulation. No photos, network or changes to source geometry.
Source page https://autobahnparts.com/part/porsche-911-993-oem-rear-left-spindle-wheel-carrier-hub-99333115501
Image base https://blobs.autobahnparts.com/media/Default/Porsche/Parts/
1-24.jpg f5a50f6c5634a84412ba6667accf1720c5dc10795a8bfa6f9705767a7ee46daa
4-24.jpg 65cd38706d24dc9284012da41007b2d36af474d3090980c106b48f31e96b1be4
Check identity against 6-19.jpg (cast 993 331 155 01) and PET 501-00.
Independent orientation check, inboard view with shaft and carrier fork
https://blobs.autobahnparts.com/media/Default/Porsche/911/Parts/4-160.jpg
Gallery https://autobahnparts.com/part/porsche-993-left-rear-suspension-section
The 5 x 130 mm hub circle is the only length datum. Assumes same stud order and hub
clocking, common lens, centred frames, square pixels, no lens distortion. The bare
flange sits inboard of the wheel contact face by the disc hat mounting thickness.
"""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

# 1600 x 1200 pixels from top left. First five centres near the flange, then tips.
picks = np.array([
    [[489,554],[697,565],[800,832],[639,940],[465,775],
     [389,587],[607,605],[722,894],[558,1003],[378,819]],
    [[265,350],[325,251],[320,578],[232,823],[210,642],
     [101,328],[143,212],[113,557],[58,817],[61,637]]])
# Approximate inner apertures of the two ears, upper ear partly hidden in side view.
fork = np.array([[[1309,462],[1380,360]],[[1293,582],[1402,574]]])
angles = np.arange(5)*2*np.pi/5
base = np.c_[65*np.cos(angles),65*np.sin(angles),np.zeros(5)]
weights = np.ones((2,10,1))
weights[:,:5] = .6
weights[1,[0,4]] *= .1  # obscured roots
start = [-.46,.63,-2.13,-55,39,385,-1.20,.38,-2.03,-121,-15,306,35,1450]


def reconstruct(fixed_f=None, ears=fork):
    def project(cam,xyz,f):
        q = xyz @ Rotation.from_rotvec(cam[:3]).as_matrix().T + cam[3:]
        return q[..., :2]/q[..., 2:]*f + [800,600]

    def error(x):
        f = x[13] if fixed_f is None else fixed_f
        points = np.r_[base,base-[0,0,x[12]]]
        return np.stack([project(c,points,f) for c in x[:12].reshape(2,6)])-picks

    fit = least_squares(lambda x:(error(x)*weights).ravel(),start if fixed_f is None else start[:-1])
    assert fit.success
    cameras = fit.x[:12].reshape(2,6)
    f = fit.x[13] if fixed_f is None else fixed_f
    def triangulate(pair):
        return least_squares(lambda pt:(np.stack([project(c,pt,f) for c in cameras])-pair).ravel(),
                             [-65,120,205])
    u,v = map(triangulate,ears)
    assert u.success and v.success
    m = (u.x+v.x)*.5
    bolt = v.x-u.x
    x = bolt*[1,1,0]
    x /= np.linalg.norm(x)
    up = np.cross([0,0,1],x)
    dx,dz = m@x,m@up
    return dict(focal_px=f,stud_projection_mm=fit.x[12],cameras_rotvec_translation=cameras.tolist(),
                root_tip_weighted_rms_px=np.sqrt(np.mean(fit.fun**2)),
                tip_rms_px=np.sqrt(np.mean(error(fit.x)[:,5:]**2)),
                ear_rms_px=np.sqrt(np.mean(np.r_[u.fun,v.fun]**2)),
                ear_midpoint_stud_frame_mm=m.tolist(),ear_separation_mm=np.linalg.norm(bolt),
                radius_mm=np.hypot(dx,dz),inboard_from_bare_face_mm=m[2],
                projected_bolt_frame_xz_mm=[dx,dz],
                inward_slope=bolt[2]/np.linalg.norm(bolt[:2]))


def clocked_xz(result, degrees):
    # Zero means that the projected eye bolt is longitudinal. Clocking is unknown.
    a = np.radians(degrees)
    x,z = result['projected_bolt_frame_xz_mm']
    return np.array([x*np.cos(a)-z*np.sin(a),x*np.sin(a)+z*np.cos(a)])



def placement(top,hub,base,et,photo=None,hat=8.,clock=None):
    """Positive bolt axis points forward and inboard. All placements remain hypotheses."""
    from scipy.optimize import brentq
    if photo is None:
        photo=measured
    def compute(angle):
        x,z=clocked_xz(photo,angle)
        a=np.radians(angle)
        axis=base@np.array([np.cos(a),-photo['inward_slope'],np.sin(a)])
        axis/=np.linalg.norm(axis)
        offset=[x,et-hat-photo['inboard_from_bare_face_mm'],z]
        return hub+base@offset,axis
    def orthogonal(angle):
        eye,axis=compute(angle)
        return (top-eye)@axis
    if clock is None:
        clock=brentq(orthogonal,-35.,30.)
    eye,axis=compute(clock)
    # Approximate ball centre 12.5 mm past the inner face of the trailing ear.
    ball=eye-axis*(.5*photo['ear_separation_mm']+12.5)
    return eye,ball,clock

measured=reconstruct()

if __name__ == '__main__':
    nominal = reconstruct()
    print(json.dumps(nominal,indent=2))
    assert nominal['tip_rms_px'] < 4 and nominal['ear_rms_px'] < 5
    # One-factor scenarios, not tolerances or confidence limits.
    for f in [1200,1450,1700]:
        r = reconstruct(f)
        print('focal',f,'inboard',round(r['inboard_from_bare_face_mm'],1),
              'radius',round(r['radius_mm'],1),'XZ',clocked_xz(r,0).round(1))
    for a in [-20,-10,0,10,20]:
        print('clock angle',a,'XZ',clocked_xz(nominal,a).round(1))
    for y in [340,360,380]:
        alt = fork.copy()
        alt[0,1,1] = y
        r = reconstruct(ears=alt)
        print('obscured y',y,'XZ',clocked_xz(r,0).round(1))
