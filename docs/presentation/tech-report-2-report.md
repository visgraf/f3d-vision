# The technical report, second edition: workstation report

**Status: EXECUTED, REVIEW PENDING.** Machine half of the acceptance: C1–C5 pass and N1 fails, as required. The
reading half (Luiz reads the PDF) is open. Contract: [`tech-report-2-contract.md`](tech-report-2-contract.md).

| item | value |
|---|---|
| branch | `presentation/tech-report-2` |
| head executed | `cc7ddf84ed2f8a81c9bad999a6782749bf25b52e`, in an isolated worktree with the `.venv` symlink |
| result commit | the commit that adds this file |
| executed by | Claude Code, on the workstation, 2026-12-28 |
| run read | `previews/playground-sparse-lattice/`, `freeze.json` sha256 `3f8bf4bd…4a7d` (checked by the script) |

Nothing was rendered and no run or smoke run was made.

## Premise (confirmed before C1)

`previews/playground-sparse-lattice/` holds 715 `.npz` files; `previews/playground-sparse-lattice-demo-cache/eyes/`
holds 356 (`find … -name '*.npz' | wc -l`).

## Commands and results

The commands are those of contract section 4, in its order. After the placement fixes below, C2, C3, N1, C4 and C5 were
run again on the final `.tex`; the results were the same and the regenerated figures were byte-identical. C1 was run
again with this report in place.

| # | result | lines, verbatim |
|---|---|---|
| C1 | PASS | `[repository-layout] SUMMARY checked=667 failed=0`<br>`[report-figures] SELFTEST PASS (4/4)` |
| C2 | PASS, exit 0 | `[report-figures] mode final: wrote 23 files, 0 pending; text check 30 / 30` |
| C3 | PASS, exit 0 | no output (no difference) |
| N1 | FAILS as required, exit 1 | `STOP <scratch>/previews/playground-sparse-lattice/freeze.json is not the frozen baseline run's freeze` |
| C4 | PASS | no error, no undefined reference, no overfull box |
| C5 | PASS | `0` |
| C6 | PASS after the fixes below | all pages with a figure (5, 8, 10, 11, 12, 16, 17, 21) inspected: no overlap, no clipped label, no stamped image |

In C1 the count at `cc7ddf8`, before any change, was `checked=667 failed=0`. In N1 `<scratch>` abbreviates the session's
scratch path; N1 stopped before writing any figure (hashes compared).

## The PDF

`docs/technical-report/active-foveal-3d-vision.pdf`: 23 A4 pages, sha256
`459133549f20cc60c8c29545554574ffbb32fea8f3d39599a7c32450eafa2db3`.

## The 11 values now in `figures/report-facts.tex`

Computed by C2 from the frozen run.

| macro | value | what |
|---|---|---|
| `FxPoints` | 60,699 | points of fixation #169 |
| `FxMatched` | 6,974 | of them, matched to existing surfels |
| `FxNew` | 53,725 | of them, new surfels |
| `FxMapAfter` | 9,384,403 | surfels in the map after #169 |
| `PtsMedian` | 65,166 | median points per fixation |
| `PtsMin` | 16,730 | minimum |
| `PtsMax` | 65,536 | maximum |
| `MapMB` | 1,017 | size of `final-map.npz`, MB |
| `FusFirst` | 0.13 | mean fusion seconds, first 100 fixations |
| `FusLast` | 0.42 | mean fusion seconds, last 100 fixations |
| `FusMax` | 1.95 | maximum fusion seconds |

## Fixes (contract section 6: placement and size of labels)

C6 found labels touching lines or misaligned in four figures. All fixes are in the `.tex`. `make_figures.py` did not
change.

| figure | defect | fix |
|---|---|---|
| 1 | "fuse" lay on its arrow | label moved above and left of the arrow |
| 2 | "RIGHT FOVEA" sat lower than the other panel labels | common text depth for the panel labels |
| 7 | column headers at different heights; the INSTANCE header wider than its panel | common text depth; headers at 6.3 pt |
| 8 | "pairs", "patch", "S, V" and "map-driven attention" crossed the group frames | tighter group frames (2.5 pt), two columns shifted by 0.08 cm, labels centred in the gaps, the "future" label at 5.5 pt |

No sentence, number or label wording changed: the words that `pdftotext` extracts from the PDF are the same before and
after the fixes (sorted word lists compared, no difference), and so is the page count. Figure 2's new point patch needed
no change of size or position.

## Deviations

None from the contract's commands. One observation: `lattice-pitch.png` and `lattice-baseline.png` changed bytes against
the draft's, but they are pixel-identical (maximum difference 0).

## For ClaudeChat and Luiz

- `docs/technical-report/README.md` still says "SECOND EDITION, DRAFT", that 11 numbers await the workstation, and that
  the PDF in the directory is the first edition's. That is no longer true. It is text, outside the permitted fixes, so
  it was left for the acceptance commit.
- Contract section 8 (the wording of Section 13) remains open for Luiz.
