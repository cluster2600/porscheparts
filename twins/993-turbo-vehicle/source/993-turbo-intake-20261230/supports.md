# M64/60 · engine support and timing cases

[Static display meshes](supports.py) · Local PET, 24 July 2017 (local source) · [Porsche Classic 993 parts catalogue](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf)

The assembly uses the existing crank and cam display frame. The support and timing case outlines are original schematic shapes. PET supplies component identities and arrangement. No distance was scaled from an exploded view. The actual placement of the engine in the car remains unknown.

## Engine suspension

PET 109-00, PDF pages 115–116, has a separate Turbo group beginning at item 17. The intended load path runs from the engine to bracket **993 115 103 52** (18), through four bracket-to-carrier connections to carrier **993 115 021 53** (17), then through two mounts **993 375 049 05** (21) to the body. Two alternatives for the four item 19 bolts describe the same connection set. Item 22 lists four body-side fasteners in total. The mount shape distinguishes the compliant region from the metal structure. The internals, stiffness, damping and preload are unknown.

The interface contract (`../../twins/993-engine-mount-system-f0/interface-contract.json`) still governs the unresolved engine-side attachment count and all mating geometry. Shown bosses, tabs, flanges and crossmember contours do not define any bolt pattern or measured interface. The stock illustration is independent of the prior bionic concept (`../../twins/993-engine-mount-system-f0/README.md`).

## Chain enclosures and guides

| PET illustration | Identification used in the scene |
|---|---|
| 103-05, PDF pages 56–57 | Left case 993 105 093 05, right case 964 105 094 04. Separate lids 964 105 107 01 and 108 01. Left and right adjusters 964 105 079 00 and 080 00. The dedicated M64.60 oil gallery entries are 993 107 087 51 and 088 52. |
| 103-10, PDF pages 60–61 | Left guide 964 105 029 00 and tensioner blade 964 105 043 02. The blade is above the chain loop in the display. |
| 103-15, PDF pages 63–64 | Right guide 964 105 030 00 and the same blade reference on the lower run. |

The cases straddle the two prior schematic sprocket planes. Only the previously documented family spacing separates those planes. The timing covers have visual ribs and representative hardware. Guided runs remain straight reference chains. The two pistons, guide contact surfaces, roller paths, oil feeds and spring bands are visual cues. No tooth indexing, guide deflection, chain tension, line pressure, bearing alignment or running clearance has been solved.

The individual primitives pass a positive closed-volume check. A viewer-space bounds check places them outside the fan wheel's displayed sweep. This cannot validate any physical clearance, structural performance or fit.
