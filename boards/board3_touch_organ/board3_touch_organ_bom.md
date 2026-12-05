# Durer board 3: Touch organ: parts list

| Ref | Part | Value / type | Placement |
|---|---|---|---|
| U1 | timer IC DIP-8 | TLC555 or ICM7555 (CMOS; a bipolar NE555 will not work with these resistors) | barn roof, centre |
| R1 | resistor 1/4 W | 220 k (discharge) | roof, above U1 |
| RK1..RK5 | resistor 1/4 W | 22 M, 15 M, 10 M, 6.8 M, 4.7 M (pitch per figure, low to high, left to right) | lying on each figure |
| C1 | ceramic 100 pF | timing capacitor | roof, right of R1 |
| C2 | ceramic 10 nF | 555 control pin | roof, right of U1 |
| C3 | ceramic 100 nF | decoupling | roof, left of U1 |
| PZ1 | piezo disc 27 mm with leads | glue to the near cannon wheel hub, leads to the two pads below it | near wheel |
| BT1 | 9 V battery snap | red lead to +, black lead to the roof | roof, left foot |
| V1, V2, GV1 | wire links (vias) | +9 V taps outside the roof seam (left and right); ground tap on the roof for the piezo | roof |

## Circuit

```
TLC555 astable with the player in the timing loop.
 Timing node N_T = pins 2 + 6; C1 100 pF from N_T to GND. Pin 7 (discharge) -> R1 220k -> N_T.
 Each key: figure island -> RKn -> N_T. The figure is surrounded by the +9 V landscape; a fingertip on the figure's outline
 bridges +9 V into the figure through the skin, so C1 charges through skin + RKn and discharges through R1:
 f ~ 1 / (0.693 C1 (RKn + R1)) ~ 650, 950, 1400, 2100, 2900 Hz for 22M, 15M, 10M, 6.8M, 4.7M. Untouched, nothing oscillates.
 Pin 3 -> piezo -> GND. Pin 4, 8 -> +9V (C3 100nF). Pin 5 -> C2 10nF -> GND. Pin 1 -> GND.
 Skin resistance shifts the pitch by a semitone or two; a licked fingertip gives the steadiest note.
```

Board 323.3 x 220.0 mm, 1.6 mm FR4, two copper layers. Front: no solder mask, bare copper etching (ENIG recommended). Back: solder mask and silkscreen with designators. Insert parts from the front, solder from the back. In a home-etched single-sided version, every back trace is a jumper wire.
