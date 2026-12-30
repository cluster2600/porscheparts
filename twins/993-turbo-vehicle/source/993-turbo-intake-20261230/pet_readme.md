# 993 PET engine and accessory index

Candidate index (`pet.csv`) · [Extraction and checks](pet_index.py) · PorscheFanatics comparison (`../993-turbo-20261226/body/pf-all.csv`)

This is a private finding aid for the English Porsche PET 993, Kat 017, 24 July 2017 (local source). The code checks both input hashes. Run `python3 -B pet_index.py` with Poppler's pdftotext available on this Mac.

## Scope

The index contains **2,897 candidate rows on 121 listing pages across 71 plates**. All 1xx plates contribute 1,439 rows, including the 109-00 mount plate. All 2xx plates contribute 401 fuel, exhaust, turbo and related rows. The other 1,057 rows cover adjacent systems including clutch and release (301-00/05), power steering (403-01 to 04), cooler support and compartment trim (801-15/25 and 807-15), compressor and mount (813-15/20), engine electrics and vehicle wiring (901–902), switches and other 903 listings, instruments (906) and cruise (907). The engine electrics plates are 901-00/01/02 with control units at 901-03 and engine looms at 902-20. Some neighbouring plates include non-engine equipment.

Of 2,788 numbered rows there are 2,217 distinct compact number strings. Another 109 positions lack a number. These include cut lengths, cross-references, variants and placeholders. The counts include all market and year alternatives on selected plates. They cannot establish an installed part count or an order list.

## Reading a row

- `page` counts physical PDF pages starting at one. `plate` and `position` identify the catalogue illustration and item, preserving parentheses and symbols. Compact numbers omit blanks and retain printed suffixes where present. Read as text to preserve leading zeros.
- `description`, `remark`, `qty` and `model` retain wrapped text and the first quantity. The heading is separate in `plate_context`. Continuation text and symbols may require visual confirmation. Page 350 needed an explicit correction for shifted columns and joined position 9 with number 901 501 305 20.
- `turbo_explicit` means a row model field points to Turbo, M64.60 or G64.51 without an identified competing model. `other_explicit` denotes another detected variant or explicit Turbo exclusion. `mixed` denotes shared rows or model information in the header alone, including generic lines in the Turbo charger plate. `unspecified` covers the remainder. The counts are 181, 332, 782 and 1,602 respectively. Always check equipment, production dates and the illustration. A part-number prefix alone never establishes fit.
- `pf_hits` counts same-plate compact number occurrences across the two local PorscheFanatics publications. An R suffix on the repair-kit plate is ignored. 2,486 numbered rows matched at least one occurrence and 302 did not. The publications have different editions, suffix handling and coverage. Repeated numbers do not represent independent measurements.
- Seven direct regression checks cover the short engine, both valve types, oil pump, intercooler, left turbo and turbo pump bracket. For example, page 54 shows the intake valve shared across several engines, while page 55 labels the exhaust valve M64.60. The bracket on page 144 relies on section context and the same number appears on page 580 with an explicit M.64.60 qualifier.
