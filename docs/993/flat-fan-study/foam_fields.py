"""Common OpenFOAM 2406 settings for the 993 six-outlet screens."""

def listing(items):
    return str(len(items))+"\n(\n"+"\n".join(map(str,items))+"\n)\n"

def write_fields(case, patch, speed, *, transverse=None, left_pressure=0., symmetry=()):
    def put(path, text, kind="dictionary"):
        p = case/path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"FoamFile\n{{ version 2.0; format ascii; class {kind}; object {p.name}; }}\n"+text+"\n")

    vectors = (["(0 0 %.9g)"%-u for u in speed] if transverse is None else
               ["(%.9g %.9g %.9g)"%(x,y,-u) for (x,y),u in zip(transverse,speed,strict=True)])
    inlet = "fixedValue; value nonuniform List<vector>\n"+listing(vectors)
    for field,dim,initial,feed,wall,out in [
        ("U","1 -1","(0 0 -4)",inlet,"noSlip","pressureInletOutletVelocity; value uniform (0 0 0)"),
        ("p","2 -2","0","zeroGradient","zeroGradient","fixedValue; value uniform 0"),
        ("k","2 -2","8","fixedValue; value uniform 15","kqRWallFunction; value uniform 8","inletOutlet; inletValue uniform 8; value uniform 8"),
        ("omega","0 -1","400","fixedValue; value uniform 500","omegaWallFunction; value uniform 400","inletOutlet; inletValue uniform 400; value uniform 400"),
        ("nut","2 -1","0.001","calculated; value uniform 0","nutkWallFunction; value uniform 0","calculated; value uniform 0")]:
        bc = ""
        for k in patch:
            setting = feed if k=="feed" else wall if k=="walls" else out
            if k in symmetry:
                setting = "symmetry"
            if field=="p" and left_pressure and k.startswith("L"):
                setting = f"fixedValue; value uniform {left_pressure:.10g}"
            bc += k+" { type "+setting+"; }\n"
        put("0/"+field,f"dimensions [0 {dim} 0 0 0 0]; internalField uniform {initial};\nboundaryField\n{{\n"+bc+"}\n",
            "volVectorField" if field=="U" else "volScalarField")
    put("constant/transportProperties","transportModel Newtonian; nu 2.1e-5;")
    put("constant/turbulenceProperties","simulationType RAS; RAS { RASModel kOmegaSST; turbulence on; printCoeffs on; }")
    put("system/controlDict","""application simpleFoam; startFrom latestTime; startTime 0; stopAt endTime; endTime 500;
deltaT 1; writeControl timeStep; writeInterval 100; writeFormat ascii; writePrecision 10;
runTimeModifiable false; functions {
"""+"".join(f'{k} {{ type surfaceFieldValue; libs ("libfieldFunctionObjects.so"); regionType patch; name {k}; operation sum; fields (phi); writeFields false; writeControl timeStep; writeInterval 5; log false; }}\n' for k in patch if k!="walls" and k not in symmetry)+"}")
    put("system/fvSchemes","""ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,U) bounded Gauss upwind; div(phi,k) bounded Gauss upwind;
div(phi,omega) bounded Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes { default linear; } snGradSchemes { default corrected; }
wallDist { method meshWave; }""")
    put("system/fvSolution",'''solvers {
p { solver GAMG; smoother GaussSeidel; tolerance 1e-8; relTol 0.03; }
"(U|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.05; }
}
SIMPLE { nNonOrthogonalCorrectors 0; }
relaxationFactors { fields { p 0.3; } equations { U 0.65; k 0.6; omega 0.6; } }''')
