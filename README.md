# Dürer Circuit Series

**Albrecht Dürer, *Landscape with the Cannon* (1518), as three working printed circuit boards.**

An etching is an image made by acid biting metal, then multiplied by a press. A printed circuit
board is made the same way. This project takes the Metropolitan Museum's scan of Dürer's largest
etching and turns the engraved lines themselves into the copper of a working circuit. The picture is
not decoration around a circuit; the picture is the conductor. Narrow seams cut along contours that
already exist in the drawing split the single connected etching into electrical islands. Every
component is through-hole, soldered by hand, and mounted visibly on the front as part of the scene.

One edition in three states: **sense, measure, play.**

![Board 1, lickometer: cuts in red, front traces blue, back traces green, pads and footprints](boards/board1_lickometer/board1_lickometer_overlay_preview.jpg)

| | Board | Parts | What the picture does |
|---|---|---|---|
| 1 | [Lickometer](boards/board1_lickometer/) | 2 transistors, 3 resistors, LED, battery snap | The cannon barrel is the sense electrode. A tongue or finger across the barrel's outline fires an LED in the muzzle. |
| 2 | [Lick counter](boards/board2_lick_counter/) | board 1 + TLC555, CD4026, 7-segment digit, 9 resistors, 3 capacitors, button | Each lick is counted 0 to 9 on a digit standing on the barn roof. The button resets. |
| 3 | [Touch organ](boards/board3_touch_organ/) | TLC555, 6 resistors, 3 capacitors, piezo, battery snap | The five figures are five keys. Touching a figure sounds its own pitch from a piezo disc on the cannon wheel. |

The vocabulary is shared. The uncut landscape carries +9 V. The barn roof is cut free as ground and
carries the chips the way buildings sit on a hill. The cannon is the electrode. The thatched roof is
tied into one conductor by thin horizontal stitch lines. Each board is 323 x 220 mm, the size of the plate.

| Front copper (board 2) | Front copper (board 3) |
|---|---|
| ![](boards/board2_lick_counter/board2_lick_counter_copper_top_preview.jpg) | ![](boards/board3_touch_organ/board3_touch_organ_copper_top_preview.jpg) |

## What is in the repository

```
DP815897.jpg                 the source: Met Open Access scan, 3793 x 2661 px
boards/
  README.md                  the series and the file guide
  board1_lickometer/         } per board: modified etching (copper_top.png), overlay of cuts and
  board2_lick_counter/       } traces, assembly drawing, schematic (svg/png), parts list (bom.md),
  board3_touch_organ/        } netlist, verification report, Gerber zip and unzipped gerbers/
docs/
  2026-12-05-durer-circuit-series-design.md   design decisions, as agreed before building
  method.md                  how the etching becomes copper, step by step
  building.md                rebuilding the files, changing a design
  fabrication-and-assembly.md ordering, home etching, soldering, testing
src/
  durerpcb.py                the pipeline: binarise, cut, stitch, place, route, verify, export
  boards.py                  the three designs
  schematics.py              the schematics (schemdraw)
  gridcrop.py                gridded crops of the scan for finding coordinates
```

## Quick start

```
pip install -r requirements.txt
python src/boards.py all
python src/schematics.py
```

This rebuilds every file under `boards/` from the scan and the design code, runs the electrical
checks and writes Gerbers only if they pass. To have a board made, upload `boards/<board>/<board>_gerbers.zip`
to a fab with the notes in `docs/fabrication-and-assembly.md`.

## Method in one paragraph

Grey below 125 is ink, and ink is copper. Seams 0.45 mm wide are erased along chosen contours so
the picture splits into named islands. Thin stitch lines tie hatched areas into single conductors.
Through-hole pads merge into the hatching of their own island or get a 0.4 mm clearance ring when
they sit on foreign copper. Short connections run on the front as straight haloed lines; longer ones
on the back, routed automatically and checked for clearance. Before export, every net must be exactly
one connected group across both layers, no group may carry two nets, nets must keep 0.3 mm apart and
no two component bodies may overlap. The copper is then traced into Gerber regions with hole parity
preserved. Details in [docs/method.md](docs/method.md).

## Status

All three boards pass verification (`*_verify.txt`). None has yet been fabricated. Things to know
before ordering: the board is plate size and priced like a large panel; the front has no solder mask
and ENIG is recommended because it will be touched; the organ's pitch moves a semitone or two with
skin resistance; a bipolar NE555 will not run the organ, use a CMOS TLC555 or ICM7555.

## Source image and credit

`DP815897.jpg` is the Metropolitan Museum of Art's Open Access photograph of Albrecht Dürer,
*Landscape with a Cannon*, 1518, etching ([Met collection, object 360204](https://www.metmuseum.org/art/collection/search/360204)),
released under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The work itself is in
the public domain.

## Licence

Open source and open hardware.

- Code (`src/`): [MIT](LICENSE).
- Board designs, Gerbers, renders, documentation (`boards/`, `docs/`): [CERN Open Hardware Licence v2, Permissive](LICENSE-HARDWARE) (CERN-OHL-P-2.0).
- The source scan: CC0, as above.

Cite with [CITATION.cff](CITATION.cff).

Denisa Reshef Kera, STS graduate program, Bar-Ilan University, December 2026. Built with Claude Code.
