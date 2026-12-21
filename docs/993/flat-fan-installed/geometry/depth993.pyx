# cython: boundscheck=False, wraparound=False, cdivision=True
"""Orthographic CPU depth buffer for compact review panels."""
from libc.math cimport ceil, floor, fmax, fmin

def paint(double[:,::1] vertices, long[:,::1] faces, double[:,::1] rgb,
          double[:,::1] depth, double[:,:,::1] image):
    cdef int i, x, y, k, a, b, c, left, right, top, bottom
    cdef double ax,ay,bx,by,cx,cy,det,s,t,z
    for i in range(faces.shape[0]):
        a,b,c = faces[i,0],faces[i,1],faces[i,2]
        ax,ay = vertices[a,0],vertices[a,1]
        bx,by = vertices[b,0]-ax,vertices[b,1]-ay
        cx,cy = vertices[c,0]-ax,vertices[c,1]-ay
        det = bx*cy-by*cx
        if det<=1e-10:
            continue
        left=<int>ceil(fmax(0,ax+fmin(0,fmin(bx,cx))))
        right=<int>floor(fmin(depth.shape[1]-1,ax+fmax(0,fmax(bx,cx))))
        bottom=<int>ceil(fmax(0,ay+fmin(0,fmin(by,cy))))
        top=<int>floor(fmin(depth.shape[0]-1,ay+fmax(0,fmax(by,cy))))
        for y in range(bottom,top+1):
            for x in range(left,right+1):
                s=((x-ax)*cy-(y-ay)*cx)/det
                t=(bx*(y-ay)-by*(x-ax))/det
                if s<0 or t<0 or s+t>1:
                    continue
                z=(1-s-t)*vertices[a,2]+s*vertices[b,2]+t*vertices[c,2]
                if z>depth[y,x]:
                    depth[y,x]=z
                    for k in range(3):
                        image[y,x,k]=rgb[i,k]
