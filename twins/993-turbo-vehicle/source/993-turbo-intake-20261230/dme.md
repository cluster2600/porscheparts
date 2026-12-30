# Engine controller and wiring references

[Open the connection table](dme.csv). The study uses a Swiss 408 PS M64.60 with a G64.51 manual gearbox. The table records reference circuits for the 993 Turbo. Vehicle year, option list, DME label and harness revisions remain unknown. The connector assignments in the MY96 and MY97 Turbo service references match at all 88 positions. The diagram adds conductor data for the MY97 reference only. Applicability to this Swiss vehicle and other years requires confirmation.

## How to read the table

The 57 rows describe 53 assigned DME pins. The source column identifies the DME end regardless of current or signal direction. The function column distinguishes instances such as the six injector connectors, the two knock pickups and the four oxygen sensors. Repeated pins describe branches. Blank fields are unresolved. Terminal 9 applies only to Japan and stays outside the Swiss configuration.

| Confidence | Evidence available |
| --- | --- |
| diagram | A terminal path can be followed in the drawing. Junctions and intermediate connectors may intervene. |
| terminal | The assignment names a destination terminal or DIN circuit. Conductor details remain open. |
| trunk only | The drawing labels a common conductor up to a junction. The individual branches remain open. |
| test text over drawing | A diagnostic test and the connector list agree against a graphic. The conflict stays recorded. |
| function only | Only the DME pin and circuit function are supported. No destination cavity is assigned. |

The connector lists leave 7, 12–15, 22–25, 35–36, 41–43, 47–48, 50–52, 58–60, 64–66, 68–69, 72–73, 75, 81 and 83–86 unassigned. The schematic labels pin 7 **LCSV**. This conflicts with both lists, so 7 remains open. The [P0236 trace](decisions.md) identifies pin 57 as boost valve control via X60/4 to valve terminal 2. Switched power enters valve terminal 1 via X60/17. Purge control follows pin 61 through X60/19. Pins 8 and 29 follow test text where it disagrees with an illustration. Pin 79 stops at X1/1 contact 4 because the ABS references conflict.

The [MY97 diagnostic traces](conflict_traces.csv) supplement the pin list. The revised rows contain 42 diagram entries, two test-based choices, four terminal references and nine function-only assignments. The browser follows an exact connector name and terminal through these workshop rows only. It stops at equipment. The optional on-board computer, other model years and comparative diagrams stay outside this traversal. A common pin does not prove installed continuity.

## Harness detail

- Pin 34 has a 1.5 mm² brown trunk to junction 2. The charge temperature sender, throttle position sender and cylinder head sender returns in the table carry the 0.5 mm² branch values. Pin 53 feeds the Hall and throttle position sensors through junction 12. Pin 71 connects the two knock sensor returns at junction 11.
- X60 cavities 8 and 15 carry Hall supply and signal. Hall terminal 1 reaches X60/1 on a 0.5 mm² brown wire. The far end leaves the M5.2 view. The P0341 test circuit links X60/1 to ground 31. Air meter terminal 1 goes to terminal 31 at D133 on 0.75 mm² brown. Terminal 3 continues on 0.75 mm² green/black beyond this view. P0101 links the supply to X4/1 cavity 1.
- For the revised sensor plugs introduced in MY96, terminal 3 is the shield connection on both knock sensors and the crankshaft speed sender. Terminal 2 of the head temperature connector contains a dummy plug. No DME pin has been inferred for the shields. Earlier looms may have been retrofitted.
- Colours use the printed abbreviations. BR means brown, WT or WS white, BK black, RE red, GN green and BL blue. The slash separates base and tracer. Section is copper area in mm². Neither the outside diameter nor the conductor length follows from it.
- The drawing gives 2.5 kΩ at 20 °C for each temperature sensor. This single reference point cannot define a full calibration curve. The table does not establish a plug face orientation or a body harness routing.

## USA MY96 comparison

The [early USA sheet](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/A141%20to%20P150%20%28Motor%2C%20Fuel%2C%20Ignition%2C%20Cruise%20Control%20%5BM5.2%5D%20USA%29/Early/) and [late USA sheet](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/A141%20to%20P150%20%28Motor%2C%20Fuel%2C%20Ignition%2C%20Cruise%20Control%20%5BM5.2%5D%20USA%29/Late/) differ at the Hall branch. The early detail shows a shielded pair and BR at X60/15. The later drawing shows three conductors at X60, including BR/WS at 15 and BR at 1, matching the MY97 detail. Connector positions alone cannot settle which loom is fitted.

The late USA drawing shows four oxygen probes on loom 173 for non-M150 equipment, at cylinders 4–6 and 1–3 before and after their catalysts. The visible plug terminal colours and conductor areas are given below. The far ends leave the drawing, so no per-bank DME assignment is added.

| Lambda plug cavity | Upstream | Downstream |
| --- | --- | --- |
| 1 | RE/WT 1.0 mm² | RE/WT 1.0 mm² |
| 2 | BR 1.0 mm² | BR/YE 1.0 mm² |
| 3 | BR 0.5 mm² | BR 0.5 mm² |
| 4 | GN 0.5 mm² | GN 0.5 mm² |

YE means yellow. These US-market details remain separate from the Swiss configuration.

## Hardware selection on the Mac

Porsche PET Kat 017 English, 24 July 2017, local `pet-993-en.pdf` under `11-en-data/assets` provides the following selection rules.

| [PET plate 902-20, pp. 622–623](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=622) | Part number and applicability |
| --- | --- |
| Engine harness 16 | 993 607 016 10 through engine 61T 02071, then 993 607 016 12 from 61T 02072 |
| Turbo DME harness 173 | 993 612 173 17 through chassis 99TS3 71089, then 993 612 173 19 from 99TS3 71090 |
| Separate M150 entry | 993 612 173 18 through 99TS3 71089 |
| X60 | 928 612 567 00 socket and 999 652 654 22 contact |

[PET 901-03, pp. 600–602](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=600) lists M64.60 control units 993 618 665 10 and 993 618 666 10 for the immobiliser version. The M150 and X50 entries remain separate. Confirm engine number and chassis number independently, check controller and loom labels, then verify individual circuits against a matching market diagram before any physical use.

## Service references

| Key | Reference and scope |
| --- | --- |
| C96 | [1996 Turbo AWD ECM connector assignments](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Connector%20Views/Computers%20and%20Control%20Systems/Engine%20Control%20Module/) |
| C97 | [1997 Turbo AWD ECM connector assignments](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Connector%20Views/Computers%20and%20Control%20Systems/Engine%20Control%20Module/) |
| D97 | [1997 Turbo AWD M5.2 wiring diagram](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/DME%20M5.2/), visible area A141–D147 of [sheet A141–P150](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/A141%20-%20P150/) |
| H96 | [Harness 173 repair instructions](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Service%20and%20Repair/Repairing%20Wire%20Harness%20No.%20173%20%28DME%29/), MY96 change described in the MY97 service reference |
