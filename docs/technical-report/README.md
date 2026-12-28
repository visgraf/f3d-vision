# Active Foveal 3-D Vision — technical report

**Status: SECOND EDITION, ACCEPTED** by Luiz on 2026-12-28. Tag `active-foveal-3d-vision-tech-report-2`.

    ACTIVE_FOVEAL_3D_VISION_TECH_REPORT_2_ACCEPTED

Accepted PDF: `active-foveal-3d-vision.pdf`, sha256
`459133549f20cc60c8c29545554574ffbb32fea8f3d39599a7c32450eafa2db3` (23 A4 pages). It was built at `4939e9c`, and acceptance
did not change it. Contract and report: [`tech-report-2-contract.md`](../presentation/tech-report-2-contract.md),
[`tech-report-2-report.md`](../presentation/tech-report-2-report.md).

**The first edition** (October 2026) stays at tag `active-foveal-3d-vision-tech-report`
(`ACTIVE_FOVEAL_3D_VISION_TECH_REPORT_ACCEPTED`; PDF sha256
`43f165247a18b50ce3b7f46c2cebf179c5f31952a0c646791232e2d4775669b5`, 20 A4 pages).

*Active Foveal 3-D Vision: A Fixate–Reconstruct–Saccade Playground for 360-Degree Scene Reconstruction* documents the
official Greedy Foveal Playground baseline. It presents the system as a controlled proof of concept and reproducible
computational baseline, from the present-day viewpoint. It is not a history of the project.

- The first edition documents v0, tag `greedy-foveal-playground-baseline`: 542 fixations.
- The second edition documents the sparse covering lattice, tag `greedy-foveal-playground-baseline-2`: 356 fixations. It
  adds the three gaze-lattice experiments that led to it and the standalone
  [visgraf/foveal-playground](https://github.com/visgraf/foveal-playground). v0 stays as the comparison.

| file | what |
|---|---|
| [`active-foveal-3d-vision.tex`](active-foveal-3d-vision.tex) | the canonical source (LaTeX, 11 pt, A4) |
| [`references.bib`](references.bib) | the four historical references |
| [`active-foveal-3d-vision.pdf`](active-foveal-3d-vision.pdf) | the compiled report |
| [`make_figures.py`](make_figures.py) | writes the raster figures, the growth-curve data and the run-derived numbers in `figures/`, and checks the numbers in the text |
| `figures/` | report figures, the growth-curve CSVs, `report-facts.tex` (numbers quoted through macros) and `figure-sources.json` (provenance) |

The canonical technical description remains
[`docs/architecture/greedy-foveal-playground.md`](../architecture/greedy-foveal-playground.md). The canonical measured
evidence is the [Engineering-2 report](../engineering/sparse-lattice-baseline-report.md) and the
[Playground-1](../playground/gaze-lattice-report.md), [Playground-2](../playground/sparse-lattice-report.md) and
[Playground-3](../playground/cap-2deg-report.md) reports. This report presents those sources and does not replace them.

## Compile

No experiment, render or replay is needed. From this directory:

    mkdir -p build
    pdflatex -output-directory=build active-foveal-3d-vision.tex
    bibtex   build/active-foveal-3d-vision
    pdflatex -output-directory=build active-foveal-3d-vision.tex
    pdflatex -output-directory=build active-foveal-3d-vision.tex
    pdflatex -output-directory=build active-foveal-3d-vision.tex    # floats settle on the third pass after bibtex
    cp build/active-foveal-3d-vision.pdf .

Where `latexmk` is installed, `latexmk -pdf -outdir=build active-foveal-3d-vision.tex` does the same. `build/` is
gitignored.

The build uses only standard TeX Live packages: geometry, lmodern, microtype, amsmath, graphicx, booktabs, tabularx,
xcolor, enumitem, caption, subcaption, TikZ / pgfplots, natbib, fancyhdr and hyperref. Figures 1 and 8 (the
architecture diagrams) and Figure 6 (the growth curve) are drawn by LaTeX itself.

## Where the figures come from

`make_figures.py` writes every raster figure, the growth-curve data and `figures/report-facts.tex`. It reads only
existing products and renders nothing:

- **The frozen baseline run** (Playground-2), `previews/playground-sparse-lattice/`, in the workstation's shared checkout:
  the trajectory, the coverage history, the saved decision states, the #169 point patch and calibration, and the post-hoc
  evaluation. The run's `freeze.json` is pinned by sha256 and verified before anything is read.
- **The accepted demo of the same run** ([report](../presentation/official-baseline-demo-report.md)):
  - the final and reference panoramas in `visuals/playground-sparse-lattice-demo/`;
  - the 3-D map view, cropped from `demo-final.png` (hash-checked against the demo report);
  - the #169 eye crops in `previews/playground-sparse-lattice-demo-cache/`.
- **The lattice construction** in `tools/greedy_foveal/explorer.py`, for the lattice figure. It needs no run.

It never opens the Breadth-1 reference EXR. `figures/figure-sources.json` records the mode, the sha256 of every input and
output, and every derived number. To regenerate, from the repository root (presentation only):

    .venv/bin/python docs/technical-report/make_figures.py

**The text check.** The script compares 30 numbers typed in the `.tex` with the values it computes from the run, and exits
nonzero if one is missing from the text. `make_figures.py selftest` shows that this check can fail.

**Draft mode** needs no workstation: `make_figures.py --draft SIGNATURE`, with `tests/known-answer/playground-2-signature.json`
of visgraf/foveal-playground. The trajectory, the growth curve and the lattice figure are then final. The other images are
stamped PENDING, and the numbers that need the run print as `pending`.

**File names** keep the first edition's figure numbers. `fig4-*` is now Figure 5, `fig5-*` Figure 6 and `fig6-*` Figure 7.
`fig5-growth.csv` and `fig5-global.csv` are still the first edition's run (v0): Figure 6 draws them for comparison, and the
[slides](../presentation/README.md) cite them.

## Measured source

Unless the text names another run, MEASURED numbers come from the frozen baseline run (Playground-2, `freeze.json` sha256
`3f8bf4bd…`, made at `70d992e`). Engineering-2's official reproduction is bitwise equivalent to it in every control-path
product (23 / 23 equivalence checks). Headline values: 356 fixations; 100.00 % SEEN; 99.26 % DEPTH; 315 local / 40 global
saccades; 16,943,073 surfels; 98.82 % of the first-hit reference solid angle within 12 mm (98.93 % of cells); 416 s.

The official reproduction itself (`previews/greedy-foveal-official-baseline-2/`) can no longer feed the figures: its
arrays were removed on 2026-11-30 (see the
[record](../process/records/2026-12-28-prevented-figure-script-removed-arrays.md)).
