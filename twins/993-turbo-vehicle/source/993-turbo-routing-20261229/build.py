"""Run from this private snapshot directory."""
import csv
import json
import calibration
import inventory
import clearance
from pathlib import Path
import engine
import replay
import scene
import systems

data=engine.export()
data['systems']=systems.model
model=json.loads(Path('model.json').read_text())
model['systems']=data['systems']

data['sources']=json.loads(Path('sources.json').read_text())
data['pet']=list(csv.DictReader(Path('pet.csv').read_text().splitlines()))
data['objects'],data['valveFrames'],data['audit'],data['coverage'],data['routes']=scene.build(data['pet'])
model['coverage']=data['coverage']
data['placements']=list(csv.DictReader(Path('assembly24.csv').open()))
data['bench']=calibration.export()
model['crown_display_test']=data['crown_display_test']=clearance.screen()
print(data['crown_display_test'])
data['inventory']=inventory.export(data['objects'],data['pet'],data['audit'])
model['calibration']=data['calibration']=dict(inputs=data['bench']['params'],sweep='rpm.csv',warm_pull='warm_pull.csv',lift='lift.csv',register='assembly.csv',catalogue='pet.csv',row_audit='pet_gaps.csv',details='details.csv',reviewed='assembly24.csv',routes='routes.csv',stations='stations.csv',crown_check='crown_screen.csv')
Path('model.json').write_text(json.dumps(model,indent=2)+'\n')
data['replay']=replay.compare(engine.torque)
# Sensitivity to assumed volumetric efficiency at one handbook condition only.
pressure=(1.013+data['boost_gauge_bar']['handbook_4_or_5_near_4000'])*1e5
density=pressure/(287.05*(273.15+40))
flow=data['swept_cc']*1e-6*4000/120
data['air']=[dict(ve=ve,per_turbo_g_s=1000*ve*density*flow/2) for ve in (.8,.9,1.)]
html=Path('viewer.in').read_text()
assert html.count('=DATA;')==1
Path('index.html').write_text(html.replace('=DATA;','='+json.dumps(data,separators=(',',':'),allow_nan=False).replace('<',r'\u003c')+';'))
print(len(data['objects']),'mesh groups. Drive replay',data['replay'][-1]['new_s'],'s')
