"""Visual rotation markers for the 18-inch configuration. No physical wheel interfaces."""
import numpy as np
import trimesh

def wheel(width):
    pieces=[]
    def part(m,color):
        m.visual.vertex_colors=np.tile([*color,255],(len(m.vertices),1))
        pieces.append(m)
    def ring(profile,color):
        m=trimesh.creation.revolve(np.array(profile,dtype=float),sections=96)
        m.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2,[1,0,0]))
        part(m,color)
    # shortcut: graphical tyre sections and five tapered spokes until a wheel survey is available.
    y=width/2
    silver=[192,200,206]
    ring([(224,-y+4),(263,-y),(287,-y+4),(302,-y+16),(305,-y+28),
          (305,y-28),(302,y-16),(287,y-4),(263,y),(224,y-4),(224,-y+4)],[41,47,52])
    ring([(210,-y+10),(229,-y+10),(229,y-17),(241,y-7),(241,y-3),
          (223,y-1),(209,y-6),(205,y-18),(210,-y+10)],silver)
    ring([(0,y-55),(209,y-55),(209,y-45),(0,y-45)],[46,55,61])
    ring([(0,y-40),(62,y-40),(73,y-19),(52,y-7),(0,y-7)],silver)
    ring([(0,y-8),(39,y-8),(35,y-4),(0,y-4)],[136,151,162])
    for j in range(5):
        theta=j*2*np.pi/5
        pts=[]
        for radius,half,offset,inset in [(52,37,0,12),(130,22,8,5),(177,27,6,4),(217,43,-5,12)]:
            for a in np.arange(12)*np.pi/6:
                t=half*np.cos(a)+offset
                pts.append([radius*np.sin(theta)+t*np.cos(theta),y-inset-11+11*np.sin(a),
                            radius*np.cos(theta)-t*np.sin(theta)])
        # Join the ring samples along each graphical spoke.
        faces=[]
        for r in (0,12,24):
            for i in range(12):
                a,b=r+i,r+(i+1)%12
                faces.extend([[a,b,a+12],[a+12,b,b+12]])
        spoke=trimesh.Trimesh(pts,faces,process=False)
        spoke.fix_normals()
        part(spoke,silver)
    m=trimesh.util.concatenate(pieces)
    assert np.allclose(m.bounds,[[-305,-y,-305],[305,y,305]])
    return m

def wheel_set():
    for axle,x,y,width in [('Front',0.,705.5,225.),('Rear',-2272.,752.,285.)]:
        left=wheel(width)
        for side,sgn in [('Left',1),('Right',-1)]:
            m=left.copy()
            if sgn<0:m.apply_transform(np.diag([1,-1,1,1]))
            yield axle+side,[x,sgn*y,305.],m
