# Summer wheels, tyres and brakes

The [visual model](rims.py) replaces the wheel and brake illustrations in the assembled car. The [earlier AWD evidence](../993-turbo-awd-20261227/README.md) and suspension transforms (`../993-turbo-damper-20261229/motion.json`) remain unchanged. Each input JSON is checked against its original file manifest. The source has no common survey of the wheel, body and upright.

| Reference parameter | Front | Rear |
|---|---:|---:|
| Tyre | 225/40 ZR18 | 285/30 ZR18 |
| Nominal diameter | 637.2 mm | 628.2 mm |
| Wheel | 8J × 18 ET52 | 10J × 18 ET40 |
| Brake disc diameter × thickness | 322 × 32 mm | 322 × 28 mm |
| Disc total height | 72 mm | 68 mm |

[Porsche Classic tyre approvals, p. 10](https://files.porsche.com/f/332100/4b3ae76046/summer-tyres-classic-20210924-schwarz-en.pdf#page=10) support the summer sizes. The model retains the ET40 rear wheel assumption. Porsche describes [18-inch hollow spokes on the Turbo](https://newsroom.porsche.com/en/press-kits/50-years-porsche-turbo/The-911-Turbo-generations.htm). The five swept blades, silver lips, recessed fasteners and red calipers follow the appearance in [Valder137’s 1997 Turbo side photograph](https://commons.wikimedia.org/wiki/File:Porsche_911_1997_Turbo_3.6_LSide_PorscheM_9June2013_(15012266682).jpg), Porsche Museum, 9 June 2013, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Geometry was drawn procedurally. No photograph or third-party wheel mesh is embedded in the new wheel surfaces.

The tyre shoulders have rounded profiles, circumferential grooves and individual shoulder blocks. The rotor has two perforated plates and a vent channel. Its 60-hole pattern per plate, bridge detail and vane layout are illustrative. The centre caps are plain. The spoke profile, lug recesses, valve stem, tyre tread and caliper casting are visual estimates. Internal spoke cavities, loaded sidewall shape, pad friction, heat transfer and brake actuation remain unknown.

**Checks.** The four moving corner groups retain their original bearings and 601 time samples each. At 30 frames per second, all 2,404 carrier matrices in an independently flattened test stage matched the original sweep. Each corner contains 14 meshes and 33,756 triangles including its bearing. The unloaded tyre width and radius agree with the previous envelope. The visual update leaves the earlier rim and suspension clearance flags open.

These surfaces provide no manufacturing dimensions, safe fit or attachment verification. The bolt-seat geometry, stud engagement, hub-face and upright survey, bearing constraints, brake mounting geometry and wheel load paths would be needed for a functional reconstruction.
