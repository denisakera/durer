# Durer Circuit Series: *Landscape with the Cannon* (1518) as three working boards

This folder is the through-hole series. For the two surface-mount touch plates by yair (5shekel), see
[`../plate/`](../plate/) and [`../burin/`](../burin/); the root [README](../README.md) compares the approaches.

One edition in three states: **sense, measure, play**. Each board is the full etching
(Met scan DP815897, plate about 321 x 216 mm) turned into front copper. The engraved lines are
the conductors. The uncut landscape carries +9 V, the barn roof is cut free as the ground island and
carries the chips, the cannon barrel is the lick electrode, the five figures are the organ keys.
Every component is on the front, visible, placed as a pictorial element.

| Folder | Board | Parts | What happens |
|---|---|---|---|
| `board1_lickometer/` | Lickometer | 2 transistors, 3 resistors, LED, battery snap | tongue or finger across the barrel's outline fires the LED in the muzzle |
| `board2_lick_counter/` | Lick counter | board 1 + TLC555, CD4026, 7-segment digit, 9 resistors, 3 capacitors, button | each lick counted 0..9 on the barn roof, button resets |
| `board3_touch_organ/` | Touch organ | TLC555, 6 resistors, 3 capacitors, piezo, battery snap | touching a figure sounds its pitch from a piezo on the cannon wheel |

## Files in each folder

- `*_copper_top.png`: the modified etching at full resolution. This is what the front copper is.
- `*_overlay.png`: the original, faded, with every cut seam in red, front traces in blue, back traces in green,
  pads (orange = merged into the island, purple = isolated with a clearance halo) and component outlines with designators.
- `*_assembly.png`: copper render with component outlines and designators, for the builder.
- `*_schematic.svg/.png`, `*_bom.md` (parts, placement, circuit description), `*_netlist.txt`.
- `*_verify.txt`: the automatic electrical check (every net one connected group, no shorts, 0.3 mm spacing, no body overlaps).
- `*_gerbers.zip`: F_Cu, B_Cu, F_Mask (fully open: bare copper front), B_Mask, B_SilkS, Edge_Cuts, PTH drill, README for the fab.

## Fabrication and assembly

Board 323.3 x 220.0 mm, two layers, 1.6 mm FR4. Front: no solder mask, ENIG finish recommended (bare copper
tarnishes and is meant to be touched). Back: mask and silkscreen designators. Insert parts from the front, solder from
the back. The back layer holds only pads and the component interconnects; in a home-etched single-sided version each back
trace becomes a jumper wire, the classic single-sided solution. Note for the fab: the front copper is artwork, features under
0.15 mm may thin or drop and that is acceptable.

## How it was made

`src/durerpcb.py` binarises the scan (grey < 125 = copper), erases 0.45 mm seams along chosen contours so the single
connected etching splits into islands, adds thin stitch lines where a hatched area (the thatched roof) needs tying into
one conductor, places through-hole pads (merged into their own island, or haloed by 0.4 mm when foreign), draws front traces
with halos and routes back traces, then verifies connectivity, shorts, spacing and body overlaps before vectorising the
copper into Gerber regions. `src/boards.py` holds the three designs; `python src/boards.py all` rebuilds everything.
Design decisions: `docs/2026-12-05-durer-circuit-series-design.md`.
