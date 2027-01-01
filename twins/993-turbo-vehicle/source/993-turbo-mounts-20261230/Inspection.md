# 993 Turbo · Rear engine support inspection

**Private packaging study. All six interfaces were checked. Zero have independently established physical fit.** The model places the M64/60 engine and new support group in the existing MY97 Swiss reference body. It retains the project's estimated engine pose, G64.51 and optional quarter-window intake. The physical load path is open at the crankcase and both body seats. Do not use this data for fabrication, assembly torques, roadworthiness or load prediction.

Rear body section showing the support in gold (`Section.png`)

The preview cuts the exterior and other surrounding meshes at X = −2.67 m and hides the end tin for visibility. The full metric file retains these parts. The background, finish and lighting are illustrative.

## Open the asset

- Open EngineInBody.usdc (`EngineInBody.usdc`) directly in an OpenUSD viewer or an Omniverse application. The self-contained scene uses metres, kilograms and Z up. The default prim is `/Turbo`. X points forward, Y left. Scrub 0–600 at 30 fps to inspect the existing replay.
- Open Cutaway.usda (`Cutaway.usda`) for an unobstructed view. It hides the exterior, trim, liner, intake, chassis markers, cabin and engine end panels. Select `/Turbo/Engine/SupportStudy` and frame the selection. Inspect the four bolts from the back and rotate beneath the bracket to see the folded lower tab.
- Open IsaacInspection.usda (`IsaacInspection.usda`) for the frozen initial pose with a physics scene and one kinematic engine. Keep both USDA files beside the USDC. The three invisible guide colliders cover simplified internal volumes. There are no physical mount constraints or dynamic vehicle controls. NVIDIA explains [kinematic control](https://docs.omniverse.nvidia.com/kit/docs/omni_physics/latest/dev_guide/rigid_bodies_articulations/rigid_bodies.html). [Headless inspection procedure](../993-turbo-receivers-20261230/isaac_notes.md) and [script](../993-turbo-receivers-20261230/isaac_smoke.py) are included. No live Isaac Sim or Omniverse Kit run has been performed.

## Six interface results

Review each interface (`InterfaceReview.csv`) · Eight projected axes (`axial_probes.csv`) · Local checks (`verification.json`)

| Interface | Result in the model | Evidence still needed |
|---|---|---|
| M64/60 to bracket | Four candidate bores. Neither crankcase shell is intersected along any of their axes. | Matching case and bracket survey with seat planes, actual stud count, directions and projections |
| Bracket to carrier | Four aligned M10×20 stacks and one common face. Both sets of holes are smooth. | True hole coordinates, thread receivers, clamping arrangement, gauge and tolerances |
| Carrier to left mount | Keyed end, stud, nut and shoulder align in the study | Left recess profile, bearing faces, retention and loaded height |
| Carrier to right mount | Keyed end, stud, nut and shoulder align in the study | Independent right-side survey, retention and loaded height |
| Left mount to body | Two M8×40 heads seat on the modeled flange. No body receiver. | Left body landing, centre and direction of both holes, fastener engagement |
| Right mount to body | Two M8×40 heads seat on the modeled flange. No body receiver. | Corresponding measurements of the right landing in the same body frame |

The six records are at `/Turbo/Interfaces`. Each has sideA and sideB relationships for inspection and a false verifiedFit flag. The group is a child of the engine for display. Placing it there does not transfer loads.

## What the checks establish

The PET identities are **993 115 021 53** carrier, **993 115 103 52** bracket and two **993 375 049 05** mounts. [Porsche Technical Information 3/20, page 2](https://static.nhtsa.gov/odi/tsbs/2020/MC-10180465-0001.pdf#page=2) calls for configuring the replacement crankcase studs for the engine type. The carrier-side pattern remains unknown. [Carrier photos](https://www.fvd.net/en-us/shop/engine-suspension-bracket-carrier-993-turbo-99311502153~p248965) helped identify the folded blade and end details. [Successor mount photos](https://www.design911.co.uk/parts/99337504909/) supplied visual cues only.

Porsche Workshop III sheets 5-9 and 5-11 print 748 ±1 mm across P16 and 640 ±1 mm across P22. These are full body reference spans. The provisional assembly assumes symmetry and places the two mount axes at Y = ±374 mm. The inboard bolt on each side is 5.765 mm from the estimated P22 in XY if that correspondence is assumed. The bolt pitch and rotation are guesses. The 964 donor scan cannot verify either 993 receiving seat.

At frame zero the shortest distances from the stepped plate to the simplified case shells are 146.7 mm left and 87.9 mm right. The four +X centreline probes start from the candidate bracket exits. The two shoulder probes first meet timing covers and the two lower probes miss all tested meshes within 500 mm. The four downward flange probes meet only distant panels or sensor geometry. These probes use mesh triangles and exclude the support itself, reference markers and analytic primitives. The distances cannot size studs or spacers.

Across 32 valid STEP solids, 496 pairs showed no positive overlap. A frame-zero screen of 26,400 pairs against the vehicle found no triangle contact. The closest reported gap is **1.084 mm at the engine loom**. Treat it as a measurement priority. At 721 sampled times the bounds of 183 moving components stayed separate from the 32 study pieces. No continuous-motion, elastic deflection, thermal, fatigue or load test was performed.

## Body attribution

The prior body study used Valder137's 9 June 2013 Porsche Museum photographs under [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). [Side](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSide_PorscheM_9June2013_%2815012266682%29.jpg) · [Front left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideFront_PorscheM_9June2013_%2814826107677%29.jpg) · [Rear left](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSideRear_PorscheM_9June2013_%2814989643726%29.jpg). Adaptations include inferred geometry, mirrored regions and projected vertex colours. The export retains the source links.
