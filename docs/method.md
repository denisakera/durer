# Method: how an etching becomes a circuit board

This is the pipeline implemented in `src/durerpcb.py`. All coordinates in the design files are
pixels of the source scan `DP815897.jpg` (3793 x 2661 px, x to the right, y down). One pixel is
0.0898 mm: the plate is 321 mm wide over 3574 px.

## 1. Ink becomes copper

The scan is converted to grey. Every pixel darker than 125 (of 255) is ink, and ink is front copper.
A 3 x 3 morphological close joins strokes that the scan broke by a pixel; connected fragments under
12 px are dropped as scanner noise. Everything outside the board outline (image crop x 100..3700,
y 95..2545, giving 323.3 x 220.0 mm) is erased. The result is cached in `src/_ink_cache.npy`; delete
the cache after changing the threshold.

Why 125: it is the threshold at which the binarised image has the same tonal weight as the print.
At 151 the copper looked visibly heavier than Dürer's lines.

At this stage the etching is one conductor. The plate border, the sky hatching and the foreground
tie almost every stroke to every other stroke. Measured on the scan, 93 percent of the ink is one
connected component. As copper it would be one short circuit.

## 2. Seams split the picture into nets

A *cut* is a polyline or closed polygon along which ink is erased 0.45 mm wide (the kerf). Cuts
follow contours that already exist in the picture (the roof edge, the barrel outline, a figure's
silhouette), about 0.7 mm outside the drawn outline, so Dürer's own outline stroke stays whole and
the seam reads as a faint lighter line beside it. An *island* is a closed cut plus the name of the
net inside it and one or more *seed* points that say which copper fragments belong to that net.

The shared vocabulary of the three boards:

| Picture element | Electrical role |
|---|---|
| the uncut landscape, sky and border | +9 V (VCC), the battery's positive plate |
| the barn roof, cut free along its outline | GND, and the carrier for the chips |
| the cannon barrel, cut free | SENSE electrode (boards 1 and 2) |
| the five figures, each cut free | organ keys K1..K5 (board 3) |

## 3. Stitches tie hatched areas into one conductor

Dürer's thatched roof is drawn as many separate vertical strokes. Cut free, it would be dozens of
islands, not one. Thin horizontal *bus rows* (0.35 mm, no clearance halo) are drawn across the roof
as extra ink before anything else happens, so they are part of the island from the start. The barrel
gets one stitch along its axis for the same reason; the barn wall gets two short vertical stitches
to tie the plank strokes under the transistors.

Stitches and buses are drawn before labelling and before halos. That order matters: a foreign pad's
halo may cut a stitch, but a stitch can never short to a foreign pad.

## 4. Pads merge or get a halo

Every component is through-hole. Footprints (TO-92, axial resistor, 5 mm LED, DIP-8/14/16, 7-segment,
tactile switch, wire pairs, vias) are placed by image coordinates and rotation. For each pad the
builder decides:

- **own island under the pad**: the pad merges into the hatching with no clearance ring;
- **another net's island under the pad**: the pad gets a 0.4 mm halo erased around it and must be
  reached from the back;
- **stray stroke or white paper under the pad**: the pad merges if a short straight stitch can reach
  its island without crossing a cut or another net's copper, otherwise it gets a halo.

After the halos are applied, every merged pad is checked again. If a halo isolated the stroke a pad
sits on, a stitch is added.

## 5. Front traces and back traces

Short local connections are drawn on the front as 0.5 mm lines with a 0.4 mm halo, deliberately
straight so they read as later additions, not as drawing. Longer interconnects go on the back copper,
which otherwise holds only the pads. The back router tries a straight line, then L, Z and U detours
(0.45 mm wide, 0.3 mm clearance) against a raster of what the back already holds; explicit waypoints
override it where the automatic choice was ugly. In a single-sided home-etched version every back
trace is a jumper wire.

## 6. Verification before anything is exported

For each board:

1. Front and back copper are labelled into connected components. Pads join their front and back
   component; seeds join their front component. Union-find then groups everything. Every named net
   must be exactly one group, and no group may carry two nets.
2. Different nets' front copper is dilated by half the minimum spacing (0.3 mm) and checked for
   overlap.
3. Component bodies are checked against each other for physical overlap.
4. Reported for the record: number and size of stray fragments (copper that belongs to no net, which
   is harmless and expected in an etching), copper area, and the share of copper in lines thinner than
   0.18 mm (about 11.5 percent, which is why the fab is told that dropouts in fine lines are acceptable).

Gerbers are written only if all checks pass. Each board's `*_verify.txt` is this report.

## 7. Export

- **F_Cu**: the front copper mask is upsampled 2x and traced with OpenCV contours (full hierarchy).
  Each contour becomes a Gerber region; nesting depth decides polarity (even = dark, odd = clear) so
  holes in the hatching come out as holes. Pads are flashed on top.
- **B_Cu**: pads and routed lines as vector flashes and strokes.
- **F_Mask**: fully open. The front is bare copper, meant to be seen and touched.
- **B_Mask**, **B_SilkS**: normal mask and mirrored designators on the back.
- **PTH.drl**: Excellon plated holes. **Edge_Cuts**: the board outline.
- A `README_FAB.txt` tells the fab the front is artwork and not to "repair" it.

A re-parse of the exported Gerbers with gerbonara and a rasterisation of the muzzle region against
the source raster agree (IoU 0.89; the difference is sub-pixel contour quantisation).

## Renders

- `*_copper_top.png`: the front copper at full resolution, black on white. This is the modified etching.
- `*_overlay.png`: the original, faded, with cuts in red, front traces blue, back traces green, merged
  pads orange, haloed pads purple, and component outlines with designators.
- `*_assembly.png`: the copper with component outlines and designators, for the person soldering.
