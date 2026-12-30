# Case fittings, pressure sender and DME harness

[Display code](joints.py) · Porsche PET 911 94, English, 24 July 2017 (local source) · Local parts index (`pet.csv`)

Each mesh represents one catalogue position. The names below belong to the **Joints** group except for **DMEHarness** in **DME** and the two optional intake examples. Where PET lists alternatives, the scene contains one representative shape. The catalogue does not establish the installed part on an individual engine.

| Mesh | Plate · position | PDF pages | Porsche number | Evidence and placement |
|---|---|---|---|---|
| CaseRetainingBar | 101-05 · 38 | 34, 37 | 993 101 151 50 | A loop and bent foot above the left case approximate the drawing. The case boss is unknown. |
| CaseBarScrew | 101-05 · 39 | 34, 37 | 900 075 355 02 or 900 075 355 01 | One nominal M6 × 16 fastening beside the clip. PET lists combination and hex-head alternatives. |
| CaseBarClip | 101-05 · 40 | 34, 37 | 999 511 153 02 | One 8 × 15 clip. Its orientation and the item retained by the clip are unresolved. |
| CaseCoverPlate | 101-05 · 41 | 34, 37 | 993 126 130 51 | Small plate shown by the left case end near the timing drive. The exact seat and fixing holes are unknown. |
| ShaftIntermediatePiece | 103-15 · 31 | 63, 65 | 993 105 275 52 | The drawing groups this item with intermediate shaft 24 and bearing 29. A narrow collar marks the shaft axis near the pump. The axial stack and motion are unknown. The M64.21–24 plug with the same callout is excluded. |
| SenderConnector | 107-10 · 43 | 91, 93 | 993 107 032 52 | Schematic connector and bracket between the existing sender and intake. |
| SenderOilPipe | 107-10 · 45 | 91, 93 | 993 107 223 51 | Connects the sender fitting to the displayed oil supply. The choice of gallery tap, tube section and bends is illustrative. |
| PET931 | 107-10 · 46 | 91, 93 | 999 703 422 40 | Hollow cap on a candidate manifold screw. The Turbo drawing lacks a leader. |
| PET932 | 107-10 · 47 | 91, 93 | 900 382 004 02 | M6 × 30 shank screw on a provisional upper intake boss. The Turbo drawing lacks a leader. |
| GuideGasket | 107-45 · 18 | 105–106 | 993 504 325 04 | Two adjoining lengths follow the upper air-guide rim as suggested by the plate. Choice of edges, section and compression remain unknown. |
| DMEHarness | 902-20 · 6 | 621–623 | 993 612 173 17, 993 612 173 19 or 993 612 173 18 | One body-side loom from the existing BodyConnector to the displaced ControlUnitSocket. The engine harness is position 5. |

The oil sender at 107-10 position 44 already appears as **OilTransmitter** in [accessories.py](accessories.py). PET lists 928 606 203 01 and 928 606 203 04. The [cap and screw hypothesis](case_details.md) remains outside the baseline engine. Neither part has a verified assignment to the sender. The display pipe adds no oil demand, pressure loss or calibration data to the engine model.

For 902-20 position 6, PET lists 993 612 173 17 through chassis 99TS3 71089 and 993 612 173 19 from 99TS3 71090. It separately lists 993 612 173 18 for Turbo M150 through 99TS3 71089. A VIN and option record are needed to select the harness. Its shortened display route has no body penetrations, wire lengths or connector pin assignments.

All shapes and placements are schematic. Static vertex checks against nearby convex hulls helped route the added parts around the existing display geometry. These checks can miss crossings and give no tolerance, operating clearance or fit evidence.
