# Decision Document

**Feature Request:** The CRM should alert us when our relationship with a country goes cold.

- Termination Reason: satisfied — The Critic signalled satisfaction in Round 2 with no Blocking Challenge open; there was no Challenge left open.
- Rounds: 2

## Summary

The Deliberation settled a country-level cold-relationship status computed once per day from CRM-logged engagement records — "cooling" at 60 days with no logged engagement, "cold" at 90 — with both thresholds set by the Operations lead and changeable without a code release, shown on the country record to anyone who can already open it, and pushed as a weekly digest to the accountable regional coordinator, coldest first, with a 30-day "outreach planned" acknowledgement. Two blocking objections were answered by revision: S1 gained a per-country "dormant by design" marker owned by the Operations lead, with marked countries excluded from the cold calculation and listed in their own digest section beside S5's "no relationship recorded" section, after the Critic showed permanently dormant countries burying a real lapse; and A3 was rewritten to compute status, last-engagement date and trailing-12-month count per recipient from only the records that recipient can already open, conceding the accepted cost that a country active only inside restricted records reads as cold to that coordinator. Excluded throughout: automatic outreach drafting or sending and any external notification (X1), predictive or ML scoring (X2), inferring engagement from email, calendar or meeting traffic (X3), and any change to access rights or revelation of records a user cannot open (X4). The Deliberation ended satisfied in Round 2 with no Blocking Challenge open, but all three Challenges were escalated rather than closed: the dormant-marker rule and the vacant/shared-ownership recipient rule go to the Operations lead, and the per-recipient confidentiality rule and its cost go to the data protection officer. The Critic also left two residuals for the delivery team, not Challenges: S1 says status is computed "for every country once per day" while A3 says per user, so the team must decide whether the daily job computes per recipient and caches it; and S3 addresses the digest to the coordinator "for each country they own", so the team must define whether ownership implies access or a restricted country is skipped and the omission recorded.

## Scope

### In scope

- **S1** Compute a cold-relationship status for every country once per day from CRM-logged engagement records: "cooling" when no engagement with a government counterpart has been logged for 60 days, "cold" at 90 days. Both thresholds are set by the Operations lead and changeable without a code release, taking effect on the next daily refresh. The Operations lead also owns a per-country "dormant by design" marker and the rule for applying it; countries so marked are excluded from the cold calculation and listed in their own section of the weekly digest, beside S5's "no relationship recorded" section, so the cold list stays short and credible. _(proposed in Round 1; challenged by C1 in Round 1; revised in Round 2)_
- **S2** Show the status on the country record to any user who can already open that record: current status (cooling/cold), date of last logged engagement, and count of engagements in the trailing 12 months. _(proposed in Round 1)_
- **S3** Send a weekly digest to the accountable regional coordinator for each country they own, listing that country's status, last-engagement date and days since last engagement, ordered coldest first. Delivered in-CRM and to the coordinator's internal email address only. _(proposed in Round 1)_
- **S4** Let the digest recipient acknowledge a country with "outreach planned" plus an optional note; the country is suppressed from digests for 30 days, then re-alerts if still cold. Acknowledgement records the user and timestamp and stays on the country record. _(proposed in Round 1)_
- **S5** Countries with no counterpart or engagement record ever logged are excluded from the cold calculation and shown in a separate "no relationship recorded" section of the digest, so the coordinator can distinguish a cold relationship from a missing one. _(proposed in Round 1)_

### Out of scope

- **X1** Automatic drafting or sending of outreach to counterparts, and any notification to anyone outside the organisation. _(proposed in Round 1)_
- **X2** Predictive or machine-learned relationship-health scoring (sentiment, likelihood of lapse, risk ranking). Status is a recency rule over logged engagement dates only. _(proposed in Round 1)_
- **X3** Inferring engagement from email, calendar or meeting traffic, or any source outside engagement records already logged in the CRM. _(proposed in Round 1)_
- **X4** Changing access rights, and revealing to a user the existence of countries or engagement records they cannot already open. Cold alerts are country-level only; project-level and contact-level relationship health is not covered. _(proposed in Round 1)_

## Assumptions

- **A1** Engagement with a country's counterparts is already logged as dated engagement records in the CRM, so the feature reads existing data rather than requiring new logging discipline. If logging is sparse, recency will produce false cold alerts. (accepted)
- **A2** Each country has one accountable regional coordinator who receives its alerts. Countries with shared ownership, or with a vacant coordinator post, need a recipient rule that the Operations lead decides; this feature does not invent one. (escalated)
- **A3** Status, last-engagement date and trailing-12-month count are computed, for each user, only from the engagement records that user can already open — the word "engagement records" in S1 and S2 means that visible set, so an alert never reveals that restricted engagement exists or when it happened. Consequence accepted: a country whose only recent engagement sits in records the recipient cannot open reads as cold to that recipient, and the acknowledgement note in S4 is where she records what she knows. Whether any country-level figure derived from restricted records may ever be shown is a decision for the data protection officer; this feature does not build it. No new confidentiality policy is otherwise required. (escalated)

## Success Criteria

- **SC1** In acceptance testing, a regional coordinator identifies every cold country they own and its last-engagement date within 10 seconds of opening the weekly digest.
- **SC2** Zero alert content in acceptance testing references a country or engagement record the recipient cannot already open — 0 leaks across the test accounts, including accounts with project-restricted access.
- **SC3** When the Operations lead changes a threshold, the next daily refresh reflects it within 24 hours with no code release.

## Rejected

_None._

## Open Questions

- **C1** (blocking) Operations lead: which countries qualify as "dormant by design", who may set and clear the marker, and how a country that reactivates leaves the dormant section? Until that rule is published no country is marked, the marker is unused, and the digest stays noisy — the exact problem the marker was added to fix.
  - Why it matters: A regional coordinator covers twelve countries; three have no active mission this year and are healthy by design. Every Monday her digest lists those three at the top, coldest first, with 700+ days since last engagement. By week six she skims the digest, and the fourth country — a real mission whose counterpart stopped responding — is read as one more false alarm. S4's 30-day acknowledgement only buys silence until the next re-alert.
  - Suggested deciding role: Operations lead
- **C2** (blocking) Data protection officer: do you confirm the per-recipient computation rule in A3 — status, last-engagement date and trailing-12-month count derived only from records the recipient can already open — and its accepted cost, that a country active only inside records the coordinator cannot open reads as cold to her and prompts outreach on a relationship already being worked? And may any country-level figure derived from restricted records ever be shown? The feature does not build that until you decide.
  - Why it matters: A project team logs a restricted engagement with Country Y's ministry on Monday; the regional coordinator who owns Country Y's record cannot open that project's records. Her Friday digest says "last engagement 3 days ago" — she now knows restricted activity happened, and can time it. In the mirror case she sees "cold, 95 days" while restricted engagement is ongoing, and escalates a relationship that is in fact active, exposing her ignorance of the other team's work.
  - Suggested deciding role: data protection officer
- **C3** (minor) Operations lead: who is the fallback recipient for a country whose regional coordinator post is vacant, and who decides the shared-ownership case? With no fallback, such a country produces no digest at all and the omission surfaces only in existing ownership data — the cold calculation will not flag it and the dormant marker cannot stand in for it.
  - Why it matters: Country Z's regional coordinator leaves in March and the post is vacant for four months. Country Z goes cold in April. No digest is generated for it, no one is told, and the first anyone learns of it is at the next quarterly review — the feature's entire purpose fails silently for exactly the countries most likely to drift.
  - Suggested deciding role: Operations lead

## Key Tensions

- Critic: "A relationship that is dormant by design — no active mission this year, last logged engagement two years ago, and that is the correct state — is therefore permanently 'cold'. The boundary I doubt is that one threshold fits ~100 countries." Proposer: "What I reject is the per-country threshold half of the resolution: 60/90 as editable per-country values means ~100 (and growing) configurable numbers with no single answer to 'why is this country cold'... A boolean marker per country is the cheaper fix and preserves one threshold rule."
- Critic: "Her Friday digest says 'last engagement 3 days ago' — she now knows restricted activity happened, and can time it." Proposer: "'last engagement 3 days ago' computed over a record the coordinator cannot open is not an aggregate, it is a disclosure — she learns that restricted activity happened and can time it. A3 asserted the opposite, and that assertion was wrong."
- Critic: "Country Z goes cold in April. No digest is generated for it, no one is told, and the first anyone learns of it is at the next quarterly review — the feature's entire purpose fails silently for exactly the countries most likely to drift." Proposer: "Your scenario is an ownership failure — no one is accountable for Country Z — not a failure of the cold calculation, and inventing a fallback recipient here would pre-empt the very decision I am required to leave with that role."

## Trajectory

| Round | Disagreement Score | Change |
| --- | --- | --- |
| 1 | 5 | - |
| 2 | 0 | -5 |

## Confidence Gaps

_None._

## Run Stats

- Tokens: 31981 prompt, 21326 completion
- Cost: $0.0109
- Duration: 138.5 s
