# Durer board 1: Lickometer: parts list

| Ref | Part | Value / type | Placement |
|---|---|---|---|
| Q1, Q2 | NPN transistor TO-92 | BC547 (pad 1 = C, 2 = B, 3 = E; flat face toward the top of the picture for Q1, toward the bottom for Q2) | barn wall under the eave |
| R1 | resistor 1/4 W | 100 k | across the cannon barrel, up to the wall |
| R3 | resistor 1/4 W | 1 M | on the barn wall, right of R1 |
| R2 | resistor 1/4 W | 470 R | ground in front of the muzzle |
| D1 | LED 5 mm | red (cathode = short leg = top pad) | standing in the muzzle |
| BT1 | 9 V battery snap | red lead to +, black lead to the roof | roof, left foot |

## Circuit

```
barrel (SENSE) --R1 100k--+-- Q1 base          Q1 emitter -> Q2 base
                          |                   Q1 collector + Q2 collector -> LED cathode
                      R3 1M                   Q2 emitter -> GND (barn roof)
                          |                   LED anode -> R2 470R -> +9V (landscape)
                         GND                  Battery: + landscape, - roof
A tongue or finger across the barrel outline bridges +9V landscape to the barrel; the Darlington lights the LED.
```

Board 323.3 x 220.0 mm, 1.6 mm FR4, two copper layers. Front: no solder mask, bare copper etching (ENIG recommended). Back: solder mask and silkscreen with designators. Insert parts from the front, solder from the back. In a home-etched single-sided version, every back trace is a jumper wire.
