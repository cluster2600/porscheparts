# 993 GT Sleeper • viscous coupling and centre shaft

**Decision** — Retain the passive G64.51 architecture as a reference. No verified 712 or 890 Nm upgrade was identified for this branch. Restore a worn donor before characterisation. Require a measured torque–slip–temperature map and a matched shaft rating before assigning a GT torque limit.

## Parts and evidence

- Local Porsche PET, English 24 July 2017, PDF p. 191, drawing 305-10, explicitly includes G64.51. The viscous unit is **964 339 021 01**, the adjoining drive shaft **964 302 112 06** and needle cage **999 201 054 00**. Verify the applicable circlip on the donor. The [Porsche German catalogue](https://www.porsche.at/media/Kwc_Basic_DownloadTag_Component/4740-45397-124814-downloadTag/default/f5000535/1743590232/kat017-d-911-98-katalog.pdf#page=191) agrees. [Design911](https://www.design911.co.uk/p/porsche-993-viscous-clutch-96433902101/) lists the VC for the Turbo with an additional M220 condition. Check VIN and installed part before substitution. Its LSD percentage provides no front torque fraction.
- PET p. 155, drawing 301-10, lists the separate **964 421 012 24 / AX** central tube assembly, sleeve **477 521 145 A** and two **477 521 501 A** screws. The French owner's manual p. 125 describes a torsionally compliant shaft inside the tube. Keep its stiffness as a design variable. The long rotating shaft carries the modelled drive torque. The stationary housing supports and locates the assembly.
- [Partworks item 1109](https://partworks.de/Central-tube-cardan-shaft-for-PORSCHE-993-Carrera-4-964421012AX) lists Turbo 4 exchange refurbishment with straightness, bearing seating and functional surface checks. Listed unavailable when checked. For an intact shaft, [FVD 96442101221RK](https://www.fvd.net/en-ch/shop/manual-transmission-torque-tube-repair-set-964-993-includes-3-bushings-96442101221rk~p276007) offers three bearing assemblies. [Design911 96442101221X](https://www.design911.co.uk/p/torque-tube-bearing-bushing-porsche-964-c4-993-c4/) describes a 25 mm application. Confirm journal geometry in situ. That dimension alone cannot establish the shaft's torsional section. Neither repair increases the documented torque rating.
- [Porsche's history of AWD](https://newsroom.porsche.com/en/history/porsche-all-wheel-drive-milestones-lohner-porsche-cisitalia-racing-car-carrera-4-viscous-coupling-porsche-traction-management-ptm-911-turbo-15046.html) resolves the handbook's less specific terminology. The 993 directly drives the rear and transfers torque passively with slip. The later 996 oil-bath cooling arrangement is excluded.

## Calculated duty

Run `../../.venv-check/bin/python -B coupling.py` here. Local PET pp. 174 and 193 supply the gear teeth and both 31/9 final drives. The script verifies the rounded Turbo ratios against the owner's manual and checks all 486 results against the prior torque grid, a power balance and relative angular work. The 540 Nm factory reference is from p. 124. For comparison each torque is imposed at 3500 rpm regardless of the actual engine curve. Only the coupling dissipates energy in this steady-state calculation.

For input torque T, gear ratio g and assumed front torque fraction f, the VC and rotating centre shaft carry T × g × f **before** the front final drive. Slip heat in kW equals that torque times the magnitude of relative shaft rpm times π / 30000. Multiplying by seconds gives generated kJ. The CSV covers all six gears, 5/20/40% transfer, 10/50/100 rpm slip and 0.25/1/5 s. First gear at the 40% and 100 rpm corner gives the following.

| Input Nm | VC Nm | Slip kW | 0.25 s kJ | 1 s kJ | 5 s kJ |
|---:|---:|---:|---:|---:|---:|
| 540 | 824.7 | 8.64 | 2.16 | 8.64 | 43.18 |
| 712 | 1087.4 | 11.39 | 2.85 | 11.39 | 56.94 |
| 890 | 1359.3 | 14.23 | 3.56 | 14.23 | 71.17 |

These are independent imposed loads. A passive unit cannot be commanded to deliver a given fraction at a given slip. The 40% point is a sensitivity case, with no claim of a physical maximum. The 5 s case probes duration sensitivity only. No peak duration, safe temperature, heat rejection, inter-event cooling or endurance follows from this grid.

**Reality check** — Local workshop-II PDF pp. 57–58 and the [1997 Turbo procedure](https://workshop-manuals.com/porsche/911_turbo_awd/f6-3600cc_3.6l_sohc_twin_turbo/transmission_and_drivetrain/differential_assembly/viscous_coupling_differential/component_information/testing_and_inspection/) give a room-temperature front roller diagnostic of about 580–1180 N at 3 mph after 20 s. With the earlier twin's illustrative 1.94 m rolling circumference, stationary rear wheels and negligible drag, this corresponds to about 143 rpm reverse-direction differential speed and 52–106 Nm at the VC. Even the direction and magnitude differ from the high-transfer scenarios. Do not extrapolate the test into a hot capacity or assume a stock unit will produce 40% at 100 rpm.

## Requirements before upgrading

1. Record donor identity, tyre rolling circumferences, installed shaft profiles and splines, sleeve engagement, bearing spacing, runout and torsional stiffness. Characterise the VC in both slip directions across temperature and repeated events with recovery measurements. Establish allowable slip energy and torque from the tested hardware.
2. If a higher transfer curve is required, commission a matched coupling and shaft study. [Brand Engineering](https://www.brandengineering.co.uk/bespoke-custom-made-splined-shafts/) is a potential custom spline supplier only. Obtain torsional endurance, joint retention, balance and critical-speed evidence for the assembled system. No custom part is selected.
3. Validate cornering wind-up, tyre mismatch, ABS/ABD operation and hot traction on the complete vehicle. [SAE 890524](https://saemobilus.sae.org/papers/applications-viscous-couplings-traction-control-passenger-cars-890524) discusses matching slip response to handling and braking. Keep the low-transfer rear overload and high-transfer front overload cases until a measured curve replaces the assumed split.
