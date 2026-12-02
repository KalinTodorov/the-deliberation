# 02: Run and grade fresh Deliberations

**What to build:** The engineer runs `deliberation eval` and gets a graded report of fresh **Deliberations** of the example **Feature Requests**. It runs all 21 by default or only the ones named with `--only`, on the configured models or a named `--model-set`, with the usual `--set` overrides. Up to `--jobs` (default 4) **Deliberations** run at once, each writing its normal run folder, and the terminal shows progress as each run finishes and is graded. A run that aborts, or whose grading fails, is reported as failed with its error and left out of the totals. See the spec: `.scratch/eval-and-compact-viewer/SPEC.md`.

**Blocked by:** 01 (Grade one existing run)

**Status:** done

- [x] `deliberation eval` runs the 21 example requests and grades each; `--only` takes request names (the input file names) and runs only those
- [x] `--model-set` uses an existing entry of the engine configuration's model sets; with none named, the configured models are used, as `deliberation run` does
- [x] `--set` overrides apply to the Eval's **Deliberations** and to the **Grader**
- [x] `--jobs N` runs up to N **Deliberations** at once (default 4); each writes its normal run folder, which opens in the viewer
- [x] The terminal prints one line per run as it finishes and is graded
- [x] The headline reads like "20/21 runs completed · 41/50 Hidden Ambiguities surfaced · 16/20 Target Questions reached", with partly-surfaced shown separately
- [x] An aborted **Deliberation** and a failed grading each appear as failed, with the error, and are left out of the ambiguity and Question totals
- [x] An unknown request name or model set exits with code 2 before any model is called
- [x] Tests on the scripted fake LLM cover a completed run graded end to end and an aborted run reported as failed
