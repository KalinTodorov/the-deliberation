# Duplicate contact detection with steward-owned merge

| Decision Record | |
| --- | --- |
| **Feature request** | The CRM should identify and eliminate duplicate government contacts. |
| **Outcome** | Agreed: 1 decision for a named owner |
| **Deliberation** | 4 Rounds between Proposer and Critic |
| **Scope** | 6 in · 3 out · 3 assumptions · 4 success criteria |

## 1. Executive summary

The feature finds candidate duplicate person-contacts within a single country, routes them to an Operations data steward who merges, marks distinct, or defers, and merges without losing linked history, audited and reversible. The boundary that shapes it most: contact creation stays unguarded, so duplicates made after go-live are caught by nightly detection rather than prevented. The Deliberation ended satisfied in Round 4 with no Challenge open. One policy decision waits on the Operations lead and the data-protection owner: who may authorize a cross-restriction merge (C4).

**Key decisions**

1. A pair is proposed only when the normalized name matches and a corroborator holds — official email or phone at Tier 1 (fuzzy transliteration allowed), exact ministry at Tier 2 — and a pair whose emails and phones both differ is never proposed, so a common name plus a shared ministry no longer reaches the merge queue (S1, C1).
2. A same-country pair under different exact-normalized ministries that shares an official email or phone is diverted from the merge queue into a multi-role register with both records kept, so a two-ministry person is never labelled 'distinct' (S6, A1, C3).
3. A pair whose records fall under different restrictions is held in a separate cross-restriction queue visible only to a steward entitled to both, never shown to a partially-entitled reviewer and never merged while the ruling is pending (S5, C4).
4. A merge repoints all engagement history, project affiliations, mission-delegate links and relationship ownership to the survivor, retains the retired record as an alias, and is audited and reversible by Operations (S3, S4, X1).
5. The pilot passes only on 90% recall and 75% precision against 300 records per region sampled independently of the candidate list, and on an open backlog no larger at pilot end than at start, signed off by the Operations lead (SC1, SC4, C6).

## 2. Decisions required

### 2.1 C4 · Minor

**Decision needed.** Who may authorize a merge of a cross-restriction pair, and is the interim rule — a separate queue visible only to a steward entitled to both records, never shown to a partially-entitled reviewer, never merged while pending — acceptable until a pilot region's cross-restriction queue is worked? Until you rule, that queue cannot be worked in the pilot (S5).

**Owner.** The Operations lead together with the data-protection owner

**Why it matters.** A contact restricted to the executive office is duplicated by an unrestricted record a regional coordinator can see. Detection pairs them; the coordinator sees only one record, the steward is not yet authorised to act, and the duplicate keeps collecting engagement history while the ruling is pending — or, if the pair is surfaced to the coordinator, a restricted record is exposed.

## 3. Agreed scope

### 3.1 In scope

- **S1** Candidate detection within a country: the system compares person-contact records in the same country only; contacts in different countries are never paired. A pair is proposed only when the normalized full name matches AND at least one corroborator holds: Tier 1 (high confidence) — the official email or the official phone matches, with exact or fuzzy name matching (fuzzy tolerant of transliteration variants such as Mohamed/Muhammad); Tier 2 (review-required) — the ministry matches on an exact normalized name. A pair where both records carry differing official emails AND differing official phones is never proposed, whatever else matches. Candidates are ranked Tier 1 before Tier 2 and by number of corroborating fields, and the queue shows each candidate's tier and its corroborating fields so the steward works strong pairs first. Detection runs on demand and on a nightly schedule.  
  _Round 1; challenged by C1; revised in Round 2_
- **S2** Review queue owned by the Operations data steward: every candidate is resolved as merged, marked 'distinct' (persisted, so the pair is never proposed again), or deferred with a reason. Only the data steward role can merge; no other role can clear the queue.  
  _Round 1_
- **S3** Merge semantics: a merge produces one surviving contact record; all engagement history, project affiliations, mission-delegate links and relationship ownership attached to either source record are repointed to the survivor. No linked history is deleted or left orphaned, and the retired record is retained as an alias so existing references still resolve to the survivor.  
  _Round 1_
- **S4** Merge audit and reversal: every merge records the acting steward, timestamp, both source records, and the field values kept versus discarded. Operations can reverse a merge, restoring the retired record with its original links intact.  
  _Round 1_
- **S5** Access-rights guard: detection and merge apply the CRM's existing access rights unchanged — a reviewer is shown a candidate only where they are already entitled to see both records, and a merge never widens visibility of a restricted record. A candidate whose two records fall under different restrictions is held in a separate cross-restriction queue visible only to a steward already entitled to see both records; it is never shown to a partially-entitled reviewer, never suppressed, and never merged while the ruling is pending. Who may authorize a merge of such a pair is a policy decision for the Operations lead together with the data-protection owner; their ruling is required before a pilot region's cross-restriction queue is worked, and the feature implements the ruling without inventing one.  
  _Round 1; challenged by C4; revised in Round 2_
- **S6** Multi-role route: a same-country pair whose records sit under different ministries (exact normalized ministry names) but share an official email or official phone is never placed in the merge queue; it is routed to a separate multi-role register. The data steward records the pair there as a known multi-role relationship and keeps both records, so the high-confidence merge list contains no legitimate two-ministry person and the steward's 'distinct' label is never used to describe a same-person pair. The multi-role marking persists and is re-evaluated when either record's name, ministry, official email or official phone changes; where the steward corrects a stale ministry on a contact record, the next detection run re-classifies the pair through normal detection.  
  _Round 3; answers C3_

### 3.2 Out of scope

- **X1** Unsupervised merging and hard deletion: the feature never merges without a steward's explicit decision and never purges a retired record or its history. Elimination means merge-and-retire, not delete.  
  _Round 1_
- **X2** Matching against external directories or third-party data, and enrichment of contact records from outside the CRM. Detection uses only fields already stored on the CRM's own contact records.  
  _Round 1_
- **X3** Duplicate prevention in the contact-creation flow: no entry-time blocking or warning when a user creates a new contact. This request covers existing duplicates; changing the creation flow for every user is a separate feature.  
  _Round 1; challenged by C2_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | A duplicate means one individual government counterpart represented twice within the same country. The same person legitimately holding roles at two ministries, or recorded for two countries, is not a duplicate. A 'distinct' or 'multi-role' marking is persisted but is re-evaluated when either record's name, ministry, official email or official phone changes. | Revised after challenge |
| **A2** | Contact records carry structured name, ministry, country, official email and official phone fields populated well enough for name-plus-corroborating-field matching to be useful; free-text notes are not needed for detection. | Accepted |
| **A3** | Operations owns contact data quality and will staff the review queue, and a role already exists in the CRM today that is permitted to edit or merge contact records. | Accepted |

## 5. Success criteria

- **SC1** In a pilot across three regions, measured against a random sample of 300 contact records per region drawn by Operations independently of the candidate list and manually reviewed for duplicates: detection surfaces at least 90% of the duplicate pairs found in that sample (recall), at least 75% of surfaced candidates are confirmed duplicates (precision, measured on the full candidate list), and no pair marked distinct or multi-role is re-proposed across two consecutive detection runs unless one of its matching fields changed. The Operations lead signs off the recall and precision figures.
- **SC2** A merge loses no data: counts of engagement history, project affiliations and mission-delegate links attached to the merged pair before the merge equal those reachable from the survivor after it, with zero orphaned links, and a reversal restores the retired record with its links intact.
- **SC3** A data steward resolves a candidate in under 2 minutes median, measured on the pilot region's queue.
- **SC4** In the pilot regions, the open merge-candidate backlog at the end of the pilot period is no larger than at its start: inflow measured from detection-run counts, resolutions from the queue, reported and signed off by the Operations lead. A backlog that grows across the pilot fails the pilot regardless of recall, precision or resolution time.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against S1

> **Critic:** The rule weights ministry identically to official email or phone and requires only one corroborator, so a common name plus a shared ministry is enough to propose a merge, and contradicting evidence (different email AND different phone) cannot veto it. The same exact-normalized-name requirement never pairs transliterated variants…
>
> **Proposer:** The scenario is real under S1 as written: a shared common name plus a shared ministry is enough to propose the director/driver pair, and nothing lets differing email and phone veto it, while exact-name matching never pairs Mohamed with Muhammad.

**Outcome.** Resolved: the Proposer revised S1.

### C4 against S5

> **Critic:** S5 defers the cross-restriction merge rule to the Operations lead and the data-protection owner but says nothing about what the feature does until that ruling exists, so the delivery team must guess whether such candidates are suppressed, queued, or shown to a partially-entitled reviewer.
>
> **Proposer:** The scenario's two failure modes — a restricted record exposed to a partially-entitled reviewer, or the duplicate silently collecting history while the ruling is pending — are both real because S5 states no interim behaviour.

**Outcome.** Escalated: the Operations lead together with the data-protection owner decides.

### C7 against A1

> **Critic:** A1's revised wording still carries the operative rule that a 'distinct' or 'multi-role' marking is persisted and re-evaluated when name, ministry, email or phone changes — the same rule S6 now owns verbatim… Three wordings of one trigger will stand in the Decision Document…
>
> **Proposer:** A1 is the definitional item and the sole owner of the re-evaluation trigger, and A1's field list is name, ministry, official email and official phone. S6's sentence and SC1's parenthetical are references to that trigger, not separate rules competing with it.

**Outcome.** Resolved: the Proposer's defence of A1 was accepted.

## 8. Notes for the delivery team

- Chained merges (A→B, then B→C) and whether an alias-of-an-alias resolves and reverses correctly are not covered by the merge and reversal semantics (S3, S4).
- A record with no email on file slips past the contradicting-evidence veto into Tier 2 (S1).
- A same-country record left stale by a ministry change — differing ministry, differing email and phone — is never surfaced at all (S1).
- S6 routes on exact normalized ministry names, so the same person recorded as 'Ministry of Health' and 'MoH' lands in the multi-role register under a label that is not true; the only exit is the steward correcting the ministry and re-running detection (S6).
- The statement that A1 owns the re-evaluation trigger currently lives only in the debate exchange; the Decision Document should record A1 as owner and read SC1's 'matching fields' as A1's list, or a future reader may take SC1's phrasing (which excludes ministry) as operative (A1, SC1).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 4 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 6 | - | 0.72 | 0.55 |
| 2 | 2 | -4 | 0.62 | 0.72 |
| 3 | 1 | -1 | 0.70 | 0.78 |
| 4 | 0 | -1 | 0.85 | 0.85 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 68,669 prompt, 53,161 completion
- Cost: $0.0305
- Duration: 282.3 s
