"""Reserve the nominal 16 x 5.5 inch cylindrical rim space ahead of the tank."""
from routes import *
def run():
    rays=np.load(HERE/'rays.npz')
    lower,upper=rays['donor_upper'],rays['outer_skin']
    radius=16*25.4/2
    width=5.5*25.4
    rows=[]
    systems={'empty_bay':{},**revised()}
    for cx,cy in product(range(495,626,5),range(-205,206,5)):
        ix=np.ix_(abs(y-cy)<=radius,abs(x-cx)<=radius)
        disk=((x[abs(x-cx)<=radius]-cx)**2+(y[abs(y-cy)<=radius,None]-cy)**2<=radius**2)
        lo=lower[ix][disk]
        hi=upper[ix][disk]
        z=np.arange(200.,651.,5.)
        possible=(z>=np.nanmax(lo))&(z+width<=np.nanmin(hi))
        for mode,parts in systems.items():
            allowed=possible.copy()
            for a,b,c,s,t,h in parts.values():
                if np.hypot(max(a-cx,cx-a-s,0),max(b-cy,cy-b-t,0))<radius:
                    allowed&=(z>=c+h)|(z+width<=c)
            rows.append(dict(system=mode,center_x=cx,center_y=cy,sampled_columns=len(lo),
                            missing=int((~np.isfinite(lo+hi)).sum()),available_heights=int(allowed.sum())))
    csvout('spare.csv',rows)
    for mode in systems:
        valid=[r for r in rows if r['system']==mode and r['available_heights']]
        print(mode,'centres with any vertical room',len(valid),'complete rays',sum(not r['missing'] for r in valid))
if __name__=='__main__':run()
