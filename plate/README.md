# Landscape with the Cannon · resistive touch plate

[KiCad project](plate.kicad_pro) · [Schematic](schematic.pdf) · [Gerbers and drill](gerbers.zip) · [DRC](drc.txt) · [ERC](erc.txt)

![Gold finish simulation](gold.png)

The 320 × 217 mm outline frames the printed area of [the supplied Met scan](../DP815897.jpg).
`F.Cu` follows the ink with a wider copper backing. `F.Mask` opens the original
hatching within it. This lets the finest lines be defined by the mask while
keeping wider, continuous metal under each contact. Decorative copper floats.
There is no front printing, solder paste, or component assembly.

![Location of the two electrodes](contacts.png)

The two isolated regions meet near **x = 163.9 mm, y = 148 mm** from the top
left. The copper gap is 0.6 mm. Nominal exposed areas are 32.21 mm² (E1)
and 41.09 mm² (E2). The coloured outlines above are guide marks only.

## Build and test

* Two layers, 1.6 mm FR-4, 1 oz copper, **ENIG and matte black solder mask**.
  Request tenting on both 0.30 mm plated vias. Keep all front mask windows and
  decorative copper; ask CAM to preserve isolated features rather than remove
  floating metal or automatically expand openings.
* Confirm **0.10 mm black mask openings and webs**, including isolated dots,
  and registration within the 0.10 mm minimum backing allowance with the fab.
  Request a mask proof. These process limits are separate from KiCad DRC.
  The copper art uses a 0.20 mm grid, the rear traces are 0.30 mm wide and
  the project minimum edge clearance is 0.50 mm. Check flatness with the fab
  because copper coverage is asymmetric.
* Fit Q1 BSS138 (SOT-23, 1 gate / 2 source / 3 drain) and 0805 resistors
  R1 10 MΩ, R2 10 kΩ, R3 1 MΩ on the rear. Clean flux carefully around the
  high-impedance gate. J1 is three solder lands for leads, labelled on the rear.
* Use an isolated 3 V battery and a high-impedance meter between AIN and GND.
  Expect AIN near 3 V at rest. Bridge E1 and E2 with a 100 kΩ resistor:
  the nominal gate voltage is 2.70 V and AIN should fall toward 0 V.
  Remove the bridge and check recovery. A dry finger may give a weaker signal.
  Output is for an external input; there is no onboard counter.
* This adapts the [reference switch](https://wiki.idiot.io/_media/pasted/20201005-063537.png)
  with R3 in series with the drive contact. It limits drive current to 3 µA
  at 3 V even if E1 is grounded. The prototype has no dedicated ESD clamp.
  Test with a resistor or fingertip. Ordinary ENIG, mask and assembly residues
  are not qualified for oral contact; use a separately qualified interface
  for licking. Hardware sensitivity and durability have not been bench tested.

## Rebuild

Run from this directory with Python 3, NumPy, opencv-python-headless and Pillow
(DejaVu Sans for the guide). `build.py` overwrites the generated KiCad project
and local libraries. Keep manual edits in a separate copy.

```sh
python3 build.py
python3 guide.py
kicad-cli sch erc plate.kicad_sch -o erc.txt
kicad-cli pcb drc --schematic-parity plate.kicad_pcb -o drc.txt
kicad-cli sch export pdf plate.kicad_sch -o schematic.pdf
kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Mask,B.Mask,B.Paste,B.Silkscreen,Edge.Cuts -o fab/ plate.kicad_pcb
kicad-cli pcb export drill -o fab/ plate.kicad_pcb
zip -j gerbers.zip fab/plate*
python3 check_plot.py
```

KiCad 10.0.8 was used for plotting. The front-mask Gerber regions were rasterized
on the original 0.10 mm grid and compared with `gold.png`: zero mismatched cells.
The preview illustrates colour and geometry, not plating reflectivity.
