"""Illustrative finish for the museum reconstruction. No changes to datums or wheel travel."""
from pathlib import Path
import csv
import numpy as np
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
import trimesh as tm

red='c91419'
black='11151a'
def colour(rgb):
    return list(bytes.fromhex(rgb))

def paint(m,mirror=False):
    # Keep all source vertices. Fair the lighting normals over the 12 mm reconstruction grid.
    i,j=m.edges.T
    A=coo_matrix((np.ones(len(i)),(i,j)),shape=(len(m.vertices),)*2).tocsr()
    A=A.multiply(1/np.maximum(1,np.asarray(A.sum(1)))).tocsr()
    n=m.vertex_normals.copy()
    for _ in range(18 if mirror else 44):
        n=.35*n+.65*(A@n)
    m.vertex_normals=tm.unitize(n)
    x,y,z=np.asarray(m.vertices).T
    y=abs(y)
    rgb=np.tile(colour(red),(len(x),1))
    if mirror:
        rgb[(x<-816)&(y>782)]=colour('47525d')
    else:
        # Signed distances relative to the photographed glazing outlines, in the study frame.
        top=np.interp(x,[-2420,-2240,-2037,-1790,-1500,-1170,-1010,-760],[823,985,1088,1145,1166,1170,1144,823])
        side=np.minimum.reduce([z-807+.039*(x+1370),top-z,y-462,-x-746-.83*(z-821),x+2385,abs(x+1685+.249*(z-810))-13])
        front=np.minimum.reduce([z-810,-x-535-.000354*y*y,x+983+.00031*y*y,693+.31*(x+710)-y])
        back=np.minimum.reduce([-x-2080+.00036*y*y,x+2653-.00019*y*y,479+.045*(x+2650)-y,z-887])
        glass=np.maximum.reduce([front,side,back])
        rgb[glass>-14]=colour('10151b')
        rgb[glass>0]=colour('344754')
        well=(((np.hypot(x,z-316)<353)&(y<822))|((np.hypot(x+2272,z-317)<355)&(y<858)))&(z<635)
        rgb[well|(z<179)|((z<390)&(x<-60)&(x>-2240)&(y<677))]=colour('181b20')
        assert np.sum(glass>0)>8000 and np.isfinite(m.vertex_normals).all()
    m.visual.vertex_colors=rgb
    return m

class Surface:
    """Outer intersection with the supplied triangles along one coordinate axis."""
    def __init__(self,m,axis):
        self.axis=axis
        faces=m.face_normals[:,axis]>1.e-6
        self.tri=m.triangles[faces][:,:,[(axis+1)%3,(axis+2)%3,axis]]
        self.tree=cKDTree(self.tri[:,:,:2].mean(1))
    def __call__(self,uv,offset=1.4):
        uv=np.asarray(uv,float)
        t=self.tri[self.tree.query(uv,k=80)[1]]
        a,b,c=t.transpose(2,0,1,3)
        u,v=b-a,c-a
        def cross(x,y):return x[:,:,0]*y[:,:,1]-x[:,:,1]*y[:,:,0]
        det=cross(u,v)
        delta=uv[:,None,:]-a[:,:,:2]
        s=cross(delta,v)/np.where(abs(det)>1e-7,det,1)
        r=cross(u,delta)/np.where(abs(det)>1e-7,det,1)
        hit=(s>=-1e-5)&(r>=-1e-5)&(r+s<=1.00001)&(abs(det)>1e-7)
        z=np.max(np.where(hit,a[:,:,2]+s*u[:,:,2]+r*v[:,:,2],-np.inf),axis=1)
        assert np.isfinite(z).all(),(self.axis,uv[~np.isfinite(z)][:3])
        return np.roll(np.c_[uv,z+offset],self.axis+1,axis=1)

def path(points,step=11):
    p=np.asarray(points,float)
    return np.vstack([*[np.linspace(a,b,max(1,int(np.linalg.norm(a-b)/step)),endpoint=False)
                         for a,b in zip(p,p[1:])],p[-1]])
def ribbon(p,radius,steps=7):
    p=np.array(p)
    tangent=tm.unitize(np.gradient(p,axis=0))
    # Transport the section frame round each curved trim strip.
    n=np.empty_like(p)
    last=np.eye(3)[abs(tangent[0]).argmin()]
    for j,d in enumerate(tangent):
        last=last-d*np.dot(last,d)
        n[j]=last=last/max(np.linalg.norm(last),1e-9)
    ang=np.arange(steps)*2*np.pi/steps
    v=p[:,None,:]+radius*(n[:,None,:]*np.cos(ang)[None,:,None]+np.cross(tangent,n)[:,None,:]*np.sin(ang)[None,:,None])
    return strip(v)

def strip(v):
    m,n,_=v.shape
    a=np.arange((m-1)*n)
    b=a//n*n+(a+1)%n
    return tm.Trimesh(v.reshape(-1,3),np.r_[np.c_[a,b,a+n],np.c_[b,b+n,a+n]],process=False)
def oval(c,axis1,axis2,n=64):
    phi=np.arange(n)*2*np.pi/n
    return np.array(c)+np.outer(np.cos(phi),axis1)+np.outer(np.sin(phi),axis2)
def bead(c,size):
    return tm.creation.icosphere(subdivisions=2).apply_scale(size).apply_translation(c)

def install(proxy,shell,folder,checked):
    flank,top,front=[Surface(shell,i) for i in (1,2,0)]
    def emit(name,tint,parts,both=True):
        if both:parts=parts+[g.copy().apply_scale([1,-1,1]) for g in parts]
        for g in parts:
            assert np.all(np.isfinite(g.vertices)) and np.isfinite(g.vertex_normals).all(),name
        proxy('Trim',name,tint,parts,'Display detail on the reconstructed museum shell. No mounting data.')
    with checked(folder/'features.csv').open() as f:
        features={r['feature']:np.array([float(r[k+'_mm']) for k in 'xyz']) for r in csv.DictReader(f)}
    with checked(folder/'seams.csv').open() as f:
        seams=list(csv.DictReader(f))
    def side(points,offset=1.4):
        return flank(np.asarray(points)[:,::-1],offset)
    joints=[]
    for key in ('hinge','latch'):
        cut=np.array([(float(r['x_mm']),float(r['z_mm'])) for r in seams if r['trace']==key])
        cut=np.vstack([[-564 if key=='hinge' else -1691,800],cut,[-551 if key=='hinge' else -1454,282]])
        joints.append(ribbon(side(path(cut)),2.3))
    joints.append(ribbon(side(path([[-551,282],[-1454,282]])),2.1))
    joints.append(ribbon(side(path([[-401,246],[-1830,244]])),3.5))
    joints.append(ribbon(side(path([[-710,808],[-1350,809],[-1875,830],[-2280,872]])),5))
    bonnet=path([(698,0),(696,352),(680,392),(594,410),(270,449),(-300,524),(-538,586)])
    joints.append(ribbon(top(bonnet),2.8))
    emit('Coachlines',black,joints)
    emit('FuelDoor',black,[ribbon(side(oval([-316,779],[65,0],[0,40])),2.1)],False)
    handle,lock,repeater=side([[-1555,713],[-1640,705],[-415,679]],3)
    emit('DoorRecess',black,[bead(handle,[91,8,23]),bead(lock,[13,7,13]),bead(repeater,[43,7,19])])
    emit('PaintHandle',red,[bead(handle+[0,11,4],[86,13,13])])
    emit('KeyCap','a8a9a7',[bead(lock+[0,6,0],[8,4,8])])
    emit('Repeater','e48220',[bead(repeater+[0,5,0],[37,6,14])])
    # The lamp plane follows the two photographed pole landmarks.
    up=tm.unitize(features['lamp_top']-features['lamp_bottom'])
    up[1]=0
    y=np.array([0,1,0])
    out=tm.unitize(np.cross(y,up))
    c=features['lamp_center']+out*19
    def ellipse(r,h):return oval(c+h*out,y*r,up*r*1.12,80)
    def shell_ring(profile):return strip(np.stack([ellipse(r,h) for r,h in profile]))
    emit('PaintNacelle',red,[shell_ring([(120,-69),(114,-10),(110,0),(104,4)])])
    emit('LampSeal','0b1016',[shell_ring([(106,1),(104,6),(95,8),(89,6)])])
    emit('Reflector','afbdca',[shell_ring([(96,6),(91,10),(84,9),(78,6),(71,5)])])
    emit('Headlight','78909a',[shell_ring([(85,7),(69,14),(41,21),(12,24),(.01,24.5)])])
    emit('Projector','283542',[shell_ring([(59,17),(52,22),(34,26),(20,27),(.01,28)])])
    emit('LensRing','d9dfe0',[ribbon(ellipse(60,18),2.1),ribbon(ellipse(81,10),1.8)])
    emit('Filament','dce7ee',[shell_ring([(24,28),(18,30),(.01,32)])])
    emit('Washer',black,[bead(features['washer']+[34,0,0],[11,14,10])])
    # Curved inset strips and intake openings follow the bumper surface.
    def panel(y1,y2,z1,z2,end=24,lift=4,n=44):
        phi=np.arange(n)*2*np.pi/n
        def profile(t):return np.sign(t)*abs(t)**.48
        rings=[]
        for k in [1,.86,.5,.1,.001]:
            yy=(y1+y2)/2+k*(y2-y1)*profile(np.cos(phi))/2
            zz=(z1+z2)/2+k*(z2-z1)*profile(np.sin(phi))/2+end*(yy-y1)/(y2-y1)
            rings.append(front(np.c_[yy,zz],lift+2*(1-k*k)))
        return strip(np.asarray(rings))
    emit('BumperGrilles','080b10',[panel(285,481,202,279,0),panel(342,737,304,383,20)])
    emit('Indicator','c4cbd0',[panel(349,544,311,378,10,10),panel(547,728,321,389,10,10)])
    emit('IndicatorFlutes','8f9a9e',[ribbon(front([[v,321+.05*(v-349)],[v,367+.05*(v-349)]],14),1,5) for v in range(373,722,11)])
    emit('GrilleSlats','343a3d',[ribbon(front(path([[301,z0],[462,z0]]),8),2) for z0 in (224,242,260)])
    emit('AirMouth','0f131b',[panel(-273,273,193,286,0),panel(-245,245,273,393,0,11)],False)
    emit('IntakeSlats','30343b',[ribbon(front(path([[-233,z0],[233,z0]]),12),3) for z0 in (218,240,262)],False)
    # Museum-style model name. No vehicle registration or dealer artwork.
    from systems import box
    emit('FrontPlinth',black,[box((929,0,334),(24,496,112))],False)
    emit('PlinthEdge','979da1',[box((942,0,h),(2,474,3)) for h in (285,383)]+[box((942,y0,334),(2,3,99)) for y0 in (-236,236)],False)
    letters={'9':'abfgcd','3':'abgcd','T':'ai','U':'bcdef','R':'abfgel','B':'abcdefg','O':'abcdef'}
    strokes={'a':(0,25,29,5),'b':(15,13,5,24),'c':(15,-13,5,24),'d':(0,-25,29,5),
             'e':(-15,-13,5,24),'f':(-15,13,5,24),'g':(0,0,28,5),'i':(0,0,5,51)}
    label=[]
    for i,ch in enumerate('993 TURBO'):
        off=(i-4)*48
        for k in letters.get(ch,''):
            if k=='l':
                label.append(ribbon([[945,off,334],[945,off+16,309]],3))
            else:
                u,v,w,h=strokes[k]
                label.append(box((944,off+u,334+v),(3,w,h)))
    emit('ModelPlate','e1e4e3',label,False)
    emit('LowerLip','17191c',[ribbon(front(path([[-250,207],[250,207]]),5),5)],False)
    emit('BonnetVent','0d1418',[ribbon(top(path([[-343,-298],[-333,0],[-343,298]]),2),10)],False)
    arms=[]
    for a,b in [((-560,-322),(-546,-578)),((-552,342),(-537,45))]:
        arms.extend([ribbon(top(path([a,b]),13),5),ribbon(top(path([(b[0]-16,b[1]-10),(b[0]-16,b[1]+495)]),16),6)])
    emit('Wipers',black,arms,False)
    shield=top([[588,0]],5)[0]
    emit('LidShield','c8a15d',[bead(shield,[28,24,7])],False)
    emit('ShieldCore','321f16',[bead(shield+[0,0,6],[18,14,4])],False)
