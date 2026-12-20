# 993 Turbo M64/60 engine mass and cooling airflow

On 20 December 2026 the search for [#476](https://github.com/cluster2600/porscheparts/issues/476)
found no scoped figure for either quantity in the Porsche sources below.
Both [contradictions](../../catalog/registers/contradictions.json) remain open
for the [1995–98 road Turbo](../../twins/m64-engine-system/program.json).
Keep assembly mass null and actual airflow unknown under `M64-ACQ-0005`.

## CTR-0006 — engine mass

- Porsche’s 1995 Turbo technical data in [English](https://newsroom.porsche.com/en_AU/2020/history/porsche-klassik-magazine-911-turbo-technology-22533.html)
  and [German](https://newsroom.porsche.com/de_CH/2020/historie/porsche-klassik-magazin-911-turbo-technologie-21754.html)
  give 1,500 kg as vehicle kerb weight. This agrees with the [UK brochure,
  PDF p. 22](../../catalog/sources/src-porsche-993-turbo-brochure-uk-1995-pubstack.json).
- [Porsche Kat 097, PDF p. 96](https://files.porsche.com/f/332100/9c47c79bd8/kat097-e-atk-12-katalog.pdf#page=96),
  illustration 101-05, lists 993 100 964 FX for M64.60 from 1996. This short
  engine excludes the flywheel. The row gives no mass.
- [The 232 kg specification and 186.9 kg conversion weighing](993-engine-mass-scope-20261120.md)
  both concern the Carrera. The register’s approximate 195 kg GT2 Race
  figure lacks a registered source. The [Elferclassic transcription](../../catalog/sources/src-elferclassic-993-turbo-technical-data.json)
  gives 268 kg without a defined weighing scope. Reconsider only with a
  factory M64/60 figure in kg specifying fluid state, ancillaries and gearbox inclusion.

## CTR-0007 — cooling fan

- [Porsche Kat 017, PDF p. 78](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=78),
  illustration 105-00, positions 5 and 9, confirms the [earlier transcription](993-turbo-20261002/exports/fr/audit_contradictions.csv)
  of M64.60 housing 993 106 667 50 and impellers 964 106 015 21/22.
  [Porsche Classic Originale 05, PDF p. 37](https://files.porsche.com/f/332100/b63ef139f2/originale-05-ww.pdf#page=37)
  distinguishes the Turbo 22 from the Carrera 31. Neither table gives airflow.
- The Carrera 1,010 L/s cannot supply a Turbo baseline. [Bulletin 9702](../../catalog/sources/src-porsche-993-obd-supplement-engine-specifications-1996.json)
  concerns lifters. Elferclassic’s 1,210 L/s at 5,750 rpm remains unverified.
  Porsche’s 5,750 rpm above identifies peak power. Require a manufacturer
  airflow value in L/s with shaft identity and speed, air density and installed configuration.

Porsche publications are cited for reference only. The language editions
represent one article. Elferclassic was unavailable for a fresh reading.
No document or image was redistributed.
