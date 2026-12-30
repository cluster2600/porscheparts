# Front electrical circuits and cabin equipment

[vehicle_front.csv](vehicle_front.csv) lists 114 circuit observations on four MY97 911 Turbo AWD service drawings. The visible drawings cover parts of the systems. Their connector designations are useful for comparison with the Swiss study. The actual chassis, year, door loom, seat and audio equipment have yet to be identified.

| Key | Sheet and visible area | Rows | Scope |
| --- | --- | ---: | --- |
| L97 | [Lights, A1–D8](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Lights/) | 41 | Headlamps, front indicators, marker lights, right fog lamp and Canadian daytime lights |
| S97 | [Seats, A61–D67](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Seats/) | 10 | Seat heater, switch, timer and front height motor |
| W97 | [Horns and wipers, A71–D77](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Horns%2C%20Wipers/) | 31 | Stalk, horn contact, motor plug, interval control, heated washer nozzles and rear wiper switch |
| A97 | [Radio and telephone, A81–D87](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Radio%2C%20Telephone/) | 32 | Antenna, radio plugs A and B, door speakers, changer, and telephone mute |

## Reading the connection table

Each row describes a path or boundary. The source and target columns impose no direction of current. A switch terminal, splice, relay terminal and panel cavity may all carry numbers. The component name distinguishes them. For example, headlamp position 3 on the right reaches C33, shown as central panel plug C and position 33. Continue at the matching panel node in [wiring_body.csv](wiring_body.csv).

| Confidence | Rows | Interpretation |
| --- | ---: | --- |
| diagram | 66 | The drawing connects two labelled points. These can include a numbered junction or an intermediate connector. |
| reference | 14 | The line continues at the named grid reference. A DIN number such as 31 identifies a circuit. |
| terminal | 13 | One end has a terminal identifier. The other is a component or circuit. |
| single terminal | 15 | The far-end cavity is unresolved, even when the circuit designation is visible. |
| component path | 6 | The drawing identifies linked components without assigning individual terminals. |

Colours apply to the identified wire segment. VI denotes violet, GR grey, YE yellow, RE red, BR brown, WT white, GN green, BK black and BL blue. Sections are in mm². For an example of changing section, the 2.0 mm² violet feed from L31 meets junction 46, which has separate branches to the stalk and X39. The rows overlap at that junction. Neither row counts nor cross sections give the installed lengths.

## Configuration and open boundaries

- **Lighting.** M553 changes the right indicator plug. M601 routes dipped beams through Litronic units. Left dipped-beam routes distinguish M605 and the junction 10 branch. The row marked without both options applies only when neither is present. R63 belongs to Canada M113. These alternatives must remain separate. The left indicator and fog lamp are outside the usable view.
- **Seats.** The drawing covers basic and sport seats on either side. The heater circuit appears once for comparison with either seat. WL337 connects the two heater elements in series. The printed total is 1.2–1.5 Ω for the pair. The front height motor is partially visible. Other adjustment circuits remain open.
- **Wipers and horn.** Motor positions differ between left and right hand drive. The X39 bridges join the two heated nozzle circuits. The 53c and M43 leads reach a shared panel node whose first character is unclear. Its cavity is blank. The steering wheel contact is marked 71 and its continuation leaves the visible area. The separate RS interval bridge is excluded.
- **Audio.** Plug A is black and plug B brown. The M441 speaker paths distinguish driver and passenger looms by X11/1 and X12/1. Woofer input and output labels distinguish the two plug pairs shown on each speaker. The M692 changer reaches the green and blue radio connectors at component level. The telephone mute lead stops at the visible interface. Rear speaker endpoints, the phone harness and RS M451 speaker branches are outside these records.
- **Scope.** The [locks and windows sheet](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Central%20Locks%2C%20Alarm%2C%20Interior%20Lighting%2C%20Windows/) carries the separate door and mirror interfaces. The [drawing index](vehicle_sheets.md) covers MY97. The [MY96 supplement](lighting96.md) adds lamps, washers, seats and horn references. [Rear audio](brake_audio.md) retains four cross-year estimates. Individual plug face orientation, installed options, harness shape and installed continuity still require vehicle-specific evidence.
