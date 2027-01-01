"""Engine-local review paths in mm. Connector seats and bend radii are unsurveyed."""

def boundary(bay):
    # Pass above the left charge riser and approach the retained connector from above.
    return [bay,(-99,397,269),(-53,419,314),(42,398,325),(90,363,276),
            (175,339,286),(274,278,298),(320,189,288),(313,151,222),(316,149,167)]


def vacuum(p):
    return [*p[:2],(-9,-142,177),(34,-193,156),(37,-240,164),
            (12,-289,183),(-37,-301,153),p[-1]]


def boost(p):
    return [p[0],(142,-116,219),(165,-113,186),*p[-2:]]


def drive(p):
    # The legacy throttle-position plug is absent on the GT. Preserve the two
    # GT drive corridor endpoints and pass over the fuel rail before descending.
    return [(-88.5,-239,170),(-88.5,-251,170),(-86,-262,180),
            (-83,-289,177),(-83,-293,150),(-83,-287,133)]
