# Durer Circuit Series: three boards from *Landscape with the Cannon* (1518)

Design document, 5 December 2026. Approved in conversation; this file records the decisions.

## Intent

Albrecht Durer's *Landscape with the Cannon* is an iron etching: an image made by acid eating metal,
then multiplied by a press. A printed circuit board is made the same way. The series takes the
Metropolitan Museum scan (DP815897.jpg, 3793 x 2661 px, plate about 321 x 216 mm) and turns the
engraved lines themselves into the copper of a working circuit. The lines are not decoration around
a circuit; the picture is the conductor. Every component is mounted on the front, visible, placed as a
pictorial element. The circuits are hobby-electronics simple, through-hole, solderable with a basic iron.

Three boards, one edition in three states: **sense, measure, play**.

| Board | Instrument | What the picture does | Parts |
|---|---|---|---|
| 1 | Lickometer | Cannon barrel is the sense electrode; the rest of the landscape is the +9 V plate. A tongue or finger across the barrel's outline fires an LED in the muzzle. | 2 transistors, 3 resistors, LED, battery snap |
| 2 | Lick counter | Same detector, plus a 555 one-shot that cleans each lick into one pulse, and a CD4026 driving a 7-segment digit on the barn roof: licks counted 0 to 9, reset button. | board 1 + 555, CD4026, display, 9 resistors, 3 capacitors, button |
| 3 | Touch organ | Five figures are five keys. Touching a figure closes a CMOS 555 oscillator through the skin and a per-figure resistor; a piezo disc on the cannon wheel sounds the pitch. | TLC555, 6 resistors, 3 capacitors, piezo, battery snap |

## Goals, non-goals, anti-goals

- Goals: functional circuits; the engraving visibly intact; components legible as part of the scene;
  honest DIY (no microcontroller, no programming, no SMD); one shared visual vocabulary across the three.
- Non-goals: miniaturisation, battery life, laboratory-grade lick timing, a gallery-proof enclosure.
- Anti-goals: a board where the picture could be swapped for a blank and nothing would change;
  cuts that read as damage rather than as seams; hidden components.

## Electrical architecture shared by all boards

- **Supply:** one 9 V battery on a snap. Positive lead solders to the landscape; negative to the barn roof.
- **VCC is the landscape.** The uncut etching remains one connected net, carrying +9 V. Touching it is harmless.
- **GND is the barn roof.** The large thatched roof (dense vertical hatching, tied at ridge and eave) is cut
  free along its outline and becomes the ground island and the component carrier: chips sit on the roof as
  buildings sit on a hill. The wall below the eave is included for the transistors.
- **Seams:** cuts are 0.45 mm wide erasures along existing contours. Pads of a net other than the island
  they sit in get a 0.4 mm clearance halo. Pads on their own island merge into the hatching with no halo.
- **Layers:** the recto copper is the picture, plus the electrodes, rails and short local traces (drawn as
  straight lines with a halo, legible as later additions). Long interconnects between components run on the
  back copper, which otherwise holds only pads. In a home-etched single-sided version those back traces are
  jumper wires, the classic single-sided DIY solution.
- **Finish:** no solder mask on the front (bare copper image, ENIG or bare), mask and silkscreen designators on the
  back. Components are inserted from the front and soldered from the back.
- **Scale:** 1 px = 0.0898 mm. Board outline 323.3 x 220.0 mm (image crop x 100..3700, y 95..2545).

## Circuits

### Board 1: Lickometer (resistive touch, Darlington)

```
 barrel (SENSE) --R1 100k--+-- Q1 base       Q1, Q2: BC547 (C-B-E)
                           |                 Q1 emitter -> Q2 base
                       R3 1M                 Q1 collector tied to Q2 collector
                           |                 Q2 emitter -> GND (roof)
                          GND                Q2 collector -> LED cathode (muzzle)
 landscape (+9V) -- R2 470R -- LED anode     LED anode -> R2 -> +9V (landscape)
```
Current through a tongue is bounded by R1 to under 0.1 mA. The Darlington gain (about 10^4) turns a
skin or tongue resistance of 50 k to 2 M into saturation.

### Board 2: Lick counter

Board 1 detector unchanged. The Q2 collector node (low during a lick) triggers a TLC555 monostable
(R5 100k, C1 2.2 uF: about 240 ms, so contact bounce within a lick counts once). 555 output clocks a CD4026
(pin 1). CD4026: pin 2 clock-inhibit to GND, pin 3 display-enable to +9V, pin 15 reset to GND via R6 10k with
SW1 to +9V, pins 6,7,9,10,11,12,13 = f,g,d,a,e,b,c through 1k each to a common-cathode 0.56 in 7-segment digit
(common pins 3 and 8 to GND). C2 10 nF on 555 pin 5, C3 100 nF across the CD4026 supply.

### Board 3: Touch organ

TLC555 (CMOS; bipolar 555 cannot run with 22 M timing resistors). Timing node N_T = pins 2 and 6, C1 100 pF to
GND. Discharge: pin 7 through Rd 220k to N_T. Each key: figure island -> Rk -> N_T. Touching a figure bridges
the surrounding +9 V landscape to the figure through the skin, so the capacitor charges via skin + Rk and
discharges via Rd; f ~ 1 / (0.693 C (Rk + Rd)). Rk = 4.7M, 6.8M, 10M, 15M, 22M give about 2.9 k, 2.1 k, 1.4 k,
950 and 650 Hz. Skin resistance shifts pitch by up to a few semitones; a licked fingertip gives the steadiest
note, which ties the organ back to the lickometer. Pin 3 drives a 27 mm piezo disc glued to the hub of the
near cannon wheel, other piezo lead to GND. Pin 4 to +9V, pin 5 via C2 10 nF to GND, C3 100 nF decoupling.
Keys, left to right: the man by the tree, the robed man, the man in the tall hat, the man in the frogged coat,
the man at the right edge.

## Placement vocabulary (shared)

- Battery pads at the roof's left foot. Transistors on the barn wall under the eave, feet in the planks.
- LED 5 mm standing in front of the muzzle. Resistor R1 lies across the barrel; R2 and R3 beside their nodes.
- Chips as buildings on the roof: 555 lower left, CD4026 centre, 7-segment digit above it, segment resistors in
  a row between display and counter, reset button at the roof's right.
- Piezo disc on the near wheel hub (board 3). Key resistors lie on the figures like belts or frogging.

## Verification before export (automatic, per board)

1. Each named net's seed points and pads form exactly one connected group across both copper layers; no group
   carries two nets.
2. Minimum spacing between copper of different nets on the front >= 0.3 mm.
3. Report of island sizes, stray fragments, thin-line fraction below 0.15 mm.

## Deliverables per board (boards/<name>/)

- `<name>_copper_top.png`: the modified etching at full resolution (what the front copper is).
- `<name>_overlay.png`: original with cuts (red), front traces (blue), back traces (green), pads and footprints.
- `<name>_assembly.png`: copper render with component outlines and designators, for the builder.
- `<name>_schematic.svg`, `<name>_bom.md`, `<name>_netlist.txt`.
- `<name>_gerbers.zip`: F_Cu, B_Cu, F_Mask (open), B_Mask, B_SilkS, Edge_Cuts, PTH drill, README for the fab.

## Builder's calls (made during implementation, not discussed)

- Q1 collector tied to Q2 collector (true Darlington) rather than to +9V, to keep one fewer rail crossing.
- TLC555 used on board 2 as well as board 3 so the two share a part.
- Back traces are routed automatically (straight, L or Z) and checked; manual waypoints where needed.
- Seams follow contours at roughly 0.7 mm outside the drawn outline so Durer's outline strokes stay whole.
