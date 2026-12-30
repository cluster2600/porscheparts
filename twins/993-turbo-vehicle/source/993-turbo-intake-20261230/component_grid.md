# Vehicle component locations

[component_grid.csv](component_grid.csv) places 67 distinct component names on the Porsche vehicle grid. Each grid cell describes an area of the car. Its number and two letters retain their original order and case. For example, the engine fuse carrier occupies 16cP. The separate circuit drawing coordinate for that entry is L28. Neither code specifies a dimension, mounting point or orientation.

| Reference | Use in the map |
| --- | --- |
| [96L · MY96 late component list and vehicle grid](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/Component%20Index/Construction%20Component%20Index/Late%20Models/) | Primary index, figure 1661885399 inspected on the Mac |
| [96E · MY96 early component list and vehicle grid](https://charm.li/Porsche/1996/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Electrical%20Diagrams/Diagrams%20By%20Coordinates/Component%20Index/Construction%20Component%20Index/Early%20Models/) | Additional rows and revision checks |
| [97 · MY97 component positions](https://charm.li/Porsche/1997/911%20Turbo%20AWD%20F6-3600cc%203.6L%20SOHC%20Twin%20Turbo/Repair%20and%20Diagnosis/Diagrams/Components/) | Additional positions and left-hand-drive cross-checks |

A plus sign in the reference column indicates matching cells. The map assumes a left-hand-drive manual Turbo coupé for the Swiss study. Model year, market equipment and individual installed parts remain unconfirmed. Rows marked optional describe locations if that equipment is present. The printed diagrams share entries across derivatives. The two horn elements are separate loads in one area and the oxygen sensor positions cover banks, without resolving upstream or downstream fittings.

## Revision differences

The map uses the late location where the MY96 lists diverge. The early revision lists instrument illumination control at 7bQ, the flasher at 7dN, the gong relay at 7bQ and the lights-on buzzer at 7cP. The rear defroster relay at 16cP comes from the early list. Different entries may occupy one cell. The fuel pump, clutch switch, antenna amplifier and brake light switch retain the MY97 left-hand-drive positions wherever the two steering layouts differ.

## Exclusions

The diagram index covers components beyond this configuration. The table omits Tiptronic and selector gear, convertible and glass-roof mechanisms, moving spoiler hardware, the second ignition coil and the separate naturally aspirated intake sensor. Canadian daytime lighting and the ambiguous transmission switch entry are excluded. The unclear late diagnostic grid is omitted and other years have not been substituted. The hydraulic ABS assembly appears under two names and is counted once. MFI + DI labels correspond to the DME controller and relay in this map.

The [plug index](plug_grid.csv) covers connectors separately. The lists establish approximate areas only. A wire between two mapped areas still needs a circuit reference and a measured routing before it can yield a harness length.
