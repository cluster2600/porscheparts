# US 911 Turbo · EPA laboratory results

Extract (`us.csv`) · [EPA test car archive](https://www.epa.gov/compliance-and-fuel-economy-data/data-cars-used-testing-fuel-economy) · [EPA-420-B-26-027, PDF pp. 9–10](https://www.epa.gov/system/files/documents/2026-08/fuel-economy-test-car-list-field-definitions-model-years-1999-and-earlier.pdf#page=9)

The 1996 and 1997 model years repeat the same configuration and results. Count this once. These are US dynamometer cycles. Keep them separate from consumer label values and the Swiss 1PF316 acceleration replay.

| Cycle | US mpg | L/100 km | CO₂ g/mi | CO₂ g/km |
|---|---:|---:|---:|---:|
| City | 14.1 | 16.68 | 625 | 388.36 |
| Highway | 24.2 | 9.72 | 364 | 226.18 |
| Combined as filed | 17.4 | 13.52 | — | — |

**Cycle check** — Each record has one city and one highway test. EPA names the blocks 01 and 02. Only the order above reproduces the reported combined value under [1996 40 CFR §§600.206-93(a)(3) and 600.113-93](https://www.govinfo.gov/content/pkg/CFR-1996-title40-vol16/html/CFR-1996-title40-vol16-part600.htm). The weighted harmonic mean 1/(0.55/14.1 + 0.45/24.2) gives 17.3605 mpg. Reversing the blocks gives 18.3009 mpg, still above 18.24 allowing ±0.05 mpg on each input. The same regulation specifies CO₂ in grams per mile. Conversions use 1.609344 km/mi and 3.785411784 L/US gal. Divide g/mi by 1.609344 and divide 235.214583 by mpg.

**Test configuration** — Rated 400 hp, 220 in³, compression 8.0, M6-2 six-speed manual with overdrive, 4WD and simulated A/C. The equivalent test weight group of 3,625 lb × 0.45359237 gives 1,644.27 kg. The dynamometer setting of 9.7 hp × 0.74569987 gives 7.23 kW. Neither quantity identifies road mass, drag area or a coastdown curve. The reported N/V of 44.6 rpm per mph lacks a gear identifier. The [Swiss model](../../job/profile.json) with [1.94 m rollout](../../gpu993/README.md) gives 46.34 in fifth and 35.72 in sixth using (36/37 or 30/40) × (31/9) × 1609.344 / (60 × 1.94). Keep the US figure out of gearing calibration.

## Extraction on 26 December 2026

Verified ZIP integrity and counted lines from one. The two fixed-width files have one Porsche 911 TURBO match each. Use one-based inclusive columns 7–9 (420), 10–14 (42025), 15–18, 44–47, 51–54, 55–58, 59–62, 117–120, 121–123, 124–126, 127–130, 166–190 and 204–206 for configuration. Axle ratio occupies four characters `3.44` before N/V at 59 despite the field guide listing width two. Combined mpg occupies 236–240. Counts occupy 267–268 and 269–270. Read CO₂ and mpg from 281–285 and 296–300, then add 30 to both ranges for block 02. In 1998 the CSV has 2,669 data rows, including 16 Porsche 911 Carrera 4/2 and nine Boxster rows. No Turbo appears under manufacturer 420. This only establishes absence from that file.

| Archive and record | SHA-256 of ZIP | SHA-256 of member before line splitting |
|---|---|---|
| [1996](https://www.epa.gov/sites/default/files/2016-07/96mftcl.zip) 96MFTCL.ASC line 360 | `52671da15755fa6b2fa3a242d4a99c3b8d74b29986273e2755913d9902cc11fd` | `4b153a68d64408af44d95f1f65fb2807c7186c471f177c53bedaa3bf137f1eb0` |
| [1997](https://www.epa.gov/sites/default/files/2016-07/97mftcl.zip) 97MFTCL.DAT line 353 | `27c77bc627f79ead4bf79fa313eed40fcab28b4c876e5f5eab564c2ffb25158c` | `d6bd1eb0388f595aaedd36e90700397efbe3ad2e5f8704714980265077d63f4a` |
| [1998](https://www.epa.gov/sites/default/files/2016-07/98tstcar.zip) 98tstcar.csv | `ca890887a2747b7fe0d91d93d3843b796ce02da4e16fdf36fbdace88dc1b538f` | `2d81be2e85df6440d5c1bf7cb83fd5164ddccd22bfa7cace63663972eb1dfd23` |

Field guide SHA-256 `a22dc0c6ebbac0738ceff374a2c54db630ea2c02553d0733f115681561b5f5af`. No source archive or vehicle ID is included.
