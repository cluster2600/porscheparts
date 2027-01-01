"""Use the local NVIDIA NOCA Lite terminal job offline, and check in stock F28."""
from pathlib import Path
from hashlib import sha256
import subprocess,sqlite3,tempfile,os,json
here=Path(__file__).resolve().parent
os.chdir(here)
repo=here.parents[1]
job=repo/'deploy/noca-cad/job.py'
author='sha256:bbe72ec69448ef6e06c21bdb7ef1f249945b2b15664adaa95bc4ca927db6d081'
stock='ghcr.io/cluster2600/3dprinting993-cad-author-f28@sha256:18dbfa559306a31c909480695acf0e89a9bc904c83d280065c1d9d29036fec57'
version='9f8e5467dd15b950cb00017c225e88d0e4275787'
output=Path(tempfile.mkdtemp(dir=here,prefix='noca-'))
print(output.name,flush=True)
def digest(p):return sha256(p.read_bytes()).hexdigest()
base=['docker','--host','unix://'+os.environ['TWIN_DOCKER_SOCKET'],'run','--rm','--pull=never',
      '--platform','linux/amd64','--network','none','--read-only','--cap-drop=ALL','--security-opt=no-new-privileges',
      '--user',f'{os.getuid()}:{os.getgid()}','--tmpfs','/tmp:size=256m','--cpus=2','--memory=4g','--pids-limit=128',
      '--entrypoint','python','-v',f'{here}/shelves.py:/shelves.py:ro']
def run(extra):
    return subprocess.check_output(base+extra,text=True,timeout=360).strip()
result=run(['-v',f'{job}:/job.py:ro','-v',f'{output}:/out',author,'/job.py','author','/shelves.py','/out'])
model=output/'model.step'
assert result==digest(model)
db=sqlite3.connect('file:'+str(output/'session/lite.sqlite3')+'?mode=ro',uri=True)
assert db.execute('SELECT status FROM sessions').fetchall()==[('succeeded',)]
req=db.execute('SELECT service,method,path,status_code FROM requests').fetchall()
assert req==[('terminal','POST','/command/execute',200)]
db.close()
# Independently regenerate and compare the STEP DATA section in a fresh F28.
code="""import runpy,sys,json
from build123d import import_step
from pathlib import Path
sys.argv=['/shelves.py','/tmp']
runpy.run_path('/shelves.py',run_name='__main__')
def data(name):
    body=Path(name).read_bytes().partition(b'\\nDATA;\\n')[2]
    assert body.startswith(b'#1 = ')
    return body
assert data('/tmp/model.step')==data('/model.step')
m=import_step('/model.step')
volumes=[x.volume for x in m.solids()]
assert m.is_valid and len(volumes)==5 and min(volumes)>0
print(json.dumps(volumes))
"""
volumes=json.loads(run(['-v',f'{model}:/model.step:ro',stock,'-I','-c',code]))
r=json.loads((output/'report.json').read_text())
assert all(abs(a-b)<.01 for a,b in zip(sorted(r['parts'].values()),sorted(volumes),strict=True))
receipt=dict(noca_revision=version,author_image=author,verifier=stock,route=req,session_status='succeeded',
             reference='fresh independent execution of same source, no original part reference',
             replay_step_data_identical=True,solid_volumes_mm3=volumes,sha256={p.name:digest(p) for p in
             (model,output/'report.json',job,here/'shelves.py')},physical_fit_verified=False)
(output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
(here/'active.txt').write_text(output.name+'\n')
print('Verified STEP and NOCA session',result)
