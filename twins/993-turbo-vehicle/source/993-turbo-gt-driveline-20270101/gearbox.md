# GT Sleeper · G64.51 and both axle drives

**Keep the AWD gearbox and matched 31/9 final drives as the reference.** Evaluate the CMS thrust support first. Treat the gear and differential alternatives below as separate trials. No source checked gives the installed system a verified duty rating at 712 N·m or 890 N·m peaks. Neither value is a released operating limit.

## Donor and application checks

For the MY96-onward Turbo assumption, the handbook p. 125 and [CMS specifications](https://californiamotorsports.net/pages/porsche-g50-6-speed-transaxle-specification) corroborate the rounded forward ratios. The local Porsche PET, 24 July 2017, pp. 160–161 identifies G64.51 assembly 964 300 020 51 and case 964 301 010 55. Verify the donor stamp, actual tooth counts, cover and flange revisions before specifying parts.

- **Final drives.** PET pp. 174 and 193 pair rear 964 302 911 74 with a Z64.20 front assembly 964 349 010 22, 23 or 24. Both are 31/9. Exclude the RC rear 964 302 911 75 and front 964 349 010 52 from this build. They use 32/11. Mixing ratios would impose continuous shaft speed mismatch at equal tyre rollout. No verified higher-capacity matched 31/9 set was identified.
- **Case support.** [CMS GT3 side cover for 965T/993T](https://californiamotorsports.net/products/cms-gt3-transmission-side-cover) lists G64/51, a billet cover and ring-gear thrust bolt, retaining factory bearing, seals and hardware. PET p. 160 lists both 950 301 312 52 and 54. CMS names only the 52 of those two. Verify interchange, thrust clearance, bearing preload, backlash and loaded tooth contact. The [regular CMS 993 cover](https://californiamotorsports.net/products/cms-993-transmission-side-cover) lists C2/C4 G50/20 and G64/20.
- **Rear.** PET p. 188 specifies GKN 950 332 083 03, 22/40% locking, service set 950 332 983 08. Those percentages describe differential locking. Preserve the original as the control. [OS Giken Super Lock Type-B](https://osgiken.co.jp/porsche/LSD.php) explicitly lists the 1995–98 Turbo six-speed separately from the Carrera row that excludes 4WD. Trial low-speed lock onset and preload for road manners. [Drexler DSD-100-100-00027](https://www.drexler-automotive.com/en/products/m-diff-porsche-911-911rsr-993-996-997-g50-g64-g96) lists the G64 family with a GT-3 Race flag. Exact Turbo fit remains open.
- **Front.** Retain Z64.20 initially. If split-grip testing calls for front torque bias, compare [Drexler DSD-100-100-00331](https://www.drexler-automotive.com/en/products/m-diff-porsche-993-996-997-turbo-z64-z96) (993 Turbo Z64–Z96) and [Wavetrac 40.309.166WK](https://www.wavetrac.net/collections/porsche/products/40-309-166wk) (993 front family). Check steering effort, understeer, braking and viscous-coupling heat. Neither replaces the viscous unit on PET p. 191. For both axles confirm crownwheel offset, bolt pattern, bearing seats, side splines, flanges, oil compatibility and measured locking curves. An LSD can raise the load on one shaft. No additional pinion capacity is assumed.

## Ratio trial and loads

All 24 cases (`gears.csv`) compare the PET p. 174 gears with a hypothetical [Guard 993](https://www.guardtransmissionllc.com/products/transmission-gear-sets/993-gears/) selection. Driven/driver teeth are 42/11, 43/20, 39/25, 40/33, 36/37 and 30/40 in the reference. The trial substitutes 42/12, 37/18, 31/20 and 30/25 in gears 1–4. Guard recommends synchronized straight-cut gears particularly in 3rd and 4th for high power. Check noise for the sleeper brief. The catalogue establishes individual ratios only. Confirm G64.51 shaft and synchronizer fit, the shared 1st/2nd set, tooth form and available combinations.

| First gear, N·m | Input | Gearbox out | Rear ring at 0% front | Front ring at 40% front |
|---|---:|---:|---:|---:|
| Original | 712 | 2,719 | 9,364 | 3,746 |
| Trial | 712 | 2,492 | 8,584 | 3,433 |
| Original | 890 | 3,398 | 11,705 | 4,682 |
| Trial | 890 | 3,115 | 10,729 | 4,292 |

Multiply crank torque by tooth ratio, allocate the result at unit transfer ratio, then multiply each pinion torque by 31/9. The two ring columns show **different** imposed splits. The 40% case is illustrative. The model neglects losses, inertia, tyre limits and compliance. The taller first reduces downstream torque by 8.33% at fixed input. Matching the old wheel torque would require 9.09% more crank torque. Check launch slip energy and hill starts. Clutch demand at the specified input is unchanged.

Before assigning capacity obtain hot continuous ratings and transient duration, repetitions and recovery by gear, including both pinions, carrier and side outputs. Check shaft torsion, tooth root and contact fatigue, bearing loads, loaded case deflection and thermal balance under the measured duty including shifts, wheel hop and coast. Require instrumented endurance and teardown evidence. The blank capacity column records missing data.
