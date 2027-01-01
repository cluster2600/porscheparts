"""Secondary contacts introduced or removed by the new service paths."""
import csv
from pathlib import Path
from probe import pairs,read,Usd,np,fcl

PRE=Path('../993-turbo-gt-sleeper-20270101')
def run():
    old=Usd.Stage.Open(str(PRE/'GTSleeper.usdc'))
    s=Usd.Stage.Open('GTSleeper.usdc')
    keys={str(p.GetPath())[7:].removeprefix('Engine/') for p in s.Traverse() if p.HasAttribute('study:verifiedRoute')}
    a,b=map(read,[old,s])
    assert keys<=a.keys() and keys<=b.keys()
    def test(m):
        return {(k,n) for k,n,d in pairs(m,keys,.0005) if not n.startswith('SleeperInduction/')}
    x,y=test(a),test(b)
    print(len(keys),'changed routes;',len(x),'prior contacts;',len(y),'current;',len(x-y),'removed;',len(y-x),'new')
    def at(k,n):
        req=fcl.CollisionRequest(num_max_contacts=300,enable_contact=True)
        res=fcl.CollisionResult()
        fcl.collide(b[k].obj,b[n].obj,req,res)
        return ' '.join(str(int(round(v))) for v in res.contacts[0].pos) if res.contacts else ''
    with open('secondary.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow(['changed','against','contact','example_xyz_mm','verified_mm'])
        for k,n in sorted(x|y):
            status='new' if (k,n) not in x else ('removed' if (k,n) not in y else 'retained')
            w.writerow([k,n,status,at(k,n) if status!='removed' else '',None])
if __name__=='__main__':run()
