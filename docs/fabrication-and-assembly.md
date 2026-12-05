# Fabrication, assembly, testing

## Ordering from a PCB fab

Upload `boards/<board>/<board>_gerbers.zip`. Specifications:

| | |
|---|---|
| Size | 323.3 x 220.0 mm |
| Layers | 2 |
| Material | FR4, 1.6 mm |
| Copper | 1 oz |
| Front solder mask | none (F_Mask is fully open) |
| Back solder mask | any colour |
| Silkscreen | back only |
| Surface finish | ENIG preferred |
| Holes | all plated |

Paste the text of `gerbers/README_FAB.txt` into the order notes. The important sentences are that the
front copper is artwork, that features below 0.15 mm may thin or drop and that this is acceptable,
and that no automatic DRC repair should be run on the front layer. Some fabs will flag the front
copper as thousands of DRC violations; that is the picture, and the order note is the answer.

ENIG (gold over nickel) is recommended because bare copper tarnishes within weeks when handled, and
these boards are made to be touched and licked. Bare copper is also a legitimate choice if the
patina is wanted; it will still conduct.

The board is plate size, so a two-layer run is priced like a large panel. Half scale was considered
and rejected: Dürer's lines would fall under most fabs' 0.15 mm limit.

## Home etching (single-sided)

Print `*_copper_top.png` at exactly 0.0898 mm per pixel (the image is 3793 px for 340.6 mm; the board
crop is 3600 px for 323.3 mm) onto transfer film or photoresist mask, mirrored as your process needs.
Etch in ferric chloride or persulphate. Drill at the pad centres (0.8 to 1.1 mm). Every back trace in
the overlay (green) becomes an insulated jumper wire soldered between the two pads on the back.
Expect some of the finest hatching to etch away; the circuit does not depend on it.

## Parts

Each board's `*_bom.md` lists parts, values and placement. Everything is standard through-hole:
BC547 transistors, 1/4 W resistors, 5 mm LED, TLC555 (CMOS 555; a bipolar NE555 will not run the
touch organ), CD4026B, a 0.56 inch common-cathode 7-segment display, ceramic and electrolytic
capacitors, a 6 x 6 mm tactile switch, a 27 mm piezo disc with leads, and a 9 V battery snap.

## Assembly

1. Insert parts from the front and solder from the back. The front has no mask; keep the iron on the
   back so no solder flows onto the picture.
2. Transistors: the `*_bom.md` gives the orientation of the flat face. Pad 1 is the collector.
3. LED: cathode (short leg) to the pad marked K in the overlay, standing in the muzzle.
4. Electrolytic C1 (board 2): + toward the roof's left edge.
5. Piezo (board 3): glue the disc to the hub of the near cannon wheel and run its leads to the two
   pads just below it.
6. Battery snap: red lead to the pad on the landscape (+9 V), black lead to the pad on the roof (GND).
7. Vias marked V1, V2, V3, GV1 are plated through on a fab board and need nothing. On a home-etched
   board they are short wire links to the back.

## Testing

**Board 1 and 2, lickometer.** Battery in, nothing lit. Lay a wet fingertip across the barrel's
outline so it touches both the barrel and the landscape beside it. The LED in the muzzle lights.
A dry finger gives a dimmer or no response; a tongue gives a full one. Current through the skin is
limited by the 100 k resistor to well under 0.1 mA at 9 V.

**Board 2, counter.** Each lick advances the digit on the roof by one. Contact bounce within one lick
is absorbed by the 240 ms one-shot. The button at the roof's upper left resets to 0. The count wraps
after 9.

**Board 3, organ.** Silent until touched. Touch a figure so the fingertip bridges the figure to the
landscape around it; the piezo on the wheel sounds. Left to right the figures rise in pitch: about
650, 950, 1400, 2100 and 2900 Hz with a typical finger. The pitch depends on skin resistance by a
semitone or two; a licked fingertip is the most stable. Two figures at once give the higher note,
pulled slightly up.

## If it does not work

- Nothing at all: check battery polarity and that the snap's leads went to landscape (+) and roof (-).
- LED always on: Q1 base is seeing leakage. Check that R3 (1 M) is soldered and that no solder bridged
  the barrel seam.
- Counter counts several per lick: C1 missing or wrong value.
- Organ silent: a bipolar 555 was used, or C1 is 100 nF instead of 100 pF.
- Organ hums with no touch: moisture across a seam. Dry the board.
