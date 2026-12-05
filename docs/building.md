# Building the files from source

## Requirements

Python 3.11 or newer (the boards were built with 3.13.5 on Windows 11) and the packages in
`requirements.txt`:

```
pip install -r requirements.txt
```

The only input is `DP815897.jpg`, the Metropolitan Museum of Art's Open Access scan of Albrecht
Dürer, *Landscape with the Cannon*, 1518, etching (Met collection object 360204; the Met holds impressions 19.73.111 and 1984.1201.19). It is included in the
repository under the Met's CC0 dedication.

## Rebuild everything

```
python src/boards.py all        # boards 1, 2 and 3: renders, docs, netlists, verify, Gerbers
python src/schematics.py        # the three schematics (SVG and PNG)
```

One board at a time: `python src/boards.py 1` (or 2, 3). A full board takes a minute or two; the first
run also writes `src/_ink_cache.npy`.

Each board prints its verification report. Gerbers are written only when the report says `OK`. If a
check fails, the renders are still written so the problem can be seen in the overlay.

## Changing a design

The three designs live in `src/boards.py`. The building blocks, all in image pixel coordinates:

```python
b.island('GND', ROOF, seeds=[(1600, 1000), (1350, 1570)])   # closed cut, net name, seed points
b.cut([(x0, y0), (x1, y1), ...])                             # open seam
b.part('Q1', 'TO92', 'BC547', (1600, 1560), rot=0, pins={'1': 'N_C', '2': 'N_B1', '3': 'N_E1B2'})
b.trace('N_B1', [b.P('R1', '1'), (1530, 1505), (1600, 1505), b.P('Q1', '2')])   # front, with halo
b.trace('GND', [(1250, 1000), (1700, 1000)], width=0.35, halo=False)            # stitch or bus row
b.route('N_C', b.P('Q1', '1'), b.P('Q2', '1'))                                   # back trace
b.route('VCC', b.P('U1', '8'), b.P('V1', '1'), via=[(1373, 1470), (1205, 1470)]) # back trace with waypoints
```

Footprints are defined in `FOOTPRINTS` in `src/durerpcb.py`; `dip(n)` builds DIP outlines. Pin 1 of
a DIP is bottom-left with pins counted counter-clockwise, as on the physical chip seen from above
with the notch to the left.

To find coordinates on the scan, render a gridded crop:

```
python src/gridcrop.py 1200 1300 2300 1900 crop.png 100 0.8
```

Arguments: x0 y0 x1 y1 output [grid step in px] [display scale]. Grid lines are labelled with
full-image pixel coordinates.

Global parameters at the top of `src/durerpcb.py`: `INK_T` (ink threshold, delete the cache after
changing it), `KERF` (seam width), `HALO`, `TOP_W`, `BOT_W`, `BOT_CLR`, `MIN_SPACING`, `CROP`
(board outline).

## Lessons from building these three

- Draw stitches and bus rows before labelling and before halos, never after. Twice the build order
  was wrong and seeds ended up in split islands.
- A stitch must not cross a cut or another net's copper. Without that rule the automatic stitch
  happily bridged pads to the wrong island.
- Front traces with halos slice whatever they cross. Across the barn wall they isolated ground pads
  until the detector was rearranged around two shared vertical stitches.
- Wall stitches that extend past the roof cut by even 14 px short ground to the barrel.
- Order resistor columns to match the counter chip's pin order (c, b, e, a, d for the CD4026) so the
  back routes do not cross.
- Check component bodies for overlap, not only copper. The battery snap once sat under the reset button.
