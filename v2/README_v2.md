# Support 3 écrans 32" — v2

Version 2 replaces the files at the root of the repository, which could not be assembled. The full v1 → v2 list is in the `Modifs v2` sheet of the parts list.

| Path | What it is |
|---|---|
| `Support_ecrans_v2.sc` | SolidCraft design, 4 configurations (3/2 screens × clamp/grommet) |
| `Plans_Support_ecrans_v2.pdf` | 10 A3 sheets, projected from the model. Print at 100 % |
| `Nomenclature_Support_ecrans_v2.xlsx` | Parts, hardware, raw stock, prints, load check, v1 → v2 changes |
| `STEP/` | Full assembly, with every joint at 0 (arms straight) |
| `DXF/` | Laser profiles T01–T14 |
| `STL/` | Printed parts. No P01 or P05: they are steel now |
| `tools/make_drawings.py` | Regenerates the PDF from the STEP and DXF files |

## Before ordering
- **Do not use the v1 drawings or DXF files.**
- **Make one of each joint first** and test it with a real screen before ordering the full set.
- **Weld P01 sleeves** (steel tube 12×2, L30) into the arms, grind flush, then ream to Ø8.2. Mask the pivot faces before powder coating.
- **Fork gap: 32 mm (+0.3/0).** Use a 32 mm spacer as the welding jig.
- **T11 is two flats per hook** (80×10 and 80×7.5), welded. The v1 hook could not be bent and its DXF did not match the model.
- **The A13 pin goes through the plate** and is welded and ground flush on the screen side. No weld on the arm side: the hub sits there.
- **Do not hang a screen without the M4 set screw** in A11. It sits in the groove of the A13 pin and is the only thing holding the screen on.
- **Tighten the tilt with the hex key** (about 4 N·m). The knob alone is not enough for a 9 kg screen.

## Limits
- 9 kg per screen, VESA 100 only. VESA 75 holes would put screw heads under A13.
- Do not stretch both side arms straight forward: the clamp safety factor drops to about 1.5.
- In two-screen mode the elbows go 136 mm behind the desk edge.
- Loads are hand calculations, not FEA. Weld strength, the desk itself and long-term creep of the plastic pads were not checked. Nothing has been built or load-tested.
