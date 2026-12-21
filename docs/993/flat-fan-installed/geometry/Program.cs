using System.Numerics;
using PicoGK;
using static System.MathF;

// Deliberately unregistered section trials. X along bores, Y along crank, deck at Z=0 mm.
if(args.Length!=1 || Directory.Exists(args[0])) throw new ArgumentException("Expected a new mesh directory");
Directory.CreateDirectory(args[0]);
float Square(float x)=>x*x;
float Norm(float a,float b)=>Sqrt(a*a+b*b);
float Profile(float x,float y,float rx,float ry,float radius)
{
    float a=Abs(x)-rx+radius,b=Abs(y)-ry+radius;
    return Norm(Max(a,0),Max(b,0))+Min(0,Max(a,b))-radius;
}
float Fin(float x,float pitch)=>Abs(x-pitch*Round(x/pitch))-2;
void Save(Library lib,string name,Vector3 lo,Vector3 hi,Func<Vector3,float> field)
{
    using var solid=new Voxels(lib,new Implicit(field),new BBox3(lo,hi));
    using var skin=solid.mshAsMesh();
    skin.SaveToStlFile(Path.Combine(args[0],name+".stl"),Mesh.EStlUnit.MM);
    Console.WriteLine($"{name}: {skin.nTriangleCount()} triangles");
}

using(var fine=new Library(1f))
{
    // One prototype per feature, repeated and mirrored by the assembly script.
    Save(fine,"Barrel",new(106,-64,-130),new(208,64,-2),p=>{
        float r=Norm(p.Y,p.Z+66);
        float skin=Min(r-53,Max(r-58,Fin(p.X-117,10)));
        return Max(Abs(p.X-157)-45,skin);
    });
    Save(fine,"Head",new(196,-64,-130),new(304,64,-2),p=>{
        float skin=Min(Profile(p.Y,p.Z+66,45,45,12),
                       Max(Profile(p.Y,p.Z+66,58,58,14),Fin(p.X-206,8)));
        return Max(Abs(p.X-250)-48,skin);
    });
    Save(fine,"Divider",new(106,-8,-130),new(304,8,6),
        p=>Max(Profile(p.X-205,p.Z+62,93,62,5),Abs(p.Y)-2));
    Save(fine,"Runner",new(185,-30,-14),new(245,30,206),p=>
        Max(Abs(Norm(p.X-215,p.Y)-21.5f)-1.5f,Abs(p.Z-96)-104));
}

using(var coarse=new Library(2f))
{
    Save(coarse,"Case",new(-130,-222,-224),new(130,222,16),p=>{
        float spine=Profile(p.X,p.Z+100,99,98,52);
        float decks=Profile(p.X,p.Z+66,112,60,11);
        float sump=Profile(p.X,p.Z+180,78,30,15);
        return Max(Abs(p.Y)-202,Min(spine,Min(sump,decks)));
    });
    Save(coarse,"CamCover",new(284,-194,-140),new(376,194,8),p=>
        Max(Profile(p.Y,p.Z+66,180,56,28),
            Abs(p.X-330)-32+Min(10,Square(p.Y/55))));
    Save(coarse,"Exhaust",new(190,-200,-228),new(318,158,-106),p=>{
        float x=p.X-248,z=p.Z+182;
        float collector=Max(Norm(x,z)-25,Abs(p.Y+24)-146);
        float branch=Max(Norm(x,p.Y-120*Round(p.Y/120))-19,Abs(p.Z+153)-29);
        return Min(collector,branch);
    });
    Save(coarse,"Turbo",new(166,-346,-266),new(332,-154,-96),p=>{
        float r=Norm(p.X-248,p.Z+182);
        float casing=Profile(r,p.Y+254,70,74,30);
        float neck=Max(r-35,Abs(p.Y+254)-84);
        return Min(Max(casing,Min(14-Abs(p.Y+254),r-44)),neck);
    });
    Save(coarse,"Alternator",new(310,-340,-92),new(482,-170,92),p=>
        Max(Profile(Norm(p.X-396,p.Z),p.Y+256,70,58,12),-p.Z-68));
}

using(var bay=new Library(4f))
{
    // Side windows reserve two separate engine-air feeds. Underside remains open.
    Save(bay,"Sidewall",new(528,-372,-304),new(590,372,534),p=>{
        float side=Max(Abs(p.X-556)-6,Profile(p.Y,p.Z-115,350,395,25));
        return Max(side,-Profile(p.Y,p.Z-232,166,68,22));
    });
    Save(bay,"Crosswall",new(-568,328,-304),new(568,390,534),p=>
        Max(Abs(p.Y-356)-6,Profile(p.X,p.Z-115,550,395,25)));
    Save(bay,"Grille",new(-594,-390,490),new(594,390,562),p=>{
        float blank=Max(Abs(p.Z-520)-10,Profile(p.X,p.Y,562,362,44));
        float vent=Max(Profile(p.X-270,p.Y,200,340,24),
                       Abs(p.Y-32*Round(p.Y/32))-10);
        return Max(blank,-Min(vent,Max(Profile(p.X+270,p.Y,200,340,24),
                       Abs(p.Y-32*Round(p.Y/32))-10)));
    });
}

sealed class Implicit(Func<Vector3,float> field) : IImplicit
{
    public float fSignedDistance(in Vector3 p)=>field(p);
}
