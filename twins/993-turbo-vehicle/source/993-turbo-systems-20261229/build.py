"""Run from this private snapshot directory."""
import json
from pathlib import Path
import engine
import replay
import scene
import systems

data=engine.export()
data['systems']=systems.model
model=json.loads(Path('model.json').read_text())
model['systems']=data['systems']
Path('model.json').write_text(json.dumps(model,indent=2)+'\n')
data['sources']=json.loads(Path('sources.json').read_text())
data['objects']=scene.build()
data['replay']=replay.compare(engine.torque)
# Sensitivity to assumed volumetric efficiency at one handbook condition only.
pressure=(1.013+data['boost_gauge_bar']['handbook_4_or_5_near_4000'])*1e5
density=pressure/(287.05*(273.15+40))
flow=data['swept_cc']*1e-6*4000/120
data['air']=[dict(ve=ve,per_turbo_g_s=1000*ve*density*flow/2) for ve in (.8,.9,1.)]
html=Path('viewer.in').read_text()
assert html.count('=DATA;')==1
Path('index.html').write_text(html.replace('=DATA;','='+json.dumps(data,separators=(',',':'),allow_nan=False)+';'))
print(len(data['objects']),'mesh groups. Drive replay',data['replay'][-1]['new_s'],'s')
