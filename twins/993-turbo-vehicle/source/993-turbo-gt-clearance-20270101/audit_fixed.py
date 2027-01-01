"""Compare frame-zero contacts around revised case, barrels and heads."""
import csv
from probe import read, pairs, Usd
prior=Usd.Stage.Open('../993-turbo-gt-sleeper-20270101/GTSleeper.usdc')
current=Usd.Stage.Open('GTSleeper.usdc')
changed={str(p.GetPath())[14:] for p in current.Traverse() if p.HasAttribute('study:verifiedInternalFit')}
print(len(changed),sorted(changed)[:5])
a,b=map(read,[prior,current])
assert changed and changed<=a.keys() and changed<=b.keys()
def contacts(m):
    return {(k,n) for k,n,d in pairs(m,changed,.0005)}
x,y=contacts(a),contacts(b)
with open('housing-contacts.csv','w',newline='') as out:
    w=csv.writer(out);w.writerow(['modified_mesh','against','frame_zero','physical_gap_mm'])
    for k,n in sorted(x|y):w.writerow([k,n,'new' if (k,n) not in x else ('removed' if (k,n) not in y else 'retained'),None])
print(len(x),'previous',len(y),'current',len(y-x),'new')
