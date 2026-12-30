# PorscheFanatics · 993 body catalogue cross-check

25 December 2026 · Private read-only snapshot of local site data (local source) at `42105aec4c01d4d7f50d330826c9cb0b78d3d7ae`. The input paths had no working-tree changes. The website was unchanged.

12 checked body entries (`pf.csv`) · All 993 keys (`pf-all.csv`) · PDF review (`pdf/verified-data.json`) · [Rebuild checks](pf.py)

**All 12 PDF-reviewed service references match the RS catalogue transcription by number, figure and position.** Seven also appear in the US transcription. This verifies lookup consistency. The editions derive from Porsche PET and cannot establish independent measurements, current fit or an outer body surface.

## Counts and scope

Use `generationId = 993` in both data files, including references that start with other prefixes. The site’s `vehicles.json` identifies `993-turbo` as a 1995–98 Coupé within the 1994–98 generation. The seven other IDs are `993-turbo-s`, `993-carrera`, `993-carrera-4`, `993-carrera-s`, `993-carrera-4s`, `993-rs` and `993-gt2`. This study keeps the G64.51. Site metadata also lists G64.52. M491/M495 tags and wide-body similarities alone cannot identify a Turbo.

| Source | All rows | 8xx rows | 801–805 rows |
|---|---:|---:|---:|
| [RS KAT 17](https://rsworkshop.ch/downloaded/pet-porsche/993_1994-98_KATALOG.pdf) · listed | 6,240 | 2,329 | 961 |
| [US KAT 517](https://a.storyblok.com/f/332100/7be45d4171/kat517-usa-911-98-katalog.pdf) · listed | 6,624 | 2,224 | 955 |
| **oem-listed.json** | **12,864** | **4,553** | **1,916** |
| oem-parts.json · additional curated RS entries | 15 | 7 | 7 |
| **Combined rows** | **12,879** | **4,560** | **1,923** |
| Distinct reference numbers across both layers | 6,013 | 2,130 | 898 |

The 15 curated references are absent from the 5,998 listed references. Combined totals reconcile with `oem-sourcing-queue-993.json`. The 8xx filter includes 85 illustration codes covering body, fittings and trim. The narrower 801–805 selection covers 37 codes and still includes hardware. Counts represent catalogue entries across all 993 variants. Neither count is a panel count or a Turbo bill of materials.

## How to locate a part

`pf-all.csv` stores the catalogue keys, page type, source and sourcing status without bulk parts descriptions. Source IDs are `pet-993-pdf-rsworkshop` (RS) and `pet-classic-993` (US). Listed rows use `petPage` and `position`. Curated rows use `petIllustrationPage` and `petPosition`. Empty fitment lists give no positive application evidence. Look up one source with number, illustration and position together. Preserve the revision marker separately. A blank US page means the exact key was absent from the site extract.

| Figure | Part family | Checked EN PDF page | Site RS page | Site US page |
|---|---|---:|---:|---:|
| 801-00 | Coupé body in white | 343 | 217 | 333 |
| 801-40 | Front wings | 364 | 231 | — |
| 801-55 | Side sections | 369 | 235 | 358 |
| 802-03 | Front bumper cover | 385 | 248 | — |
| 802-05 | Rear bumper cover | 389 | 251 | 376 for US/SA |
| 803-20 | Wing and grilles | 404 | 262 | 391 |

The shell reference 993 500 900 00 requires vehicle data. Right front wings change between MY95 and MY96. Keep the US/SA rear cover ending 03 separate from the 02 lead. Both grille entries remain alternatives. The RS transcription marks 993 503 032 02 and 993 512 333 01 with A. The matched US grille entry has no such marker. Check the original edition before treating a marker as an engineering revision.

Five curated references list both Turbo and Carrera 4S at 802-05. Inspect 993 505 639 01 at position 8, 993 504 115/116 01 at 9 and 993 505 641/642 01 at 13 for rear supports. The two 801-25 cross-member entries have no confirmed vehicle IDs.

## Further leads from the local site

- **Manual index.** The 2001 reprint OCR in `993-manual/` contains 111 technical entries, 235 procedures and 195 torque rows. Page 19’s 1,735 mm width and 1,444 mm rear track conflict with this Turbo. Follow up the front-end procedure 50 95 55 (p. 782), underbody 51 90 19 (792), floorpan 51 73 55 (811), roof 51 03 35 (830), side section 53 55 55 (849), rear structure 53 68 56 (854) and rear spoiler 66 58 19 / 55 (948 / 955). These are OCR locators. Verify the original edition and variant before using any drawing.
- **Factory literature.** `factory-literature.json`, Kat 090, lists French handbook WKD 993 030 96 at 021-24 p. 128. Turbo repair guides WKD 483 220 and 221 (English) and 483 230 (French) appear at 011-05 p. 13. OBD II guides 483 320 and 330 appear at 013-02 p. 38. Catalogue entries alone provide no manual contents.
- **DDK forum.** Of 78 measurements tagged 993, four explicitly list 993 Turbo. They report [front ET52](https://www.ddk-online.com/phpBB2/viewtopic.php?p=249120#p249120), [rear ET40 and 25.13 lb wheel mass](https://www.ddk-online.com/phpBB2/viewtopic.php?p=249153#p249153), and [a 30 mm aftermarket spring change](https://www.ddk-online.com/phpBB2/viewtopic.php?p=541990#p541990). Do not use these to infer shell coordinates or stock ride height. Separate [aluminium bonnet](https://www.ddk-online.com/phpBB2/viewtopic.php?t=74258) and [Turbo S spoiler](https://www.ddk-online.com/phpBB2/viewtopic.php?t=74415) leads lack standard Turbo confirmation.
- **Community models.** The four entries tagged 993 are a switch tab, door-pocket reinforcement, console tray and wheel cap. The site marks one licence unverified and three for personal use. None is a shell or supports a registered exterior.
- **Sourcing.** The 8 September 2026 queue records one complete reference in the 12-row check, front bumper 993 505 311 02, with [genuine](https://www.sierramadrecollection.com/products/porsche-front-bumper-911-95-98-993-505-311-02-g2x) and [alternative](https://www.design911.co.uk/p/front-bumper-porsche-993-turbo-carrera-s-carrera-4s/) leads. The US/SA rear bumper, [spoiler](https://www.sierramadrecollection.com/products/porsche-rear-spoiler-prime-coated-911-95-98-99351251100g2x) and 03 grille have genuine candidates only. Eight references have no matched supplier. Links and statuses reflect the site snapshot. Availability, licence scope and part compatibility were not checked live.

Run `python3 -IBS pf.py` on the Mac to rebuild both CSVs. The script checks the PDF source hash recorded by the reviewer, catalogue key uniqueness, coverage totals, exact matches and queue consistency. Keep the CSV indices private.
