# Deny-by-default access for confidential contact records

| Decision Record | |
| --- | --- |
| **Feature request** | Sensitive government information should only be visible to authorized people. |
| **Outcome** | Agreed: 1 decision for a named owner |
| **Deliberation** | 5 Rounds between Proposer and Critic |
| **Scope** | 7 in · 1 out · 0 assumptions · 3 success criteria |

## 1. Executive summary

Confidential contact records are deny-by-default: a record opens only for its relationship owner and the users that owner adds, for new and pre-existing records alike, with the regional coordinator clearing the backlog within 90 days. Every read and its metadata — counts, headers, digest payloads — passes one shared check across seven enumerated surfaces, and a surface without a passing test blocks release. The Deliberation ended satisfied in Round 5. Who may see a confidential record, and whom an owner may add, awaits the Operations Director and data-protection lead (C1).

**Key decisions**

1. A record marked confidential opens only for its relationship owner and the users that owner explicitly adds to its access list, until the Operations Director with the data-protection lead approves the viewer policy (S1, S2, SC1).
2. Every contact read and its metadata — counts, aggregates, list headers, notification and digest payloads — passes one shared access check across detail, list, search, report, export, notification and API paths, and an unregistered path returns no confidential records (S3, SC2).
3. Every contact record, new or pre-existing, starts confidential until the regional coordinator sets a level, and the coordinator clears the pre-existing backlog within 90 days of go-live (S5, C9).
4. A sensitivity review not completed within 10 business days of its trigger leaves the record at the most restrictive level and places it on the regional coordinator's overdue-review queue (S7).
5. A blocked user may request a time-boxed exception for that named record, granted or refused by the regional coordinator and written to the audit trail; wrongly hidden records are capped at one in a monthly sample of 20 and corrected within two business days (S6, SC3).

## 2. Decisions required

### 2.1 C1 · Blocking

**Decision needed.** Who may see a restricted or confidential record, and whom may a relationship owner add to its access list? The Operations Director, with the data-protection lead, must approve the viewer policy before enforcement goes live (S2); until then S1's interim default — relationship owner and access list only — applies. Decide whether that interim default becomes the permanent rule, or whether a wider role-based rule (for example, cleared roles per country) replaces it, and by what date.

**Owner.** Operations Director, with the data-protection lead

**Why it matters.** The day enforcement goes live, a mission delegate's counterpart record carries sensitivity 'confidential' but no rule yet names its viewers. The shared access-check falls back to existing project-scoped rights and the record opens for all twelve members of the project team, including a locally engaged contractor with no diplomatic clearance. The feature reports success and has leaked.

## 3. Agreed scope

### 3.1 In scope

- **S1** Until the viewer policy is approved, a record marked confidential opens only for its relationship owner and users that owner has explicitly added to the record's access list; the rest of the project team is denied.  
  _Round 2; answers C1_
- **S2** The Operations Director, with the data-protection lead, owns the viewer policy for confidential records and approves it before enforcement goes live; until then the interim default above applies.  
  _Round 2; answers C1_
- **S3** Every contact read and its metadata — counts, aggregates, list headers, notification and digest payloads — passes one shared access check; detail, list, search, report, export, notification and API paths are each registered, and an unregistered path returns no confidential records.  
  _Round 2; answers C2; challenged by C8; revised in Round 4_
- **S4** Notes and engagement history linked to a confidential contact inherit its sensitivity: a reader must pass both the project filter and the sensitivity check, and the stricter of the two decides.  
  _Round 2; answers C3_
- **S5** Every contact record, new or pre-existing, starts confidential — owner and access list only — until the regional coordinator sets a level; the coordinator owns levels, reviews them at counterpart departure or project change, and clears the pre-existing backlog within 90 days of go-live.  
  _Round 2; answers C4; challenged by C6; challenged by C9; revised in Round 4; revised in Round 5_
- **S6** A user blocked from a record may request access; the regional coordinator grants or refuses a time-boxed exception for that named record, and every grant is written to the audit trail.  
  _Round 2; answers C5_
- **S7** A sensitivity review not completed within 10 business days of its trigger leaves the record at the most restrictive level and places it on the regional coordinator's overdue-review queue.  
  _Round 4; answers C6_

### 3.2 Out of scope

- **X1** Automatic detection of counterpart lifecycle changes (election results, post-ministerial moves) from external sources; reclassification is triggered by the regional coordinator's manual review.  
  _Round 2; answers C4_

## 4. Assumptions

_None stated._

## 5. Success criteria

- **SC1** In acceptance testing, users who are neither the relationship owner nor on the access list open zero confidential records across every in-scope read surface.
- **SC2** Each in-scope read surface carries an automated test proving a confidential record is invisible to an unauthorized user; a surface without a passing test blocks release.
- **SC3** Monthly sample of 20 confidential records: no more than one is found wrongly hidden, and the regional coordinator corrects each within two business days.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1

> **Critic:** The Proposal deliberately excludes the rule of who may see restricted or confidential records and ships only enforcement, with no default posture. … Either state an interim default … or escalate the viewer rule to a named deciding role with a date — enforcement cannot be delivered meaningfully before one of those exists.
>
> **Proposer:** Shipping enforcement against an undefined predicate leaks on day one, so I withdraw the exclusion of the viewer rule and replace it with an interim deny-by-default posture, a named deciding role, and a measured test.

**Outcome.** Escalated: Operations Director, with the data-protection lead decides.

### C9 against S5

> **Critic:** S5 gives a starting level only to records created after the feature ships. The existing corpus across ~100 countries is never marked … those records stay visible to every project team member under the old project-scoped model.
>
> **Proposer:** S5's starting value only reached records created after go-live, so the existing corpus would have fallen straight through S1 into the old project-scoped model … I have widened S5's starting rule to the whole corpus and given the backlog a named owner and a dated deadline.

**Outcome.** Resolved: the Proposer revised S5.

### C6 against S5

> **Critic:** The claimed S5 revision is not in the Ledger: S5 still reads only who may set and change a level and when it is reviewed — no starting level, and no overdue-review item exists.
>
> **Proposer:** The scenario is real: an unclassified record never engages S1 and stays visible under the old project-scoped model … The starting value and the review trigger belong in S5's own wording, not in my message.

**Outcome.** Resolved: the Proposer revised S5, adding S7.

## 8. Notes for the delivery team

- Attachment and document surfaces are absent from S3's enumeration of registered read paths (S3).
- Access-list grants are unaudited and survive an owner handover (S1).
- X1's manual trigger depends on someone noticing the change, and what starts S7's 10-business-day clock is undefined; the level taxonomy is also undefined, since 'most restrictive level' has only one defined level (confidential) behind it (X1, S7).
- A pre-existing record with no relationship owner (departed staff, dormant country) has no fallback viewer under S5 and would be visible to nobody until triage (S5).
- S5's 90-day backlog deadline and S7's 10-business-day review clock disagree for backlog records, and SC3's monthly sample needs a start date after the backlog is cleared (S5, S7, SC3).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 5 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 7 | - | 0.70 | 0.55 |
| 2 | 3 | -4 | 0.60 | 0.60 |
| 3 | 2 | -1 | 0.72 | 0.55 |
| 4 | 2 | +0 | 0.70 | 0.60 |
| 5 | 0 | -2 | 0.78 | 0.72 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 80,155 prompt, 59,774 completion
- Cost: $0.0317
- Duration: 376.2 s
