# Decision Document

**Feature Request:** We need a better way to track who is the right person to contact in each country.

- Termination Reason: satisfied — The Critic signalled satisfaction in Round 2 with no Blocking Challenge open; the Minor Challenge C4 is escalated to humans.
- Rounds: 2

## Summary

The Deliberation settled a primary point of contact recorded on the country record — name, role, ministry/organization, preferred channel and last-confirmed date — with exactly one country-level entry point per country plus an optional ministry-level entry point that takes precedence, and an unassigned country flagged on the regional coordinator's exception list rather than silently showing another contact. A designation must reference an active contact record; when that record becomes inactive, is merged away, or is newly restricted, the designation is flagged to the accountable regional coordinator and the country goes on the exception list immediately, not at the next annual cycle. Reconfirmation within 10 working days of a recorded counterpart change and at least every 12 months now requires recorded evidence of what was checked and how, plus the actor, and designations lacking it appear on the exception list; countries without a coordinator fall to the Operations team queue. Visibility follows the CRM's existing access rights, showing ministry/role only for restricted contacts and creating no new access rule. Explicitly excluded: automatic contact discovery from email/calendar/mission attendance, validation or enrichment of contact details, any approval or multi-level sign-off workflow (the S4 change history with actor, timestamp and previous value is the only control, stated as a deliberate accepted risk), and bulk import or org-chart modelling. The Critic's proposed "dormant by design" exemption from the annual clock was conceded as a real gap on the evidence half but rejected on the exemption half, with the Proposer arguing a dormant country is exactly where a stale entry point costs most. It ended satisfied in Round 2 with a Satisfaction Signal and no Blocking Challenge open; Challenge C3 (whether a designation change needs a second pair of eyes) goes to the executive-level owner of country engagement and C4 (SC2 not measuring the new evidence requirement) is escalated to humans. A residual neither agent raised as a Challenge remains unaddressed: the Operations team queue is named as the fallback for unowned countries but has no accountable role or response deadline.

## Scope

### In scope

- **S1** The country record shows one designated Primary Point of Contact: contact name, role, ministry/organization, preferred contact channel, and the date the designation was last confirmed or changed. A designation must reference an active contact record and may never point at a record marked inactive or merged away. When the designated record becomes inactive, is merged into another record, or is newly restricted to a project, team or executive group, the designation is flagged to the S3 accountable owner for reconfirmation and the country appears on the exception list until it is reconfirmed — not at the next annual cycle; a restricted record still displays under S5's visibility rule while the flag is open. _(proposed in Round 1; challenged by C1 in Round 1; revised in Round 2)_
- **S2** Designation is recorded at two levels: exactly one country-level entry point per country, plus an optional ministry-level entry point that takes precedence for engagements with that ministry. A country with no country-level designation is flagged as unassigned on the regional coordinator's exception list rather than silently showing another contact. _(proposed in Round 1)_
- **S3** Every designation has one accountable owner — the regional coordinator for that country — who is prompted to confirm or replace it within 10 working days of a change of government counterpart being recorded for that country, and at least once every 12 months regardless of changes. A reconfirmation is not a bare timestamp: it records what was checked and how (a logged contact attempt on the existing channel, a note of the check, or a confirmed reply) and the actor who did it, and a designation whose last reconfirmation lacks that record appears on the exception list. Countries without a regional coordinator assigned fall to the Operations team queue. _(proposed in Round 1; challenged by C2 in Round 1; revised in Round 2)_
- **S4** Every change to a designation (set, replaced, cleared) is written to the country's engagement history with actor, timestamp and previous value, so the prior entry point can be reconstructed for any date. _(proposed in Round 1)_
- **S5** Visibility of the designation follows the CRM's existing access rights and introduces no new access rule of its own: a user who can view a country record sees its designation, and where the designated contact record is restricted to specific projects, teams or executive-level staff, a user without those rights sees that a designation exists and its ministry/role only, not the name and contact details. Any change to that rule is a decision for the role that owns access rights today, not for this feature. _(proposed in Round 1)_

### Out of scope

- **X1** Automatic discovery or suggestion of contact people from email, calendar, mission attendance or meeting traffic. _(proposed in Round 1)_
- **X2** Validation or enrichment of contact details — bounce checks on email addresses, external directory lookups, or merging duplicate contact records. _(proposed in Round 1)_
- **X3** An approval or multi-level sign-off workflow for designations: the accountable regional coordinator sets and changes the designation directly, with the change history as the audit trail. _(proposed in Round 1; challenged by C3 in Round 1)_
- **X4** Bulk import or spreadsheet editing of designations across countries, and ministry org-chart modelling beyond the single designated contact per ministry. _(proposed in Round 1)_

## Assumptions

- **A1** "The right person to contact" means the entry point for general country engagement. Contacts for a specific active mission or project stay with the mission or project lead and are unchanged by this feature. (accepted)
- **A2** The designated person already has a contact record in the CRM; the feature selects among existing contact records and never creates, merges or edits contact records itself. (accepted)
- **A3** One authority per country and per ministry is sufficient: where two people are genuinely co-equal leads, the coordinator must name one as the entry point and route the other through the preferred contact channel or a note. (accepted)
- **A4** Every member country already has a regional coordinator assigned in the CRM, so accountability is derived from existing ownership data and needs no new assignment configuration; any country lacking one surfaces on the Operations queue. (accepted)

## Success Criteria

- **SC1** In a usability test with 5 regional coordinators and 20 countries, each coordinator reaches the current primary contact for a country from the country list in 10 seconds or less without opening the full country record.
- **SC2** Thirty days after release, at least 95% of the ~100 member countries carry a designation confirmed on or after the release date, and the monthly exception report shows no designation older than 12 months and no unassigned country older than 10 working days after a recorded counterpart change.

## Rejected

_None._

## Open Questions

- **C3** (minor) Does a change to a country's designated entry point need a second pair of eyes? The proposer excluded any approval or notification step and left the audit trail as the only control; deciding whether that is acceptable — and if not, who is notified when a designation changes (the incoming coordinator, the Operations queue, or the executive-level owner for restricted contacts) — belongs to the executive-level owner of country engagement, not to this feature.
  - Why it matters: In her last week before transferring, a regional coordinator changes a country's designation from the ministry's Director-General to a desk officer she knows personally. The change is written to engagement history with her name and the previous value, but no human is notified. Her successor inherits the designation, and the next ministerial invitation is addressed to the wrong desk.
  - Suggested deciding role: executive-level owner of country engagement
- **C4** (minor) How will the reconfirmation evidence requirement in S3 be made to fail visibly? SC2 currently measures only the 30-day confirmation date, designation age over 12 months, and unassigned country status, so the exception report can read green while every reconfirmation is an unexamined click-through. Decide either to extend SC2 to require zero designations on the exception list for missing reconfirmation evidence by the 30-day mark, or to state explicitly that the evidence requirement is validated by periodic audit rather than by a Success Criterion.
  - Why it matters: A regional coordinator covering countries with no active mission sits down on the release anniversary and clicks 'confirm' on all twelve designations in one pass; each records nothing beyond a timestamp. SC2's 95% coverage and 'no designation older than 12 months' are both met and the monthly report is green, yet the next engagement reaches an unreachable former desk officer and nobody saw it coming.
  - Suggested deciding role: the product owner

## Key Tensions

- C1 — Critic: "S1 records the designation and its last-confirmed date but never defines what happens when the designated person's own contact record stops being valid — retired, moved to another ministry, marked inactive, merged, or newly restricted... The country then keeps pointing at someone who cannot be reached, carrying a recent 'confirmed' date that makes it look healthy." Proposer: "The scenario is real... S1 now states the validity rule explicitly: a designation must reference an active contact record, and invalidation by itself flags the designation to the S3 owner and puts the country on the exception list immediately rather than at the next annual cycle."
- C2 — Critic: "The threshold should move: either countries with no active mission are exempt from the annual clock, or a reconfirmation must carry evidence (a logged contact attempt or a note) rather than a timestamp." Proposer: "The other half — a 'dormant by design' state that takes a country off the annual clock — I reject: a dormant country is exactly where a stale entry point costs most, because a new engagement can start at any time and the first thing anyone does is use the designation."
- C3 — Critic: "Excluding any sign-off or second pair of eyes means one person can silently redirect a country's official entry point, and the only trace is history nobody is watching." Proposer: "An approval gate is not free insurance: it puts a second person between the coordinator and a counterpart change S3 requires them to act on within 10 working days, and the designation sits stale while sign-off is sought — the precise failure this feature exists to prevent."

## Trajectory

| Round | Disagreement Score | Change |
| --- | --- | --- |
| 1 | 4 | - |
| 2 | 1 | -3 |

## Confidence Gaps

_None._

## Run Stats

- Tokens: 28597 prompt, 30629 completion
- Cost: $0.0215
- Duration: 178.6 s
