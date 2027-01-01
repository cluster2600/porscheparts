# 993 Turbo · Front air path evidence

**The first place to look is the factory left condenser bay under the headlamp.** The lower bumper grille supplies the side passages. A longitudinal coil, flow across its face towards the left wing and discharge below the bay ahead of the tyre are plausible packaging targets. The right side serves the engine oil cooler. Neither the inner tub nor the central floor is a documented condenser outlet. This note identifies the interfaces to survey. It supplies no measured aperture or mounting coordinates.

## Porsche drawings locally

The English Porsche PET dated 24 July 2017 covers model years 1994–1998. I checked the exploded drawings and corresponding tables. Page numbers below count from the first PDF page. File SHA-256 is `b67cf3586f9a92bee5ccc8e84462515231c84ddd23c610e4a2e739fedb1166aa`.

| Drawing | What the evidence supports | Remaining check |
|---|---|---|
| 802-03, pp. 384–386 (pet-993-en.pdf) · [online diagram](https://www.design911.com/diagrams/d/40726/0) | Turbo, Turbo-Look and Carrera S/4S front bumper. Item 38 is the lower ventilation grille 993 505 551 01. Cover 993 505 311 02, beam 993 505 011 00, M573 wedges 993 575 740 00 and 993 575 738 00, two lower wedges 993 575 772 00. | Measure the actual open fraction, beam, lights, foam and seal boundaries. The illustrated grille has no dimensional scale. |
| 813-45, pp. 589–590 (pet-993-en.pdf) · [online diagram](https://www.design911.com/diagrams/d/40815/0/) | The common front condenser assembly includes core 993 573 011 01 or 02, frame 993 573 241 00, bracket 964 573 301 00, strut 993 504 139 00, blower 964 624 035 01, cowl 993 624 031 00 and two rubber buffers 999 703 365 00. | Verify the actual car's option, core revision, mating faces, stud axes and load paths. The factory list does not specify mounting a VA15 or a GTS core. |
| 801-70 and 801-75, pp. 374–377 (pet-993-en.pdf) | Turbo LH front liner 993 504 125 01 differs from the regular 993 504 125 00. The front underbody cover has separate option and chassis-number entries. | Trace the outlet with the correct liner, lower fixings and front cover in place. Do not infer the Turbo aperture from a 964 shadow or missing triangles. |

## Evidence for the direction of flow

- [Bergvill 964/993 HVAC description](https://www.bergvillfx.no/categories/964993-ventilasjon-detaljer) locates the condenser fan in the left front wing. A [993 owner's airflow account](https://forums.pelicanparts.com/porsche-964-993-technical-forum/402925-d-diagram.html) describes lateral distribution from the centre opening alongside the tub to fore-aft coolers and a downward exit. The [993 diagnostic procedure](https://rennlist.com/forums/993-forum/351059-complete-a-c-diagnosis.html) checks the air at the underside. These sources support the routing concept. They do not resolve the exact Turbo grille or shape.
- [Classic Retrofit 964/993 ElectroCooler manual, issue 1.1, pp. 6–7](https://www.design911shop.com/uploads/pdfs/964_993_AC_InstallManual_1-1.pdf#page=6) uses the factory bay under the left headlamp. [Pages 17–18](https://www.design911shop.com/uploads/pdfs/964_993_AC_InstallManual_1-1.pdf#page=17) show a top baffle, rear body stud and a separate forward bracket. [Pages 19–21](https://www.design911shop.com/uploads/pdfs/964_993_AC_InstallManual_1-1.pdf#page=19) highlight restricted undertray exhaust in 964 installations and possible arch-liner interference. These are analogous installations. The [GTS heat pump](https://www.classicretrofit.com/products/electroklima-gts-12v-electric-hvac-system-uk) was offered for earlier cars. No drilling, trimming or use of a structural mounting is established here.
- TECHART 093.320.100.009, pp. 1–2 (techart-993-964-oil-cooler.pdf) documents sensitivity of a different left-side accessory cooler to bumper insert tolerances, ambient sensor placement and hose-end space. Include these in a physical survey.

## Donor coverage

The private catalogue, scan archive and 993 research collections yielded no authenticated 993 Turbo inner-frunk scan. I rehashed the 964 Carrera 2 underside (`../../catalog/scans/scan-964-widebody-underside.json`) using the private OBJ file. Its SHA-256 `f397909141e5af2529db961641c7699d39d40c355e05245cfb1573a2974c8dc5` matches the prior audit (`../993-turbo-hvac-20261230/audit.json`). Calibration and registration to the 993 remain unknown.

I counted finite entries of `donor_upper` in the saved ray grid (`../993-turbo-hvac-20261230/rays.npz`) using inclusive 5 mm sample coordinates. X points forward, Y left and Z up from the front axle ground origin, nominal mm. These broad survey regions are independent of the new duct lofts.

| Sample area | X | Y | Hits / rays | Median highest return Z |
|---|---:|---:|---:|---:|
| Earlier central discharge vicinity | 350–550 | 175–425 | 2,082 / 2,091 | 304 |
| Left front wing vicinity | 410–730 | 460–705 | 2,592 / 3,250 | 299 |
| Lower mouth vicinity | 730–860 | 280–455 | 889 / 972 | 404 |

These returns cannot identify the material as structure, liner, removable equipment or an opening. Absence of points cannot establish clearance. An outlet that stops short of a return still needs a measured free-air path. Before any physical change, survey the exact Turbo intake and outflow sections, fittings, wire loom, mounts and chassis datums. Test installed fan pressure, recirculation and wheel clearance with the complete bumper and liner in place.
