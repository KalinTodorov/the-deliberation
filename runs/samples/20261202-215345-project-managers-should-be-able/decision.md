# Decision Document

**Feature Request:** Project managers should be able to see the full history of engagement with a country before starting a new mission.

- Termination Reason: satisfied — The Critic signalled satisfaction in Round 4 with no Blocking Challenge open; there was no Challenge left open.
- Rounds: 4

## Summary

The Deliberation settled a read-only Country Engagement History view opened from a country record and reachable by a 'View engagement history for <country>' link on the mission form once a country is selected (S3), paginated at 50 entries and filterable by date range, engagement type and counterpart/ministry (S2), with each row showing date, engagement type, counterpart/ministry, owning project or team, the entry's summary and a link to the source record, and no default date cutoff (S1). An entry's country association is fixed as it stood on the entry's date, so a counterpart's later ministry move neither relocates nor removes past entries; the feature creates no records and applies no visibility rule of its own — a move appears only if the owning team logged it as an ordinary engagement entry, rendered under the CRM's existing access rights (S1, S4). Restricted records are excluded entirely from rows, counts and totals and the feature grants no new visibility, with a standing generic header statement saying so (S4, S5). Explicitly excluded: any change to access rights or visibility policy (X1), analytics and scoring (X2), automatic ingestion from email, calendar or documents (X3), a mandatory review step or recorded sign-off before mission creation (X4), and export, print, cross-country comparison or editing from the view (X5). Country-association coverage is now an owned pre-release gate: the operations data owner runs a coverage report over all retained entries, signs the figure into the release notes, and coverage below 95% ships with a visible completeness statement giving the measured figure (A1, SC4). The Deliberation ended satisfied in Round 4 with no Challenge left open; whether a project manager starting a mission may open engagement restricted to another project, team, regional coordinator or executive-level staff remains an Open Question for the data owner (C1, escalated, not resolved). Two residual wording items were left to the delivery team rather than raised as Challenges: A1 and SC4 state the same 95% coverage gate twice (SC4 to be read as governing), and S1's 'counterpart/ministry' row field should be pinned to the ministry as at the entry date rather than at read time.

## Scope

### In scope

- **S1** A Country Engagement History view, opened from a country record, listing every retained engagement entry associated with that country in reverse chronological order: entries logged against the country itself, entries logged against that country's linked contacts and ministries, plus completed and active missions in that country. An entry's country association is evaluated as it stood on the entry's date — the country of the contact or ministry at the time the engagement was logged — so a counterpart who later moves ministry does not move or remove past entries. The view is read-only and creates no records: a counterpart's ministry change appears in the history only if the owning team has logged it as an ordinary engagement entry under existing capture practice, and such an entry renders under the same access rules as any other engagement entry (S4) — the feature generates no entry and applies no visibility rule of its own. Whether ministry changes are captured as engagement entries at all is existing capture practice owned by the operations data owner and is not changed here. Each row shows date, engagement type, counterpart/ministry, owning project or team, and the entry's summary, with a link to the source record. No default date cutoff — the view shows the full retained history. _(proposed in Round 1; challenged by C3 in Round 1; challenged by C4 in Round 3; revised in Round 3; revised in Round 4)_
- **S2** The view is paginated at 50 entries per page and filterable by date range, engagement type and counterpart/ministry; filters are reflected in the row count shown at the top of the view. _(proposed in Round 1)_
- **S3** Entry point at mission creation: when a project manager starts a new mission and has selected a country, the mission form shows a 'View engagement history for <country>' link that opens the Country Engagement History view for that country (side panel or new tab). Mission creation is never blocked by the view — the project manager can proceed without opening it, and no review or acknowledgement is recorded. _(proposed in Round 1)_
- **S4** The view renders only engagement records the requesting user is already entitled to open under the CRM's existing access rights, and excludes restricted records entirely — from rows, counts and totals — so the view never reveals the existence of a record the user cannot open. The feature grants no new visibility to any role. _(proposed in Round 1)_
- **S5** The view header carries a standing statement that it shows only engagement the requesting user is entitled to open under the CRM's existing access rights, and that engagement restricted to other projects, teams, regional coordinators or executive-level staff is not included or counted. The statement is generic: it never names, counts or otherwise reveals an excluded record. _(proposed in Round 3; answers C1)_

### Out of scope

- **X1** Any change to access rights or visibility rules. Whether project managers should see engagement currently restricted to a project, team, regional coordinator or executive-level staff is a policy decision for the data owner (executive-level staff owning the CRM's access model), and is explicitly not built here. _(proposed in Round 1; challenged by C1 in Round 1)_
- **X2** Analytics, trend charts, risk or relationship-health scoring, and generated briefing points or recommendations derived from the history. _(proposed in Round 1)_
- **X3** Automatic ingestion of engagement from email, calendar or documents. The history covers only records already logged in the CRM. _(proposed in Round 1)_
- **X4** Making review of the history a mandatory step before a mission can be created, and recording any sign-off that the history was read. _(proposed in Round 1)_
- **X5** Export, print or PDF of the history, cross-country comparison, and editing or correcting engagement records from the view — the view is read-only and links to source records for changes. _(proposed in Round 1)_

## Assumptions

- **A1** Engagement records already carry a country association — directly, or through the contact or ministry they are logged against — and a date, so the history can be assembled without new data capture. This is checked, not assumed: before release the operations data owner (the team that owns engagement capture) runs a one-off coverage report over all retained engagement entries recording the share that resolve to a country, and accepts that figure. If coverage is below 95%, the view ships with a visible completeness statement giving the measured coverage until the owner closes the gap. (revised)
- **A2** Project managers are currently entitled to a subset of a country's engagement (at minimum their own projects' records and non-restricted records), so 'full history' means the full history they are entitled to see, not every record in the system. (accepted)
- **A3** A mission is always created with a country selected before the mission record exists, so the country context is known at the point the history link is offered. (accepted)

## Success Criteria

- **SC1** Access parity: across a test set covering project-restricted, team-restricted and executive-only engagement records, no user sees any entry in the history view that they could not already open from its source record — zero exceptions.
- **SC2** Speed of access: for a country with 2,000 retained engagement entries, a project manager reaches the history from the mission form in one click and the first page renders in 3 seconds or less at the 95th percentile.
- **SC3** Usefulness: in a moderated test with five project managers, each finds the most recent engagement with a named ministry for a given country in under 30 seconds with no training.
- **SC4** Coverage is measured and recorded before release: a coverage report over all retained engagement entries records the share that resolve to a country, and the operations data owner signs off that figure in the release notes — no release ships without a recorded figure, and a figure below 95% blocks the release until the completeness statement is in place.

## Rejected

_None._

## Open Questions

- **C1** (blocking) May a project manager starting a new mission open engagement that is currently restricted to another project, team, regional coordinator or executive-level staff — or does a PM proceed on a partial history, and if so who owns that accepted limitation? The Critic named the data owner (executive-level staff owning the CRM's access model) as the deciding role: they must either permit restricted engagement metadata to surface for the country (at minimum a count such as '3 further entries exist that you cannot open — request access') or confirm that a partial history is acceptable, with the risk owner named. Until they decide, the view follows existing access rights only (S4, S5) and grants no new visibility (X1).
  - Why it matters: A project manager prepares a new mission on health financing in country X. Another team ran a closely related mission there last year; its engagement records are team-restricted. The history view shows only her own project's two entries. She designs the mission from scratch, and the ministry counterpart asks why the organisation is re-proposing what was agreed eight months ago. The view's silence was read as 'no prior engagement'.
  - Suggested deciding role: the data owner (executive-level staff owning the CRM's access model)

## Key Tensions

- C1 (visibility): Critic — 'A project manager asks for the full history before starting a new mission in order to avoid duplicating or contradicting work another team already did — and under S4 the engagement of another project or team is invisible, so the case that matters most is exactly the case the view hides. The PM sees a clean, plausible history and concludes nothing has happened.' Proposer — 'I hold the access boundary in X1 (widening what a project manager may see is a policy decision for the data owner, not something this feature can invent)... The request is delivered against the access rights the CRM already has: S4 means the view never shows a row, count or total the PM could not already open from its source record.' The Critic escalated rather than resolved it: 'S5 mitigates the label risk but does not settle the visibility question.'
- C2 (coverage of country association): Critic — 'A1 states its own failure condition but no one owns checking it, and no Success Criterion or delivery step measures country-association coverage. The view will be labelled full history and PMs will trust it; if a material share of engagement sits on projects with no country link, the view is silently partial and the label is misleading.' Proposer — 'C2 is right that A1 named its own failure condition and nobody owned it. The revision names the owner (operations data owner), the check (a coverage report over all retained entries), the threshold (95%) and the behaviour when it fails (a visible completeness statement carrying the measured figure).' Resolved in Round 3.
- C4 (the ministry-move entry): Critic — 'The revised S1 adds that a counterpart's ministry move appears as a new entry under the new country, but no scope item says who creates that entry, what it contains, or which access restrictions it inherits. S4's guarantee covers records that already exist; it says nothing about a record the feature itself brings into being.' Proposer — 'both horns of the scenario are real — a system-generated row naming a restricted contact would leak existence past S4, while a promise of an entry nobody logs would make the full history label wrong. The fix is to remove the feature's claim to create anything.' Resolved in Round 4.

## Trajectory

| Round | Disagreement Score | Change |
| --- | --- | --- |
| 1 | 5 | - |
| 2 | 5 | +0 |
| 3 | 2 | -3 |
| 4 | 0 | -2 |

## Confidence Gaps

_None._

## Run Stats

- Tokens: 60236 prompt, 40329 completion
- Cost: $0.0216
- Duration: 281.9 s
