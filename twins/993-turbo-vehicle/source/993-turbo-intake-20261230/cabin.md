# 993 Turbo passenger compartment

Vehicle viewer (`Vehicle.html`) · [Cabin geometry](cabin.py)

The left-hand-drive cabin is a visual reconstruction in the axle-based vehicle frame. It replaces the earlier seating and instrument panel volumes. All dashboard, seat, door and switch dimensions and positions are estimates. The charcoal finish and manual transmission are display choices. The trim, options and gauge faces of an individual Swiss car remain unknown.

## Visual references

- The local 911 handbook, PDF p. 34 (local source) establishes the order of the five instruments, outboard vents, dual centre vents, switch row, climate unit, radio and glove box. PDF pp. 43–44 (local source) illustrate the tachometer and speedometer conventions. The handbook covers multiple variants. The generated marks and numerals are schematic.
- PDF p. 17 (local source) and p. 21 (local source) inform the armrests, door pulls, speaker grilles and console switches. PDF p. 22 (local source) shows the integrated headrest, lumbar sections and seat-base controls.
- [Motorlegenden](https://motorlegenden.de/autos/porsche-911-993-turbo/) and [Vertex Auto](https://www.vertexautosales.com/used-vehicle-1997-porsche-993-turbo-turbo-c-49.htm) show the wheel spokes, dashboard brow, control positions, lever boot and seat surfaces. [The Guards Red 1997 car documented by Stuttcars](https://www.stuttcars.com/for-sale-1997-porsche-911-turbo-2/) gives a black leather and four-spoke example. Vehicle equipment varies, including replacement audio systems and pedals. These external images remain with their owners. No image or third-party mesh is embedded in this cabin.
- The [earlier vehicle study](../993-turbo-vehicle-20261230/vehicle.py) supplies an approximate layout. The exterior landmarks (`../993-turbo-20261226/body/landmarks.csv`) and the photo surface constrain the overall silhouette only.

## Display and checks

The two central pointers are separate geometry. Their local rest direction is −120° from vertical about the forward X axis. The tachometer is centred at Y 335, Z 744 mm and the speedometer at Y 203, Z 741 mm. Their nominal display sweeps are 240° over 0–8,000 rpm and 0–320 km/h. These are chosen angular scales. There is no calibration of dial error, response lag, speed-signal conversion or mechanical stops. Other pointers and switches are decorative.

Forty-two mesh groups contain 53,692 triangles, including the visual toe boards, carpet and mats. Checks covered finite coordinates, positive face areas and volumes, winding consistency, closed groups and pointer orientation. The generated trim was viewed from the driver side and obliquely from above. Comparing trim vertices against the earlier photo-derived exterior vertices identified a tight door cap, dashboard brow and floor. These elements were moved inward. This sparse check cannot detect all intersections or establish headroom, under-dash space or the location of interior sheet metal.

No seat rail, belt anchor, pedal travel, airbag volume, crash load path, steering attachment or occupant envelope has been qualified. The cabin is excluded from numerical clearance and safety claims.
