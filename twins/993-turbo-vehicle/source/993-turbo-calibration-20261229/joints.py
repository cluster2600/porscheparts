"""Static PET details and the remote harness. See joints.md for the item crosswalk."""
from math import pi, sin, cos

from systems import box, cyl, loft, tube, washer


def shapes():
    steel = 'c1cdd2'
    dark = '465867'

    # 101-05, 38–41. Loop and foot trace the silhouette on PDF page 34.
    loop = [(-96, 47+11*cos(a*pi/10), 195+11*sin(a*pi/10)) for a in range(21)]
    yield 'Joints','CaseRetainingBar',steel,[
        box((-95,45,92),(26,23,4)),
        *tube([(-96,43,92),(-96,38,116),(-96,36,195)],6),
        *tube(loop,6),box((-96,46,158),(5,23,15))]
    yield 'Joints','CaseBarScrew','b79e72',[
        cyl((-102,51,158),(-86,51,158),6),cyl((-86,51,158),(-82,51,158),11,6)]
    yield 'Joints','CaseBarClip',dark,[
        box((-91,57,158),(3,18,12)),washer(-92,66,158,4,6,12)]
    yield 'Joints','CaseCoverPlate','93aeb5',[
        box((-168,84,39),(3,23,12)),
        loft((-168,84,45),(-168,78,47),(3,23,2),(3,11,2)),
        loft((-168,84,33),(-168,90,28),(3,23,2),(3,11,2))]

    # 103-15, 31. Axis of the intermediate shaft, distinct from either camshaft.
    yield 'Joints','ShaftIntermediatePiece','c59759',[
        washer(-246.85,0,-103,12.5,13,0.7),washer(-246.15,0,-103,12.5,13.8,0.7)]

    # 107-10, 43 and 45. Part 44 already exists as accessories.OilTransmitter.
    yield 'Joints','SenderConnector',steel,[
        cyl((54,50,94),(54,50,102),17,6),
        box((52,50,100),(20,17,4)),
        loft((46,50,100),(-25,52,106),(12,9,4),(12,9,4)),
        loft((-25,52,106),(-25,113,152),(12,9,4),(12,9,4)),
        box((-25,114,152),(22,13,4))]
    yield 'Joints','SenderOilPipe','dd9445',[
        cyl((54,45,96),(54,36,96),12,6),
        *tube([(54,40,96),(54,31,100),(45,22,105),(41,16,112),(41,0,115)],9),
        cyl((41,0,115),(41,10,115),14,6)]
    # 46 and 47 are listed on PDF page 93 without leaders on page 91.
    # Place loose samples in the open area next to the sender.
    yield 'Joints','LooseRubberCap',dark,[
        cyl((36,42,139),(36,42,151),16),cyl((36,42,138),(36,42,141),19)]
    yield 'Joints','LooseM6Screw','b79e72',[
        cyl((12,41,120),(12,41,150),6),cyl((12,41,150),(12,41,154),11,6)]

    # 107-45, 18. Two adjoining edges as drawn, using the existing Guide rim.
    yield 'Joints','GuideGasket','579c90',[
        box((169,0,386),(8,590,5)),box((33,-298,386),(280,8,5)),
        *tube([(169,292,389),(169,-290,389),(162,-298,389),(-101,-298,389)],6)]

    # 902-20, 6. Link the existing engine-side boundary to the displaced DME.
    yield 'DME','DMEHarness','447c7b',[
        *tube([(335,149,167),(376,149,167),(379,226,176),(358,286,211),
               (290,302,234),(267,341,219),(267,414,219),(295,414,219)],18),
        box((289,414,219),(10,76,22))]
