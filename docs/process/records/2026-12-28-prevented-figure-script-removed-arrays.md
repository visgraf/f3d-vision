# Prevented: the report's figure script read a run whose arrays had been removed

- kind: prevented
- date: 2026-12-28
- by: ClaudeChat, from Claude Code's repository status relayed by Luiz
- concerns: `docs/technical-report/make_figures.py` and `docs/presentation/tech-report-2-contract.md` (first draft)

The second edition's figure script and contract were written to read the official
reproduction, `previews/greedy-foveal-official-baseline-2/`, because the Engineering-2
report lists it as run evidence. On 2026-11-30 Luiz had the greedy-run `.npz` files
cleaned out of `previews/` (7,825 files, 12.38 GiB). That run lost its arrays; so did
the smoke runs. The JSON records, images and point clouds were kept.

`previews/` is gitignored, so the repository did not know. The step would have failed
on the workstation at its first command. As relayed, and not checked by ClaudeChat:

- `previews/playground-sparse-lattice/` is intact (715 `.npz`), and so is its demo
  cache (356). It is now this repository's only complete run of the official baseline.
- The cleanup's summary and its two manifests are on the workstation, in
  `previews/_cleanup/` (`2026-11-30-greedy-npz-summary.md`). They say what each folder
  lost and how to regenerate it.
- Reports written before 2026-11-30 describe their run folders as they were then.
- A comparison with `check_equivalence.py run` needs a freshly generated run as `--run`.

Outcome: script, text and contract now use `previews/playground-sparse-lattice/`, which
the official reproduction matched bitwise; timings in the text are that run's. The
contract confirms the run's file count before anything else.
