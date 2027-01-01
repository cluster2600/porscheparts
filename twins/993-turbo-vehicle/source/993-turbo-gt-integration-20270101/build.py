"""Private option studies on the existing 993 Turbo vehicle. All input meshes in mm."""
from collections import defaultdict
import csv,json,sys,re
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom as G, Sdf
HERE=Path(__file__).resolve().parent
PRE=HERE.parent/'993-turbo-gt-driveline-20270101'
BASE=HERE.parent/'993-turbo-gt-clearance-20270101'
sys.path.append(str(BASE))
from mechanism import finish,geometry
if not __debug__: raise RuntimeError('Use assertions')
with (PRE/'coverage.csv').open() as fp: ITEMS={r['id']:r for r in csv.DictReader(fp)}
assert len(ITEMS)==50
ROOT='/Turbo/GT/Components'
def attr(p,key,value):
    kind={str:Sdf.ValueTypeNames.String,bool:Sdf.ValueTypeNames.Bool,float:Sdf.ValueTypeNames.Double}
    a=p.CreateAttribute('study:'+key,kind[type(value)])
    assert a.Set(value)
class Builder:
    def __init__(self,stage,alternate=False):
        self.stage=stage
        self.alternate=alternate
        self.links=defaultdict(list)
        self.records={}
        self.new={}
        self.removed=[]
        assert G.GetStageMetersPerUnit(stage)==1
        G.Scope.Define(stage,ROOT)
    def link(self,key,path):
        path=str(path)
        assert key in ITEMS and path.startswith('/Turbo/'),(key,path)
        if path not in self.links[key]:self.links[key].append(path)
    def hide(self,path):
        p=self.stage.GetPrimAtPath(str(path))
        assert p and p.SetActive(False),path
        self.removed.append(str(path))
    def mesh(self,key,name,mesh,color,parent=None):
        assert key in ITEMS and Sdf.Path.IsValidIdentifier(name),(key,name)
        if parent is None:
            parent=ROOT+'/'+key
            G.Scope.Define(self.stage,parent)
        assert self.stage.GetPrimAtPath(str(parent)),parent
        path=str(parent)+'/'+name
        assert not self.stage.GetPrimAtPath(path),path
        assert np.isfinite(mesh.vertices).all() and len(mesh.faces)>0 and mesh.faces.min()>=0 and mesh.faces.max()<len(mesh.vertices)
        p=geometry(self.stage,path,mesh)
        color=color.lstrip('#')
        assert re.fullmatch('[0-9a-fA-F]{6}',color)
        finish(self.stage,p,'Study_'+color,color,.35,.39)
        attr(p,'component',key)
        attr(p,'physicalFitVerified',False)
        self.link(key,path)
        self.new[path]=key
        return p
    def info(self,key,description,material,interfaces,behavior,unknown):
        assert key in ITEMS and key not in self.records,key
        row=dict(description=description,material=material,interfaces=interfaces,behavior=behavior,unknown=unknown)
        assert all(isinstance(v,str) and v.strip() for v in row.values()),(key,row)
        self.records[key]=row

def source():
    s=Usd.Stage.Open(str(PRE/'Twins.usdc'))
    s.SetEditTarget(s.GetSessionLayer())
    s.GetSessionLayer().timeCodesPerSecond=30
    assert s.GetDefaultPrim().GetVariantSet('design').SetVariantSelection('GTSleeper')
    return s
