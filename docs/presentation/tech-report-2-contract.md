# The technical report, second edition: contract

**Status: DRAFT, not executed.** Requested by Luiz on 2026-12-28: update the technical report of this repository with
the latest results of `visgraf/foveal-playground`. Presentation only. ClaudeChat wrote this contract, the text and the
figure script; Claude Code finishes the figures and the PDF on the workstation.

| item | value |
|---|---|
| branch | `presentation/tech-report-2` (PROPOSED name), from `main` `bbee8ef` |
| first edition | tag `active-foveal-3d-vision-tech-report`: the v0 baseline, 542 fixations. The tag does not move. |
| run documented | the frozen baseline run (Playground-2), `previews/playground-sparse-lattice/` (code `70d992e`, `freeze.json` sha256 `3f8bf4bd…4a7d`). Engineering-2's official reproduction is bitwise equal to it in every control-path product, but its `.npz` arrays were removed on 2026-11-30 ([record](../process/records/2026-12-28-prevented-figure-script-removed-arrays.md)). |
| images | the accepted demo of the same run, `visuals/playground-sparse-lattice-demo/`, and its cache `previews/playground-sparse-lattice-demo-cache/` ([demo report](official-baseline-demo-report.md)) |
| standalone playground | `visgraf/foveal-playground` at `3bacd88` (2026-11-02): the same baseline, extracted, with a committed signature of the Playground-2 run |

## 1. What changes

1. **The report's baseline** becomes the sparse covering lattice: abstract, introduction, policy, parameters, results,
   discussion, limitations, conclusion, appendix. The sensor, geometry, fusion and evaluation sections keep their text
   except for run-derived numbers.
2. **New sections:** the three gaze-lattice experiments (Playground-1, -2, -3) against v0, and the standalone
   playground. New figure: the two lattices.
3. **`make_figures.py`** reads the frozen Playground-2 run and its demo, and writes the run-derived
   numbers that the text quotes to `figures/report-facts.tex`. It checks the numbers typed in the text against the run.
4. **`check_repository_layout.py`** declares the new files.

## 2. What deliberately does not change

- Every run product, `tools/greedy_foveal/`, the first edition's tag, and the slides.
- `figures/fig5-growth.csv` and `fig5-global.csv` stay the v0 run's: the slides cite them, and the new Figure 6 draws
  the v0 curve from them. The new run's data are `fig5-growth-356.csv` and `fig5-global-356.csv`.

## 3. State of the draft

ClaudeChat's sandbox has no run products. From the signature in `visgraf/foveal-playground` it produced, exactly:
the trajectory (Figure 5), the growth curve (Figure 6), the phase table and the lattice figure (Figure 4). The gazes
reproduce the signature's SEEN history to 4.4 × 10⁻¹⁶ (ClaudeChat sandbox, `make_figures.py --draft`).

Pending, and marked so in the draft: 11 numbers (the `pending` macros in `figures/report-facts.tex`), the images of
Figures 2 and 7, the DEPTH part of the coverage images, and the backdrop of Figure 5.

## 4. Commands and cost classes

From an isolated worktree at the branch head, with the `.venv` symlink; `scenes/` is not needed. All are Interactive or
Batch; nothing is rendered, and no new run or smoke run is part of this step.

**Before C1**, confirm the premise: `previews/playground-sparse-lattice/` holds 715 `.npz` files (356 point patches, 356
decision states, `coverage`, `evaluation`, `final-map`), and `previews/playground-sparse-lattice-demo-cache/eyes/` holds
356. If not, reject the contract.

| # | command | must |
|---|---|---|
| C1 | `.venv/bin/python tools/repository/check_repository_layout.py`; `.venv/bin/python docs/technical-report/make_figures.py selftest` | 0 failures; `SELFTEST PASS (4/4)` |
| C2 | `.venv/bin/python docs/technical-report/make_figures.py` | exit 0; `mode final`, `0 pending`, `text check 30 / 30` |
| C3 | `git diff --exit-code -- docs/technical-report/figures/fig5-growth-356.csv docs/technical-report/figures/fig5-global-356.csv` | no difference: the run on disk still has the gazes and histories of its signature |
| N1 | `.venv/bin/python docs/technical-report/make_figures.py --shared <scratch>`, where `<scratch>/previews/playground-sparse-lattice` is a symlink to `previews/greedy-foveal-official-baseline-2` | FAIL: `STOP … is not the frozen baseline run's freeze` |
| C4 | the build of `docs/technical-report/README.md`, then copy the PDF out of `build/` | no error, no undefined reference |
| C5 | `pdftotext docs/technical-report/active-foveal-3d-vision.pdf - \| grep -cwE "pending\|PENDING\|DRAFT"` | `0` |
| C6 | look at every page that has a figure | no overlap, no clipped label, no stamped image |

## 5. Acceptance

- **Machine half:** C1–C5 as stated, N1 FAILS.
- **Reading half:** Luiz reads the PDF.

## 6. Stop conditions and permitted fixes

**Stop and report** if C2 finds a number that is not in the text, if C3 shows a difference, or if a freeze or hash
check fails. Do not edit a number in the text to make the check pass.

**Permitted fixes:** the placement and size of images and labels in the `.tex` (Figure 2's panels may need it, since the
new patch has another shape), and defects of `make_figures.py` that do not change what is measured or checked. No change
to the text, to a number, or to any run product.

## 7. Results to record

Claude Code commits the regenerated `figures/`, the PDF, and `docs/presentation/tech-report-2-report.md` with: the branch
and commits; the commands run; the C1, C2, C3, C5 and N1 lines verbatim; the 11 values now in `report-facts.tex`; the
PDF's sha256 and page count; every fix and deviation.

## 8. Open for Luiz

- The branch name.
- The credits on the title page still name the first edition's surfaces (ChatGPT; Claude Code with Claude Opus 5.5).
- The wording of Section 13, "What is left for gaze selection to decide": on this lattice the policy decides the order
  of the fixations, not their number.
