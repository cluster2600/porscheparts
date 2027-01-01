# 993 Turbo · Direct electric windscreen sensitivity at −12 °C

**At normal loads the 20-minute target requires about 464 W reaching the modelled glass. At heavy loads the 100 A source is insufficient.** No measured rating of a commercially available windscreen is inferred.

Five threshold calculations (`glass_targets.csv`) · Forty cases (`glass_cases.csv`) · Capped-power summary (`glass.json`) · [Run the model](glass.py)

## Evidence and assumptions

[Promotive](https://shop.promotive.com.au/shop/heated-windscreen-for-911-964-993/) lists a laminated, dual-circuit option for 964/993 applications. [Biesheuvel](https://www.biesheuvel.nl/en/porsche-911-964-fits-993-also-1989-93-tinted-heated) also lists a 993-compatible product. The latter describes a generic protection rating. It gives no measured output on this car. Neither source established the continuous power, heated area, heat uniformity, duty limits or exact compatibility with this vehicle. Product current remains null in the twin data.

The [two-face cold-soak model](defrost.py) now accepts a uniform mid-laminate heat source. Half its net power enters each face of the representative 0.9 m² patch. Both the melt energy and interior moisture balance remain active. The factory handbook (P993-Manuel de Bord.pdf · PDF p. 58) directs air to the screen and side outlets and disables recirculation. The reduced blower trial assumes 90 m³/h outside air, 80% to the glass, a 12 A indoor load and no heat pump, outdoor fan or engine heat. It departs from the factory maximum blower setting. The 14 V bus and 85% fraction reaching the patch are estimates. The latter accounts for heat elsewhere in the screen and supply losses. These are theoretical energy budgets, without any claim of adjustable current or continuous-duty capability in a specific product.

| Loads and reserve | Current allowed for glass | Time to melt and dry if fully used | Ice left after one hour |
|---|---:|---:|---:|
| 35 A vehicle, no reserve | 53 A | 11.0 min | 0 g/m² |
| 35 A vehicle, 10 A reserve | 43 A | 16.0 min | 0 g/m² |
| 60 A vehicle, no reserve | 28 A | Over one hour | 25.5 g/m² |
| 60 A vehicle, 10 A reserve | 18 A | Over one hour | 440 g/m² |

The first whole amp meeting the 20-minute goal is **39 A** at the assumed bus and deposition fraction. That gives 546 W electrical input and 464 W reaching the patch. It clears in 19.7 minutes at 86 A total vehicle draw under normal loads. Heavy loads require 111 A available before a reserve, or 121 A with 10 A held back. Increasing outdoor heat loss from 14 to 30 W/m²K raises the threshold to 53 A. The model's cabin remains near −8 °C after an hour at the nominal threshold. Ice clearance and cabin heating are separate needs.

The solver tests five sets of assumptions, two vehicle loads, two reserve policies and both a threshold cap and full budget. The threshold and next lower whole amp are checked with one-second and half-second steps. Each case checks heat and moisture closure. The model does not predict cleared field of view, hot spots, glass stress, side-glass visibility, re-icing after switching off or physical fit. Retain the independent heat source until an actual screen is characterised and cold-soak tested. Run `python -B glass.py` in this folder.
