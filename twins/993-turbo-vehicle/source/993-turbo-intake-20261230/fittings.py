"""Millimetre display primitives. Head profile and tapped size are illustrative."""
import numpy as np
import trimesh as tm


def orient(mesh,p,axis):
    pose=tm.geometry.align_vectors([0,0,1],axis)
    pose[:3,3]=p
    return mesh.apply_transform(pose)


def stud(p,axis,d,length):
    body=tm.creation.cylinder(d/2,length,sections=20)
    return orient(body.apply_translation([0,0,length/2]),p,axis)


def ring(p,axis,inner,outer,width):
    return orient(tm.creation.annulus(inner/2,outer/2,height=width,sections=32),p,axis)


def nut(p,axis,d):
    m=tm.creation.annulus(d/2,d*.91,height=.8*d,sections=24)
    # Keep the bore circular inside six flats.
    v=m.vertices.copy()
    outside=np.hypot(*v[:,:2].T)>d*.7
    a=np.arctan2(v[outside,1],v[outside,0])
    v[outside,:2]*=(np.cos(np.pi/6)/np.cos(a%(np.pi/3)-np.pi/6))[:,None]
    m.vertices=v
    return orient(m,p,axis)


def bolt(p,axis,d,length,head='hex'):
    shaft=stud(p,axis,d,length)
    mult,h,n={'hex':(.93,.65,6),'socket':(.8,1.,24),'pan':(.94,.55,24),
              'round':(.89,.55,24),'flange':(.91,.73,6)}[head]
    cap=tm.creation.cylinder(mult*d,h*d,sections=n).apply_translation([0,0,-h*d/2])
    parts=[shaft,orient(cap,p,axis)]
    if head=='flange':
        parts.append(ring(np.asarray(p)-.08*d*np.asarray(axis)/np.linalg.norm(axis),axis,d*1.6,d*2.25,d*.16))
    return tm.util.concatenate(parts)
