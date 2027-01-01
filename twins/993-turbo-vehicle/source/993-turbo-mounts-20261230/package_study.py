"""Package only the metric inspection deliverables and test them after extraction."""
from basis import here, sha, rows
from isaac_smoke import reference_pose
from pxr import Usd, UsdGeom, UsdUtils
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import os, json, re

os.chdir(here)
files=['EngineInBody.usdc','Cutaway.usda','IsaacInspection.usda','isaac_smoke.py','isaac_notes.md',
       'Inspection.md','InterfaceReview.csv','axial_probes.csv','Section.png','verification.json']
status=json.loads(Path('verification.json').read_text())
assert all(sha(here/name)==value for name,value in status['checked_files'].items())
assert status['checked_files']['EngineInBody.usdc'] in Path('clash-export.md').read_text()
assert len(rows(here/'InterfaceReview.csv'))==6 and len(rows(here/'axial_probes.csv'))==8
assert not status['physical_fit_verified'] and not status['isaac_runtime_tested']
target=here/'993-Turbo-Inspection.zip'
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
            assert (body.ComputeVisibility(0)=='invisible')==(name=='Cutaway.usda')
        if name.endswith('.md'):
            for link in re.findall(r'\]\(([^)]+)\)',path.read_text()):
                assert link.startswith('https://') or (tmp/link).is_file(),link
        if name.endswith('.py'):compile(path.read_text(),name,'exec')
for md in here.glob('*.md'):
    for link in re.findall(r'\]\(([^)]+)\)',md.read_text()):
        if not link.startswith(('https://','http://','#')):
            assert (here/link.split('#')[0]).exists(),(md.name,link)
manifest=here/'SHA256SUMS'
manifest.write_text(''.join(f'{sha(p)}  {p.relative_to(here)}\n' for p in sorted(here.rglob('*'))
                            if p.is_file() and p!=manifest and p.suffix!='.log' and not p.name.startswith('.')))
print(target.name,target.stat().st_size,'bytes. Extracted stages resolve locally. Links and digests verified.')
