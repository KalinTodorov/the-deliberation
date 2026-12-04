# Cold country flags, owner digests and coordinator silence

| Decision Record | |
| --- | --- |
| **Feature request** | The CRM should alert us when our relationship with a country goes cold. |
| **Outcome** | Agreed: 2 decisions for a named owner |
| **Deliberation** | 3 Rounds between Proposer and Critic |
| **Scope** | 4 in · 3 out · 2 assumptions · 2 success criteria |

## 1. Executive summary

A country with an active mission or open project and no CRM-logged engagement for 90 days is flagged cold, shown on one Operations dashboard, mailed weekly to its owner, and escalated to the regional coordinator after 30 days; coordinators can silence a flag with a reason and expiry of up to 90 days. Only CRM-logged activity counts; predictive scoring and external inference are excluded. It ended satisfied in Round 3 with no blocking Challenge open. Waiting on humans: the access-rights owner's ruling on derived figures, and Operations' false-flag tolerance.

**Key decisions**

1. A country can only flag cold if it has at least one active mission or open project, so countries that are dormant by design never appear on the dashboard or digest (S1, C1).
2. Cold is computed from all CRM-logged activity rather than only what the recipient can open, and the resulting question of whether a flag or a flag clearing reveals restricted activity goes to the CRM access-rights owner for both the dashboard and the digest (S3, SC2, C2).
3. Silence suppresses the digest and the 30-day escalation only: silenced countries stay on the Operations dashboard marked silenced with reason and expiry, capped at 90 days, and return to cold at expiry (S4, C5).
4. Engagement is attributed by the country recorded on the activity at log time, so a contact who moves country leaves their history with the old country and adds nothing to the new one (A2, C8).
5. Predictive risk scoring and inference from outside the CRM are excluded, and the flag is labelled 'no logged engagement in N days' so it never asserts the relationship itself is cold (X1, X2, C3).

## 2. Decisions required

### 2.1 C2 · Blocking

**Decision needed.** May a country-level cold flag, and a flag clearing, be derived from engagement records a recipient cannot open — and if so, under what visibility rule? The ruling must cover the S2 dashboard as well as the S3 digest, and the options are to compute from all logged activity with the derived state visible to all recipients, or to compute only from activity the recipient can open. Until the CRM access-rights owner (with the data protection officer) decides, SC2's record-level test does not cover the derived figures.

**Owner.** The CRM access-rights owner (with the data protection officer)

**Why it matters.** A country's only activity last quarter is a restricted executive-level record. The project manager who owns the relationship cannot open that record, but her weekly digest says the country was engaged four days ago — she now knows a restricted channel is active, and the following weeks' digests tell her when it goes quiet.

### 2.2 C7 · Minor

**Decision needed.** Does the head of Operations, as owner of the cold threshold, accept the duty of triaging false flags from the silence reasons on the dashboard, and what false-flag rate will Operations live with before the 90-day threshold is revisited? The options are to accept the duty with no measured accuracy target, or to name a review cadence and tolerance now; flag-quality reporting is recorded as out of scope (X3).

**Owner.** The head of Operations (owner of the cold threshold)

**Why it matters.** A coordinator silences flags for three countries every quarter for the same reason — work reported through ministry channels rather than the CRM. Nothing in the feature surfaces that pattern, so the threshold is never revisited and the digest keeps mailing the same wrong lines.

## 3. Agreed scope

### 3.1 In scope

- **S1** Flag a country as cold when it has at least one active mission or open project and no engagement activity has been logged against it or its contacts and projects for 90 days; Operations owns the threshold.  
  _Round 1; challenged by C1; challenged by C6; revised in Round 2_
- **S2** Show every cold country on one Operations dashboard with days since last engagement and its relationship owner, refreshed daily.  
  _Round 1_
- **S3** Email a weekly digest of their cold countries to each relationship owner, and notify the regional coordinator when a country stays cold 30 days after the flag.  
  _Round 1; challenged by C2_
- **S4** A regional coordinator can silence a cold flag with a reason and expiry of at most 90 days; silenced countries stay on the Operations dashboard marked silenced, are dropped from digests and escalation, and return to cold at expiry.  
  _Round 1; challenged by C5; revised in Round 2_

### 3.2 Out of scope

- **X1** Predictive risk scoring — ranking countries by likelihood of going cold, or forecasting future disengagement — is not built.  
  _Round 1_
- **X2** Inferring engagement from outside the CRM (email traffic, calendars, news, social) is not built; only activity already logged in the CRM counts.  
  _Round 1; challenged by C3_
- **X3** A periodic false-flag audit and threshold-tuning workflow — scheduled accuracy reviews, automatic re-baselining of the 90-day threshold, or flag-quality reporting — is not built; Operations, as owner of the threshold, reviews silence reasons on the dashboard.  
  _Round 3; answers C7_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | Every country has a named relationship owner in the CRM; where none is set, the regional coordinator is treated as the owner. | Upheld after challenge |
| **A2** | Engagement means activity records already logged in the CRM against a country or its contacts and projects; the feature adds no new data entry. | Upheld after challenge |

## 5. Success criteria

- **SC1** An Operations analyst lists every cold country and its owner from one dashboard in under 30 seconds, and the list is no more than 24 hours old.
- **SC2** An access test with a restricted project shows no digest recipient receives a country or engagement record they could not already open in the CRM.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C2 against S3

> **Critic:** The digest will be computed from all logged activity, including records the recipient cannot open, so 'days since last engagement' broadcasts the existence and timing of restricted project or executive engagement to a relationship owner with no access to it. SC2 tests records, not derived figures.
>
> **Proposer:** S3's digest lists only countries already flagged cold, and cold requires no logged activity of any kind for 90 days — so every 'days since last engagement' line reads 90 or more and says nothing about which channel was recently active. … whether a recipient may infer restricted activity from a flag clearing is a visibility decision for the CRM access-rights owner, not this feature.

**Outcome.** Escalated: the CRM access-rights owner (with the data protection officer) decides.

### C1 against S1

> **Critic:** A single flat 90-day threshold applied to all ~100 countries cannot tell a relationship going cold from one that is dormant by design: a country with no active mission has nothing to log, so it is permanently cold by construction.
>
> **Proposer:** The scenario is right: a country with nothing to log is cold by construction, and five false entries bury the real one. Excluding countries with no active mission and no open project removes exactly those five; the post-reshuffle country still has a mission, so it still flags.

**Outcome.** Resolved: the Proposer revised S1.

### C7

> **Critic:** No Success Criterion or Scope Item measures whether the cold flags are right, or names who triages them when they are wrong — the feature ships with no feedback loop on its own accuracy.
>
> **Proposer:** The pattern is already visible: S4 requires a reason and expiry on every silence, and silenced countries stay on the Operations dashboard, so three quarterly silences for the same reason sit in front of the threshold owner. A standing audit-and-retune workflow is a new capability, so I record it out of scope with Operations named as its owner rather than build it here.

**Outcome.** Escalated: the head of Operations (owner of the cold threshold) decides.

## 8. Notes for the delivery team

- A vacant regional coordinator post leaves unowned countries with no digest recipient and no one to silence them (A1, S3).
- Renewals of silence are uncapped and rely on Operations noticing them on the dashboard (S4).
- The later-of rule for the 90-day window — counting from the later of the mission or project start date and the last logged activity — exists only in the delivery reading, not in S1's wording, so it must be written into the acceptance criteria (S1).
- The country must be stored on the activity record at log time rather than derived live from the contact's current country, or historical activity re-attributes on a move and the attribution reading fails silently (A2).
- A new project opening on a long-cold country resets that country's clock (S1).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 3 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 7 | - | 0.70 | 0.50 |
| 2 | 3 | -4 | 0.60 | 0.62 |
| 3 | 0 | -3 | 0.70 | 0.78 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 56,793 prompt, 42,956 completion
- Cost: $0.0207
- Duration: 283.9 s
