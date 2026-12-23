# Support 3 écrans 32" — fabrication package

> **Build version 2, in the [`v2/`](v2/) folder.** The first release (the files at the root of this repository) cannot be assembled: the clamp jaws overlap and nothing holds the screen on its rotation pin. Those files are kept for reference only. Start with [`v2/README_v2.md`](v2/README_v2.md).
>
> Version 2 has been checked in CAD and by hand calculation. It has not been built or load-tested yet.

The drawings and sheets are in French (shop language); this README is in English.

## Version 1 contents (reference only, do not build)

| Path | What it is |
|---|---|
| `Support_ecrans.sc` | The SolidCraft design: assembly with 16 parts, 14 joints, 4 configurations (3/2 screens × clamp/grommet), 2 motion studies |
| `Plans_Support_ecrans.pdf` | 10 A3 drawing sheets: overview, dimensioned layout, every manufactured part (A01–A16), 3D-printed parts table, assembly notice with torques |
| `Nomenclature_Support_ecrans.xlsx` | Material sheet: parts list with masses (formulas), hardware list, raw-stock cut list (+10 %), 3D-print sheet with filament, load check. Blue cells are editable inputs |
| `STEP/Support_ecrans_assemblage.step` | Full assembly for any CAD tool or a fabricator |
| `STL/P01…P13_*.stl` | 3D-printable parts, one file per part type; the suffix `_xN` is the quantity to print. All checked watertight, size verified |
| `DXF/T01…T14_*.dxf` | Laser-cut profiles (mm). T01/T02 are true sheet-metal flat patterns with bend lines (layer BEND_*) and bend notes; `*_pliage.csv` = bend tables (k = 0.44, R5) |
| `Images/` | Renders and two animated GIFs (3→2 screens, tilt/rotation) |

## Part numbering

- **A01–A16**: steel / aluminium parts (laser, bending, welding, machining). Finish: powder coat RAL 9016.
- **P01–P13**: 3D-printed parts (PA12 / PETG / TPU).
- **T01–T14**: DXF laser files for the flat pieces of the A-parts.
- In version 2, P01 (pivot sleeve) and P05 (washer) are steel parts, not prints.

## Before fabrication

See [`v2/README_v2.md`](v2/README_v2.md): build notes, limits and what was not checked.

## Website (GitHub Pages)

`site/` is a static page with an interactive three.js view of the assembly (real joints, pull-apart view, part picking) and download links to every file in `v2/`. `.github/workflows/pages.yml` builds and deploys it on every push to `main` or `master`.

- **First time**: on GitHub, open *Settings → Pages* and set *Source* to **GitHub Actions**. The site appears at `https://<user>.github.io/<repo>/`.
- **Preview locally**: `node tools/build-site.mjs` then serve `_site/` (for example `python -m http.server -d _site`) and open http://localhost:8000. It must be served over http, not opened as a file.
- **After changing the STEP**: regenerate the web model with `npm i occt-import-js@0.0.23` then `node tools/step_to_glb.cjs v2/STEP/Support_ecrans_v2_assemblage.step site/model`. Export the STEP with every joint at 0.
- **After changing the model or a DXF**: regenerate the drawings with `pip install build123d matplotlib pillow` then `python v2/tools/make_drawings.py`.
