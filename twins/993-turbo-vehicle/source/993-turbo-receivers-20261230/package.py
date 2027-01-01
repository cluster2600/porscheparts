"""Package only the metric inspection deliverables and test them after extraction."""
from meshdata import here, digest as sha
from isaac_smoke import reference_pose
from pxr import Usd, UsdGeom, UsdUtils
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import os, json, re

os.chdir(here)
files=['EngineInBody.usdc','Cutaway.usda','IsaacInspection.usda','isaac_smoke.py','isaac_notes.md',
       'Inspection.md','Section.png','validation.json','Mounts.usda','RejectedCaseTrial.usdc',
       'SupportAndRearStructure.step','RearStructure.step','seating.csv','axial_limits.csv','NOCA.json',
       'Assembly.png','Trial.png','vehicle.csv','motion.csv','layout-map.png']
status=json.loads(Path('validation.json').read_text())
assert all(sha(here/name)==value for name,value in status['files'].items())
assert not status['measured_fit'] and not status['isaac_run']
assert sha(here/'RearStructure.step')==json.loads(Path('NOCA.json').read_text())['sha256']['model.step']
target=here/'993-Rear-Structure.zip'
with ZipFile(target,'w',ZIP_DEFLATED,compresslevel=4) as z:
    for name in files:z.write(name,name)
with TemporaryDirectory() as folder,ZipFile(target) as z:
    tmp=Path(folder)
    assert z.namelist()==files and z.testzip() is None
    z.extractall(tmp)
    for name in files:
        path=tmp/name
        assert sha(path)==sha(here/name)
        if name.endswith(('.usda','.usdc')):
            layers,assets,missing=UsdUtils.ComputeAllDependencies(str(path))
            assert not assets and not missing and layers
            assert all(Path(x.realPath).parent.resolve()==tmp.resolve() for x in layers)
            stage=Usd.Stage.Open(str(path))
            assert stage.GetDefaultPrim().GetName()=='Turbo'
            if name=='IsaacInspection.usda':reference_pose(stage)
            body=UsdGeom.Imageable(stage.GetPrimAtPath('/Turbo/Exterior/body'))
            assert (body.ComputeVisibility(0)=='invisible')==(name in ('Cutaway.usda','Mounts.usda','RejectedCaseTrial.usdc'))
        if name.endswith('.md'):
            for link in re.findall(r'\]\(([^)]+)\)',path.read_text()):
                assert link.startswith('https://') or (tmp/link).is_file(),link
        if name.endswith('.py'):compile(path.read_text(),name,'exec')
for md in here.glob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',md.read_text()):
        if not link.startswith(('https://','http://','#')):
            assert (here/link.split('#')[0]).exists(),(md.name,link)
manifest=here/'SHA256SUMS'
manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(here)}\n' for p in sorted(here.glob('*'))
                            if p.is_file() and p!=manifest and p.suffix!='.log' and not p.name.startswith('.')))
print(target.name,target.stat().st_size,'bytes. Extracted stages resolve locally. Links and digests verified.')
