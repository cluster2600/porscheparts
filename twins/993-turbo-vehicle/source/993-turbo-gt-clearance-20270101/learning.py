"""Grouped synthetic cooler study. The heat balance is authoritative only within this model."""
import csv
import hashlib
import itertools
import json
from pathlib import Path
import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.metrics import mean_absolute_error

HERE=Path(__file__).resolve().parent
CAL=HERE.parent/'993-turbo-calibration-20261229'
spec=json.loads((HERE/'performance.json').read_text())
assert hashlib.sha256((CAL/'assumptions.json').read_bytes()).hexdigest()=='cdfebf84b43bfa85a628b006d34ad365b1813ad40a2eabd2645cac7eda94e046'
assert hashlib.sha256((CAL/'rpm.csv').read_bytes()).hexdigest()==spec['source_sha256']['rpm.csv']
air=json.loads((CAL/'assumptions.json').read_text())['air']
with (CAL/'rpm.csv').open(newline='') as f:
    reference=next(r for r in csv.DictReader(f) if r['case']=='central' and float(r['rpm'])==5750)
assert float(reference['brake_kW'])==spec['standard']['power_kW']==300
demand=float(reference['total_air_g_s'])/1000*spec['sleeper']['power_kW']/300
ref_rise=float(reference['charge_C'])-air['ambient_C']
names=['ua_W_K','feed_kg_s','bypass','loss_kPa','ambient_C','ingestion_K','compressor_efficiency','volumetric_efficiency']
labels=['Core conductance','Duct airflow','Core bypass','Charge pressure loss','Ambient temperature','Air heated before core','Compressor efficiency','Volumetric efficiency']
seed=993
rng=np.random.default_rng(seed)

def thermal(x):
    ua,feed,bypass,loss,ambient,ingestion,eta,ve=x.T
    hot=demand*air['cp']
    cold=feed*(1-bypass)*air['cp']
    small=np.minimum(hot,cold)
    cr=small/np.maximum(hot,cold)
    ntu=ua/small
    effectiveness=-np.expm1(ntu**.22/cr*np.expm1(-cr*ntu**.78))
    assert np.all((effectiveness>0)&(effectiveness<1))
    flow=spec['sleeper']['displacement_cc']*1e-6*6500/120*ve
    inlet=ambient+273.15
    charge=inlet+ref_rise
    for _ in range(80):
        ratio=(demand/flow*air['gas_constant']*charge+1000*loss)/air['pressure_Pa']
        compressor=inlet*(1+(ratio**(1-1/air['gamma'])-1)/eta)
        watts=effectiveness*small*(compressor-inlet-ingestion)
        updated=compressor-watts/hot
        if np.max(abs(updated-charge))<1e-8:break
        charge=updated
    else:raise ArithmeticError('charge balance did not converge')
    assert np.all((ratio>1)&(compressor>charge)&(charge>inlet+ingestion))
    assert np.max(abs((compressor-charge)*hot-watts))<1e-4
    return charge-inlet,watts/1000,ratio

# Entire groups share a hypothetical core, duct and pressure loss. Never split their weather rows.
designs=rng.uniform([450,.50,0,4],[1500,2,.25,24],size=(150,4))
conditions=np.array(list(itertools.product([15,25,35],[0,8,16],[.62,.70,.78],[.88,.98])))
n=len(conditions)
features=np.column_stack([np.repeat(designs,n,axis=0),np.tile(conditions,(len(designs),1))])
groups=np.repeat(np.arange(len(designs)),n)
train=groups<120
test=~train
assert not set(groups[train]).intersection(groups[test]) and len(np.unique(designs,axis=0))==150
rise,heat,ratio=thermal(features)
x=features[test]
y=rise[test]
model=ExtraTreesRegressor(n_estimators=96,random_state=seed,n_jobs=1)
model.fit(features[train],rise[train])
pred=model.predict(x)
err=np.abs(pred-y)
mae=float(err.mean())
baseline=mean_absolute_error(y,np.full_like(y,np.median(rise[train])))
# A stricter comparator knows each weather/efficiency row but has no design information.
condition_median=np.median(rise[train].reshape(-1,n),axis=0)
condition_mae=mean_absolute_error(y,np.tile(condition_median,30))
assert mae<baseline and mae<condition_mae and np.isfinite(pred).all()
importance=[]
for j,name in enumerate(names):
    scores=[]
    for _ in range(8):
        shuffled=x.copy()
        v=shuffled[:,j].reshape(-1,n)
        if j<4:v[:]=v[rng.permutation(30),:]
        else:v[:]=v[:,rng.permutation(n)]
        scores.append(mean_absolute_error(y,model.predict(shuffled))-mae)
    importance.append(dict(feature=name,label=labels[j],mae_increase_K=round(float(np.mean(scores)),3)))
importance.sort(key=lambda r:r['mae_increase_K'],reverse=True)
screen=2*ref_rise
rows=[]
for i in np.argsort(-y):
    row=dict(design=int(groups[test][i]),**{k:round(float(v),6) for k,v in zip(names,x[i])})
    row.update(simulated_rise_K=round(float(y[i]),3),simulated_charge_C=round(float(y[i]+x[i,4]),3),
               predicted_rise_K=round(float(pred[i]),3),absolute_error_K=round(float(err[i]),3),
               heat_kW=round(float(heat[test][i]),3),above_screen=bool(y[i]>screen))
    rows.append(row)
for fname,data in [('learning_heldout.csv',rows),('learning_importance.csv',importance)]:
    with (HERE/fname).open('w',newline='') as file:
        writer=csv.DictWriter(file,fieldnames=data[0])
        writer.writeheader()
        writer.writerows(data)
summary=dict(status='synthetic 4.0 L trade study only',seed=seed,sklearn=sklearn.__version__,numpy=np.__version__,
    cases=len(features),train_designs=120,test_designs=30,test_cases=len(x),rpm=6500,assumed_total_air_kg_s=demand,
    mae_K=round(mae,3),p95_abs_error_K=round(float(np.quantile(err,.95)),3),max_abs_error_K=round(float(max(err)),3),
    baseline_mae_K=round(float(baseline),3),condition_only_mae_K=round(float(condition_mae),3),
    reference_rise_K=round(ref_rise,3),screen_rise_K=round(screen,3),high_rise_cases=int(sum(y>screen)),
    missed_high_rise_cases=int(sum((y>screen)&(pred<=screen))),false_alarm_cases=int(sum((y<=screen)&(pred>screen))),
    importance=importance,worst_case=rows[0],measured_charge_C=None,hardware_validation=False)
(HERE/'learning.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
print('Held-out test',len(y),'cases, MAE',summary['mae_K'],'K vs',summary['baseline_mae_K'],'K')
