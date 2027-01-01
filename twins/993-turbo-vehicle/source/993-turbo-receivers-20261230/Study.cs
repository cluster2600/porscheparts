using System.Numerics;
using PicoGK;

// Display gauges only. Positive X goes into the shell. The free stud projects aft.
// No inferred pitch, engagement, receiver coordinates or clamping force.
using Library lib = new(0.4f);
Voxels Cone(float x, float end, float r, float r2)
{
    using Lattice lattice = new(lib);
    lattice.AddBeam(new Vector3(x,0,0),r,new Vector3(end,0,0),r2,false);
    return new Voxels(lattice);
}
void Save(Voxels v,string name)
{
    using Mesh mesh = new(v);
    if (mesh.nTriangleCount()==0) throw new Exception("Empty shape");
    var path = Path.Combine(args[0],name+".stl");
    mesh.SaveToStlFile(path, Mesh.EStlUnit.MM);
    using Mesh copy = Mesh.mshFromStlFile(path, Mesh.EStlUnit.MM, libSet:lib);
    if (copy.nTriangleCount()!=mesh.nTriangleCount()) throw new Exception("STL roundtrip");
    Console.WriteLine($"{name} {copy.nTriangleCount()} triangles");
}
using Voxels pad = Cone(0,23,10,16);
using Voxels bore = Cone(-2,25,5.5f,5.5f);
using Voxels land = Cone(0,3,11,11);
pad.BoolAdd(land);
pad.BoolSubtract(bore);
Save(pad,"Seat");
foreach (int length in new[] {36,59,95})
{
    using Voxels probe = Cone(-length,0,5,5);
    Save(probe,"Stud"+length);
}
