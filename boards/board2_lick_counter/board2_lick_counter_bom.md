# Durer board 2: Lick counter: parts list

| Ref | Part | Value / type | Placement |
|---|---|---|---|
| Q1, Q2 | NPN transistor TO-92 | BC547 (pad 1 = C, 2 = B, 3 = E; flat face toward the top of the picture for Q1, toward the bottom for Q2) | barn wall under the eave |
| R1 | resistor 1/4 W | 100 k | across the cannon barrel, up to the wall |
| R3 | resistor 1/4 W | 1 M | on the barn wall, right of R1 |
| R2 | resistor 1/4 W | 470 R | ground in front of the muzzle |
| D1 | LED 5 mm | red (cathode = short leg = top pad) | standing in the muzzle |
| BT1 | 9 V battery snap | red lead to +, black lead to the roof | roof, left foot |
| U1 | timer IC DIP-8 | TLC555 (CMOS) as a 240 ms one-shot | barn roof, lower left |
| U2 | decade counter + 7-seg decoder DIP-16 | CD4026B | barn roof, centre |
| DS1 | 7-segment display 0.56 in | common cathode (e.g. 5161AS) | barn roof, upper centre |
| R10-R16 | resistor 1/4 W x7 | 1 k (segment current) | R12,R11,R14,R10,R13 (c,b,e,a,d) in a row between display and counter; R15 (f), R16 (g) at the right of the display |
| R5 | resistor 1/4 W | 100 k (one-shot timing) | roof, left edge, above U1 |
| R6 | resistor 1/4 W | 10 k (reset pull-down) | roof, upper left, above the button |
| C1 | electrolytic 2.2 uF | + toward the roof edge (left) | left of U2 |
| C2 | ceramic 10 nF | 555 control pin | right of U1 |
| C3 | ceramic 100 nF | decoupling | left of U2, above C1 |
| SW1 | tactile switch 6 x 6 mm | reset to 0 | roof, upper left |
| V1, V2, V3 | wire links (vias) | tap +9 V from the landscape into the roof | just outside the roof seam, left and right |

## Circuit

```
barrel (SENSE) --R1 100k--+-- Q1 base          Q1 emitter -> Q2 base
                          |                   Q1 collector + Q2 collector -> LED cathode
                      R3 1M                   Q2 emitter -> GND (barn roof)
                          |                   LED anode -> R2 470R -> +9V (landscape)
                         GND                  Battery: + landscape, - roof
A tongue or finger across the barrel outline bridges +9V landscape to the barrel; the Darlington lights the LED.

Counter stage (all on the barn roof):
 Q2 collector (low while licked) -> U1 TLC555 pin 2 (trigger). U1 one-shot: pins 6+7 -> R5 100k -> +9V, pins 6+7 -> C1 2.2uF -> GND
 (T = 1.1 R C = 240 ms, so a lick with contact bounce counts once). Pin 4 and 8 -> +9V, pin 5 -> C2 10nF -> GND, pin 1 -> GND.
 U1 pin 3 (output) -> U2 CD4026 pin 1 (clock). U2: pin 2 -> GND, pin 3 -> +9V, pin 8 -> GND, pin 16 -> +9V (C3 100nF across),
 pin 15 (reset) -> R6 10k -> GND and SW1 -> +9V. Segments a..g = pins 10,12,13,9,11,6,7 -> 1k each -> DS1 (common cathode -> GND).
 Pins 4, 5, 14 unused. Count 0..9 then wraps.
```

Board 323.3 x 220.0 mm, 1.6 mm FR4, two copper layers. Front: no solder mask, bare copper etching (ENIG recommended). Back: solder mask and silkscreen with designators. Insert parts from the front, solder from the back. In a home-etched single-sided version, every back trace is a jumper wire.
