"""GT routing trial in engine millimetres. Endpoints inherited, routing unmeasured."""

def crossover():
    # Pass between distributor and throttle bank above the temperature sender.
    return [(-119,268,152),(-151,263,153),(-164,195,153),(-164,110,154),
            (-173,-105,154),(-187,-208,151),(-186,-247,151),(-178,-268,152)]

def ignition(p,j):
    assert len(p)==11 and j in (0,1,2)
    # Stagger the three HT leads below the cooler and lift No. 6 at the right hose.
    return [*p[:2],(-109,144,254+9*j),(-101,-109,268+9*j),(-96,-177,280+9*j),
            (-146+9*j,-261,277+9*j),(-148+13*j,-304-5*j,207+11*j),p[5],
            *([(61,-371,153)] if j==2 else []),*p[6:]]

def charging(p):
    assert len(p)==6
    return [*p[:3],(-85,-111,249),(-75,-145,281),(-81,-188,301),(-83,-275,284),*p[-2:]]
