# Mass accounting

The flat-fan spoiler row retains the uncut template estimate. It excludes the rear grille cuts, seals, three air guides and revised window bridge. No net mass change has been assigned.

Ledger (`mass.csv`) · Inputs by build (`components.json`) · Skin and absorber calculations (`shell_layers.csv`) · Wheel sensitivity (`drive_wheels.csv`)

Use `model` and `id` as the joint key. Each configuration has 49 active rows and one inactive wheel option. The same installed equipment must be weighed once even when it appears under multiple inspection paths. Blank means unknown or inapplicable. When present, `GTFlatFan` reuses the `GTSleeper` shell, absorber and rim assumptions. Fan mass remains unknown. Never sum configurations.

- Seven entries per configuration have **partial** estimates. The six panel entries use study area, trial gauge and assumed density. The seventh uses the nominal basis weight of the cut fibre. Exclude adhesive, fittings, beams, mechanisms, finishes and any unmeasured portions from those estimates. The [shell calculations](shell.md) describe the assumptions.
- Each active wheel option carries its previously calculated four-rim **gross proxy** sensitivity in a separate excluded column. The [simplified shapes](drive.md) can overlap and omit features. No assembled wheel mass or saving follows.
- The [engine data](engine_results.json) contain mass flow rates, which cannot establish part mass. Filled display volumes, supplier component weights, vehicle targets and assumed material substitutions provide no measured totals.

No stock or installed assembly has a matched weighing here. Keep total saving and vehicle mass open. Record the complete removed and installed assemblies on the same calibrated scale with the same fluids, trim and hardware boundaries. Reconcile those results with a matched whole-car corner weighing. Regenerate with `python mass.py` after component and subsystem reports are complete.
