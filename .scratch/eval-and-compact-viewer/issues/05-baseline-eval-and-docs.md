# 05: Baseline Eval and the docs

**What to build:** A reviewer finds evidence that the prompts work, and the docs match the new viewer and the Eval. A baseline Eval is run on the configured default models and its report committed. `DECISIONS.md` gains one paragraph and the README an Eval section. The demo script is rewritten around Rounds and clicks, with a beat that shows the Eval report. See the spec: `.scratch/eval-and-compact-viewer/SPEC.md`.

**Blocked by:** 02 (Run and grade fresh Deliberations), 04 (Compact turns and Ledger selection)

**Status:** done

- [x] A full baseline Eval is run on the configured default models; its report is committed (the only Eval report not git-ignored) and names those models
- [x] `DECISIONS.md` has one paragraph explaining why an offline **Grader** is consistent with rejecting a judge in the termination policy, quoting the baseline headline
- [x] The README has an Eval section: the command, its options, and how to read the report
- [x] The demo script anchors every pause point to a Round and a click (for example "Round 2, Critic: click `escalate C1`") instead of step counters, and still names the golden runs it uses
- [x] The demo script includes a short beat showing the baseline Eval report
- [x] The free-tier figure reads about 1,000 requests a day in the engine configuration, the README and the demo script
- [x] Every command and shortcut the README and demo script mention works as described

**Notes:** The baseline (`evals/20261203-004806/`, the configured default Nvidia models) reads 21/21 runs completed · 63/95 Hidden Ambiguities surfaced (25 partly, 7 missed) · 20/21 Target Questions reached, for $0.0218 of grading; its 21 run folders stayed local, so the report is the record. Two changes beyond this ticket, both asked for by the user on 2026-12-03:

- **The Grader is DeepSeek V4.1 Flash, not Claude Haiku** ("use deepseek, do not use claude"). It is still another family from the default debate models, so the baseline never grades a model's own work, but story 18's "different family from both model sets" no longer holds: an Eval on the paid set, or on the strong profile, is DeepSeek grading DeepSeek. The settings test now checks the default models only, and the configuration says so.
- **The viewer has an Eval tab**, which the SPEC's Out of Scope had excluded. It reuses the existing Grader on the Decision Document (not the transcript), behind GET/POST `/api/runs/{id}/grade`; grading happens only on "Grade this run" and the grade is kept as `grade.json` in the run folder. Server tests with the scripted fake LLM cover grading, keeping, the refusals (no expectations, no Decision Document, no API key) and a failed Grader call. The tab was checked by hand in Chrome on a scratch server with a fake Grader (golden-run grade, kept grade, model text set as text, a live run's tab once it ended). The three golden runs were then graded through the real endpoint and their `grade.json` committed, so the demo's Eval beat works offline.

The README screenshot `docs/images/viewer-golden-run.png` still shows the cards from before ticket 04.
