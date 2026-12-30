# Electrical interfaces outside the DME · 993 Turbo

The target is a Swiss 993 Turbo with manual transmission. Year, chassis number, engine serial, build options and loom tags remain open. The MY97 index identifies the Turbo AWD workshop volume. Some service pages cover several 993 variants. No row identifies a Swiss car by VIN.

## Reading the 297 records

Each row links two circuit elements at the resolution given by its confidence field. Source and target express a relationship. They do not imply current direction or an uninterrupted conductor. A blank field means unknown. Fuse and relay numbers identify components. Diagram callouts identify locations. Neither is a connector pin.

| Evidence | Rows | What the record supports |
|---|---:|---|
| paired terminals | 1 | ST specifies the lead from starter 30 to the generator. ALT identifies the generator output B+. Pairing follows the two service pages. |
| attachment | 2 | Mechanical ground contact at one end. |
| single terminal | 2 | One named terminal, with the remote pin unresolved. |
| circuit index | 3 | MY96 component and ground labels only. Intermediate connections remain open. |
| catalogue | 1 | Identified strap with no surveyed fastening points. |
| application | 85 | Fuse protection, relay or module function. Multiple loads can share a fuse. |
| location | 9 | A plate position or harness boundary. |
| repair table | 20 | Conductor matching across a repair splice. |
| service variant | 6 | Conditional wiring in service replacement looms. |
| secondary family | 13 | Comparative 964/993 fan wiring. Exclude from Swiss continuity claims. |
| diagram segment | 13 | Traced between drawn endpoints on a workshop sheet. |
| diagram boundary | 46 | A visible conductor reaches a grid continuation or leaves the image. |
| panel node | 77 | Internal panel connection or fuse output to a named terminal. |
| secondary retrofit | 19 | Owner-documented 1996 trip computer conversion, excluded from factory wiring. |

Wire cross sections are in square millimetres. Different conductor sizes across a plug are preserved. The repair tables list stagger distances. Those distances cannot establish cable lengths. The front left table prints rt with a conflicting colour legend. The CSV keeps the printed code. Shield denotes the braid. The combination cable circuit functions remain unresolved.

## Engine and body boundaries

ST locates the starter ground at the lower fastening bolt and specifies two ties for the charge cable. ALT places the generator ground on crankcase studs. Its harness exits the fan shroud to vehicle right. B+ and D+ face opposite the TDC reference. The fan on the engine is belt driven. R04 and R14 serve electric heat exchanger fans. The heater blower uses its own relay at the left rear panel.

F01–F41 occupy the right luggage panel. F46 and F47 are beneath the hydraulic unit cover on the left. At the left engine bay plate, diagram locations 11, 12, 13 and 14 correspond to F42, F43, F44 and F48. The MY97 text associates X4/2 and X3 with 9, and X60 with 10. The [late MY96 index](lighting96.md) puts X4/2 under the left seat. The [MY97 connector index](decisions.md) confirms 14-way X4/2 under the left seat and adds 10-way X4/3. The new display follows the dedicated indexes. The earlier legend remains recorded. A common location supplies no pin mapping. RH numbers 1–8 belong to a separate connector illustration.

USA/Canada secondary air and Canadian daylight relay records remain comparison entries. Confirm Swiss equipment before assigning power to the pump. The fuse application list omits automatic transmission, moving spoiler, Targa, convertible, non-catalyst, RHD-only and Japan-only applications. R34, R44 and R61 vary by equipment or market. A position in the drawing alone cannot confirm a fitted relay. R32 and R63 follow R alone.

## Current-flow diagrams

INS, GP and CE are visual transcriptions of the visible portions of the diagrams indexed under MY97. The cropped pages do not show the original issue date or all continuation sheets. Sheet labels such as H150 refer to a drawing grid. Several separate circuits can occupy the same grid square. Never merge them by coordinate. Likewise, the GP symbols and the G numbers from the MY96 index have no established crosswalk.

- INS shows oil temperature entering X3 at 14 and reaching the 100 mm gauge cluster at I/8. Oil pressure G crosses X3 at 4 and reaches II/2. Each changes from 0.75 to 0.5 mm². The low-pressure switch WK crosses X3 at 9. The visible harness continues beyond the crop, leaving the full warning lamp path open.
- Both belt monitor wires cross loom 16, X60, loom 173 and X4/2. The separate boost sender through X60/18 and X4/1 pin 9 is marked UST. It cannot establish a Swiss boost circuit.
- GP shows front loom junctions 6 and 7 feeding GP I and GP II respectively. Passenger compartment branches reach GP IV. The grid continuations retain their LHD, RHD and equipment conditions.
- CE uses plug letters with two-digit pin numbers. For example, the F02 output is H24. The diagram does not expose the full path to R04. The application records and protected output nodes describe different parts of the same circuit. Panel contacts alone do not establish which loads are installed.

**Unresolved rating.** F lists 7.5 A for each low beam at F22 and F23. CE prints 15 A at both positions. The [Litronic retrofit bulletin](decisions.md) specifies 15 A for its Carrera conversion. Applicability to this Turbo is unknown. No rating is selected for either position. Only the identified car’s panel label and correct revision can resolve this discrepancy. The data describes circuits and is unsuitable for selecting fuses or building a harness.

PET 906-00 lists Turbo M659 tachometer 99364132101 and speedometer 99364154600 alongside option-specific alternatives. The conventional seven-pin tachometer on INS explicitly excludes M659. The [OBC · 1996 M659 conversion](https://p-car.com/diy/obc/) links a donor 26-pin plug with the standard loom. Keep these comparison rows out of a production Turbo netlist. Pin 14 of the conversion is omitted because the article assigns an engine speed description while INS identifies the orange standard terminal 7 as 15. The author did not confirm MY97–98.

## Choosing the applicable loom

[Porsche PET 993, Kat 017](https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf) and the Mac copy dated 24 July 2017 (local source) supply separate breakpoints.

| Plate | Identification |
|---|---|
| PET901-05, p. 606 | Rear electrical carrier, suppression capacitor 96464550100 and blower double relay 811951253. |
| PET902-00, pp. 607–610 | Fuse card 99361020901 for MY95, 99361020902 for MY96 Turbo through 99TS3 71308, 99361020904 from 99TS3 71309 in MY96 and 99361020905 for MY97 onward. R04 and R14 use 811951253. |
| PET902-05, pp. 611–613 | Battery harness 22 for LHD Turbo 99361202202, RHD Turbo 99361202201. Ground cable 99361179900. Several starter references including 96460410400 for M64.60. |
| PET902-20, pp. 622–623 | Engine harness 16 for M64.60 changes from 99360701610 through engine 61T 02071 to 99360701612 from 61T 02072. Rear lid ground strap 96461211001. |
| PET902-20, pp. 622–623 | Turbo DME loom 173 changes separately from 99361217317 through chassis 99TS3 71089 to 99361217319 from 99TS3 71090. Early M150 has a distinct 99361217318 listing. X60 socket 92861256700. |

## Workshop sources

The links below point to the 1997 Turbo AWD service manual indexed by Operation CHARM.

- [INS · Instruments and sensors, visible A51–D57](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Instruments%2C%20Sensor%2C%20Central%20Informer%2C%20On-Board%20Computer/)
- [GP · Ground branches, visible A131–D137](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Ground%20Points/)
- [CE · Central electric, visible left panel](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20System/Central%20Electric/)
- [ST · Starter removal and installation, manual gearbox](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Starting%20System/Starter%20Motor/Service%20and%20Repair/Removing%20and%20Installing%20Starter%20%28Manual%20Transmission%29/)
- [ALT · Alternator removal and installation](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Charging%20System/Alternator/Service%20and%20Repair/Removing%20and%20Installing%20Alternator/)
- [R · Relay panels and rear connectors](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Relays%20and%20Modules/Relays%20and%20Modules%20-%20Power%20and%20Ground%20Distribution/Relay%20Box/Application%20and%20ID/)
- [F · Fuse locations and circuit ratings](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Fuse/Application%20and%20ID/)
- [RH · Right engine bay connectors](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Locations/)
- [REAR · Rear combination cables](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Service%20and%20Repair/Repairing%20the%20Passenger%20Compartment%20Wiring%20Harness/Wiring%20Repair%20Table/)
- [FL · Left front combination cable](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Service%20and%20Repair/Repairing%20the%20Front-End%20Wiring%20Harness/Wiring%20Repair%20Tables/Left%20Front/)
- [FR · Right front combination cable](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Service%20and%20Repair/Repairing%20the%20Front-End%20Wiring%20Harness/Wiring%20Repair%20Tables/Right%20Front/)
- [LHD · LHD replacement passenger compartment loom](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Starting%20and%20Charging/Power%20and%20Ground%20Distribution/Service%20and%20Repair/Spare%20Part%20-%20Passenger%20Compartment%20Wire%20Harness/Left-Hand%20Drive%20Vehicles/)

[SC96 · 1996 Turbo starting and charging index](https://portal-diagnostov.com/en/2020/04/13/starting-charging-porsche-911-turbo-1996-system-wiring-diagrams/) names the battery junction, generator, warning lamp and grounds. The terminal trace was unavailable. G104 and G133 remain MY96 references.

[FAN · P-car oil cooler and condenser fans](https://p-car.com/diy/fan/) describes relay sockets, climate controller continuity and series resistors across the 964/993 family. The relay pin fields use socket numbers. Output 5 corresponds to 87 and output 7 to 87c. The article questions the feedback wiring on a 993, so those connections remain open.

[Freisinger assembled Turbo engine](https://www.freisinger-motorsport.de/en/part/26) provides fan, ignition and flywheel-side context. [Project Gold assembly photographs](https://www.motortrend.com/zz-do-not-use-events/porsche-created-built-scratch-993-turbo) show the starter region on the gearbox. Neither gallery nor the available 964 and racing-engine scans establishes Swiss wire continuity, clips, gauges or dimensions. Use the matching current-flow sheets and vehicle connector evidence for those details.
