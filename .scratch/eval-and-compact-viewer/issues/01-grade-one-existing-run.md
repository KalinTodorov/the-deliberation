# 01: Grade one existing run

**What to build:** The engineer runs `deliberation eval --grade <run-id>` on a committed golden run and gets a graded report, with no new debate. This is the whole grading path, end to end. The **Hidden Ambiguities** and **Target Question** for the run's **Feature Request** are read from `docs/example-requests.md`. A new **Grader** role (its own model, temperature and prompt in the engine configuration, default `anthropic/claude-haiku-5.5` at 0) is called once with a forced tool call. It sees the **Feature Request**, the rendered **Decision Document**, the numbered **Hidden Ambiguities** and the **Target Question**, never the transcript. It returns one verdict per **Hidden Ambiguity** (surfaced, partly or missed, an evidence quote and a one-line reason) and one for the **Target Question** (reached or not reached, with evidence). A Markdown and JSON report with a headline is written to a timestamped folder under `evals/`. See the spec: `.scratch/eval-and-compact-viewer/SPEC.md`.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] All 21 sections of `docs/example-requests.md` parse; each names a request file that exists in `inputs/` and has at least one **Hidden Ambiguity** and a **Target Question** (tested against the real file)
- [x] A section that breaks the format fails with a message naming that section
- [x] A graded run is matched to its expectations by its **Feature Request**; a run whose request is not among the 21 is a setup error
- [x] The **Grader** is configured like the other roles, overridable with `--set grader.model=…`, and its prompt loads through the existing prompt repository
- [x] The **Grader**'s answer is schema-checked, with exactly one verdict per **Hidden Ambiguity** by number; an invalid answer is re-asked once with the error, then reported as a grading failure, never as "missed"
- [x] Anything in the **Decision Document** (scope, **Assumptions**, **Success Criteria**, rejected items, **Open Questions**) can count as surfaced; the Grader prompt says so
- [x] The report shows a headline (**Hidden Ambiguities** surfaced, partly and missed; **Target Question** reached), then per request: run ID, **Termination Reason**, Round count, and each verdict with its evidence
- [x] The report records the debate's models, the Grader's model, and the run's tokens and cost
- [x] Reports are written as Markdown and JSON in `evals/<timestamp>/`; local reports are git-ignored
- [x] An unknown run ID or a missing API key exits with code 2 before any model is called
- [x] Tests run the grading on the scripted fake LLM: all surfaced, a mix with its totals, an invalid answer re-asked then failed, a missing or duplicated verdict treated as invalid
- [x] The domain types and totals live in the domain layer, the grading in the application layer, the parser and report writer in infrastructure; the import-linter contracts stay green
