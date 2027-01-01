# Frame-zero support clearance screen

Tested 32 study meshes against 825 vehicle prims in EngineInBody.usdc. Of 26,400 cross-pairs, 250 received triangle tests. FCL found 0 touching or intersecting pairs.

## Contacts, nearby surfaces and attachment context

| Study mesh | Vehicle mesh | Result in mm |
| --- | --- | ---: |
| Mount21_L__CupFlange | /Turbo/Engine/Wiring0/EngineLoom | 1.084 |
| Mount21_R__CupFlange | /Turbo/Engine/Wiring0/EngineLoom | 1.084 |
| Mount21_R__CupFlange | /Turbo/Liner/SectionLip | 1.407 |
| Mount21_L__CupFlange | /Turbo/Liner/SectionLip | 1.443 |
| Mount21_R__Crimp | /Turbo/Liner/SectionLip | 1.900 |
| Mount21_L__Crimp | /Turbo/Liner/SectionLip | 1.972 |
| Mount21_R__Dome | /Turbo/Liner/SectionLip | 3.203 |
| Mount21_L__Dome | /Turbo/Liner/SectionLip | 3.277 |
| Carrier17__FoldedCrossmember | /Turbo/Engine/Tin0/EndPanels | 3.877 |
| Mount21_L__IsolatorEnvelope | /Turbo/Engine/Wiring0/EngineLoom | 4.158 |
| Mount21_R__IsolatorEnvelope | /Turbo/Engine/Wiring0/EngineLoom | 4.158 |
| Mount21_R__BeadSeal | /Turbo/Liner/SectionLip | 4.175 |
| Mount21_L__BeadSeal | /Turbo/Liner/SectionLip | 4.249 |
| Bracket18__SteppedPlate | /Turbo/Engine/CaseR0/ShellR | 87.865 |
| Bracket18__SteppedPlate | /Turbo/Engine/CaseR0/RibsR | 95.951 |
| Mount21_R__CupFlange | /Turbo/Exterior/body | 121.353 |
| Mount21_L__CupFlange | /Turbo/Exterior/body | 121.355 |
| Bracket18__SteppedPlate | /Turbo/Engine/CaseL0/ShellL | 146.718 |
| Bracket18__SteppedPlate | /Turbo/Engine/CaseL0/RibsL | 153.631 |

## Scope

All distances and witness coordinates are in millimetres about the crank origin, with X forward, Y left and Z up. The body skin is an exterior visual surface. Neither the body skin nor the engine shell supplies a measured attachment seat.

Frame 0 only. The old Carrier0 and Chassis/SupportReferences are excluded. Bounds reject pairs separated by more than 5 mm, except for explicit plate-to-case and cup-to-body checks. All cylinders and spheres cleared that bounds screen. FCL compares triangles for the remaining pairs, including visual proxies. The threshold selects candidates and has no tolerance significance.

Contact includes touching. Triangle indices are zero-based. A contact witness refers to the first reported triangle pair and can be blank on coplanar faces. The screen does not test containment, support-to-support contacts, moving parts, material compliance or physical fit. Mesh gaps are model diagnostics only.

The earlier clash-initial.csv records the pre-adjustment screen against the same vehicle. Use its contact flags for comparison only. The two original contact coordinates came from the FCL solver and may lie away from the intersecting edge.

## Reproduction

From the repository root run `.venv-check/bin/python3 work/993-turbo-mounts-20261230/clash.py --export`.

OpenUSD (0, 25, 11), python-fcl 0.7.0.11, NumPy 2.2.6.

- EngineInBody.usdc SHA-256 `c95aa382bf222ee32783df6ad84e1851923fac26f043f14ac1587b705b8a5c5a`
- evidence.json SHA-256 `13413a22f1dfff6dedd062583b8ce75c94c17479d8b2bf212029ea1b7999cb3e`
- surfaces.npz SHA-256 `367b44e505e3d716f2e9e1bbb724021b162b342ced1d1d4643a5af108bd5e9b9`
