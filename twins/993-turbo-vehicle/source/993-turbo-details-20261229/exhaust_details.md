# Exhaust and turbocharger hardware

[Source geometry](exhaust_details.py) · Porsche PET 911 94, 24 July 2017 (local source) · PET index (`pet.csv`) · Review table (`details.csv`)

The 57 detail rows on three plates describe 44 sets of parts after alternatives and one repeated joint are grouped. The scene has 182 placed examples and two loose M150 samples. The latter are equipment dependent. No vehicle option, model year or service revision is selected. Each solid represents one part, including fasteners with several joined display primitives.

## What the photographs changed

The following five product photos were inspected for visible shape. Their perspective gives no scale. All geometry was built from profiles and primitives. No photographs are included in the model.

| PET rows | Evidence | Display interpretation |
|---|---|---|
| 1696 | [FVD photo of 993 111 195 00](https://www.fvd.net/en/shop/heat-exchanger-sealing-ring-99311119500~p248943), [Porsche Nantes](https://www.boutiqueporschenantes.fr/produit/99311119500-joint-collecteur-chappement-porsche/) and [Reinz 71-24953-30 cross-reference](https://www.mhteile.com/porsche-993-abgasanlage-waermetauscher) | Stepped outer lip and raised inner edge. The 45.3 mm bore, 51.9 mm OD and 3.5 mm thickness follow Reinz. The dealer corroborates thickness. Groove and compression are unknown. |
| 1698 | [FVD replacement 999 085 001 03 photo](https://www.fvd.net/en/shop/pan-head-nut-m8-99908500103-99908500102~p241512) and [FA1 988-0833.100 dimensional listing](https://spareto.com/products/fa1-nut/988-0833-100) | Chamfered barrel with a recessed internal hex. The PET number ends in 02. FA1 lists 14 mm height, M8 × 1.25 and 8 mm key size. FVD lists 16 mm height on the alternative. The model uses the FA1 height with estimated OD and recess depth. |
| 1699 and 1812 | [FVD photo and product envelope for 944 111 205 01](https://www.fvd.net/en/shop/exhaust-seal-ring-heat-exchanger-to-turbo-loader-94411120501~p247255) | Rolled rim with a narrow flat shoulder. The listed 60 × 60 × 5 mm envelope anchors the overall dimensions. Bore and edge section remain estimates. |
| 1771–1772 | [Heritage Parts Centre photo and Dansk 1621101700 specification](https://www.heritagepartscentre.com/uk/92811124605-exhaust-sealing-ring.html) | Barrel-shaped tail seal with a raised central band, 52.27 mm bore and 26.45 mm width. The listing references both 928 111 246 05 and 06. The external contour is estimated. |
| 1780 | [Fischer Automotive catalogue, printed page 331, 161-989](https://netetrade.com/app/media/fischer-automotive-sp--z-o-o--sp-k-/files/6cf90a9c-5c7f-47a7-9c40-ea27ffcbb551.pdf#page=335) and [FVD photo of the 996 111 217 70 alternative](https://www.fvd.net/en/shop/turbocharger-gasket-seal-99611121770-96511120500~p252946) | The 89.7 × 97 mm diameters are the FA1 comparison for 965 111 205 00. The photograph guides the rounded rim only. The 996 reference has a different catalogue section. Installed thickness remains unknown. |

## Joint assignments and unresolved evidence

**202-10, PDF pages 138–139.** Rows 1696–1700 locate six rings, eight locknuts and four barrel nuts at the six head outlets, then a ring and three nuts per turbine inlet. The drawing gives totals. Opposed fastener spacing and assignment of the four barrel nuts to outer cylinders are estimates. Rows 1706–1709 give two washer and nut pairs on the transverse heating duct. Its tabs are absent in the parent model.

**202-15, PDF pages 140–142.** Row 1711 follows the two muffler straps. [Porsche Nantes lists 993 111 246 52 and 51 together](https://www.boutiqueporschenantes.fr/produit/99311124652-bague-joint-silencieux-chappement-porsche/) for rows 1721–1722. The inlet seal contour follows the displayed pipe. Rows 1724–1727 represent one screw, two washers and one nut at each inlet and tail clamp. The original unsplit tubes and closed clamp envelopes overlap the seals. The intermediate bend bands remain part of the older illustration.

Rows 1744, 1748 and 1752–1762 show catalyst and tail cover retention. The 16 locking positions use the two curved guard proxies. The full transverse shield, locking geometry and hole layout are unresolved. The 7.4 mm washer bore comes from the same 900 151 007 02 and 03 references on PET pages 83 and 132. The single formed support sits on the left for display. Rows 1763–1764 follow the lower exhaust test ports. The M150 plug and seal, rows 1767–1768, are loose because neither the option nor the port is confirmed. [Porsche Nantes identifies 993 606 105 00 as a lambda probe support](https://www.boutiqueporschenantes.fr/produit/99360610500-support-pour-sonde-lambda-porsche/). Rows 1769–1770 show a forked example on the left probe leads. Its side, hole pattern and plastic nut form remain provisional.

**202-16, PDF pages 143–144.** The heat exchanger and turbo drawings show opposite sides of one inlet joint. Rows 1699 and 1812 therefore share one pair of rings. The 14 studs in row 1786 are distributed as three inlets and four outlets per bank, consistent with the six nuts in row 1700 and eight in row 1766. Eight mating faces surround these four joints. Each face has an open centre and three or four clearance holes. The 8.8 mm holes around the M8 shanks, flange contours, thicknesses, bolt circles and stud projections are inferred. The split between faces spans the free seal envelope. Contact pressure, mating tolerances and operation remain unverified. Rows 1781–1783 follow the shield edges. Rows 1790–1792 follow both oil collection pots. Rows 1795–1798 now display both actuator linkages when inspecting their support. The existing rod envelopes are larger than a nominal M6 shank.

Rows 1808–1811 follow the small scavenge pump proxy. Nominal O-ring sizes refer to their free state. Rows 1813–1816 show mirrored return-line clips on the rising runs toward this pump. The catalogue calls position 28 a nut but illustrates a screw. The [999 072 005 01 service listing](https://www.ecstuning.com/b-genuine-porsche-parts/hex-head-bolt-priced-each/99907200501/) identifies an M6 × 12 hex bolt. That interpretation is shown with the 09 alternative unresolved.

Turbo seals with provisional inlet and outlet flange faces (`detail1699.png`)

All axes, indexing, fit-up lengths, supports and bolt patterns remain display estimates. A positive-volume check tests each mesh independently. It provides no installed clearance, fatigue, leakage or thermal qualification.
