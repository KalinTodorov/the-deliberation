# Automated contact ingestion from official government sources

| Decision Record | |
| --- | --- |
| **Feature request** | The system should reduce the amount of manual data entry. |
| **Outcome** | Agreed: 1 decision for a named owner |
| **Deliberation** | 5 Rounds between Proposer and Critic |
| **Scope** | 3 in · 2 out · 3 assumptions · 2 success criteria |

## 1. Executive summary

Automated ingestion now writes draft contact updates from official government sources — including structured notifications from named official mailboxes — for regional coordinators to review and publish, with records restricted to a project, team or executive level excluded from both the draft and the conflict-flag path. Departure and transfer retire the record, end mission affiliation and reassign ownership, with the host government HR feed authoritative over home ministry feeds. The Deliberation ended satisfied in Round 5 with no Blocking Challenge open. Operations must still decide who owns the 7-day suppression and 30-day archive windows (C7).

**Key decisions**

1. Records restricted to a specific project, team or executive level are excluded from automated ingestion and from conflict flagging, and are updated manually, so neither a draft nor a flag exposes them to the country coordinator (S1, S2, C1, C6).
2. On departure or transfer the record is always retired, mission affiliation ended and relationship ownership reassigned to the regional coordinator; only the manual confirmation step is conditional on the absence of an HR feed, and the host government HR feed is authoritative for posting changes with home ministry feeds advisory (S3, A3, C3, C10).
3. Structured notifications from named official government mailboxes or formats are in scope for ingestion, while unstructured mining of staff mailboxes and unofficial channels stays out (X1, C2).
4. A source raising more than 5 unresolved flags in a week is demoted to an Operations-owned watchlist, a coordinator's resolution suppresses conflicts for the resolved record and field for 7 days, and conflicts unresolved after 30 days are archived and surfaced in weekly reports (S2, C4, C7).
5. Success is measured as reduced total contact effort (typing plus review minutes) against an Operations-owned pre-deployment baseline, paired with a >90% drafts-published-without-correction target, and review is capped at 20 drafts per coordinator per day (SC1, A1, C5, C9).

## 2. Decisions required

### 2.1 C7 · Minor

**Decision needed.** Who owns the 7-day suppression window and the 30-day archive window, and who is accountable when a conflict archived at 30 days turns out to be a real ministry change? Options: assign both windows to Operations alongside the watchlist it already owns, or name a separate owner for archive review. Until you decide, no one is accountable for a real change discarded at archive (S2).

**Owner.** Operations (owner of source demotion, thresholds and the watchlist)

**Why it matters.** A coordinator rejects a bad HR-feed draft for a delegate's phone number on Monday. On Wednesday the same feed pushes a genuine correction to a different field — the delegate's new posting — and the suppression drops it. The coordinator sees nothing for the rest of the window, and if that source pushes nothing further the correction is never applied. Separately, the 30-day archive sweeps out three conflicts for a country in a quiet quarter, and the record stays quietly wrong against the authoritative source with no trace of the decision.

## 3. Agreed scope

### 3.1 In scope

- **S1** Ingest contact updates from authoritative government sources and write them to the CRM as draft updates for regional coordinators to review and publish, **except for records restricted to a specific project, team, or executive level, which must be updated manually**.  
  _Round 1; challenged by C1; revised in Round 2_
- **S2** Demote sources raising >5 unresolved flags in a week to a watchlist owned by Operations for manual review; suppress conflicts for the specific record and field resolved for 7 days, and archive conflicts unresolved after 30 days for surfacing in weekly reports.  
  _Round 1; challenged by C4; challenged by C6; challenged by C7; revised in Round 2; revised in Round 3; revised in Round 3; revised in Round 4; revised in Round 4; revised in Round 5; revised in Round 5_
- **S3** On departure or transfer, retire the record, end mission affiliation, and reassign relationship ownership to the regional coordinator. If no HR feed is available, the coordinator confirms the reassignment manually.  
  _Round 1; challenged by C3; challenged by C8; challenged by C10; revised in Round 2; revised in Round 3; revised in Round 3; revised in Round 4_

### 3.2 Out of scope

- **X1** Automatic discovery of contacts from email traffic or unofficial channels is out of scope. **Structured notifications from named official government mailboxes or formats (e.g., HR postings, official posting notices) are in scope for ingestion**.  
  _Round 1; challenged by C2; revised in Round 2_
- **X2** Integration with third-party social networks or external databases beyond official government sources is out of scope.  
  _Round 1_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | Regional coordinators have the authority and capacity to review and publish automated updates, with a cap of 20 drafts per day per coordinator. Operations owns the threshold and confirms capacity pre-deployment. | Revised after challenge |
| **A2** | Authoritative sources (government websites, diplomatic correspondence, HR systems) provide sufficiently accurate and timely data to reduce manual entry volume. | Accepted |
| **A3** | Host government HR feeds are authoritative for posting changes; home ministry feeds are advisory. | Accepted |

## 5. Success criteria

- **SC1** Automated ingestion reduces manual contact updates by at least 40% within 6 months of deployment, **measured as a reduction in total contact-related effort (typing + review minutes) against a pre-deployment baseline owned by Operations, with accuracy measured as the share of drafts published without correction (target: >90%)**.
- **SC2** Regional coordinators review and resolve 95% of conflict flags within 24 hours of assignment, measured weekly.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C6 against S2

> **Critic:** The Ledger's S2 is still only the watchlist sentence — the flagging rule and the restricted-records suppression the Proposer quotes are not in the Ledger, so nothing has landed… the delivery team will implement conflict flagging against default behaviour, i.e. flag every conflict including restricted records, which is exactly the C1 leak.
>
> **Proposer:** Flag any conflict between an automated update and existing CRM data for coordinator resolution, except for records restricted to a specific project, team, or executive level; suppress these conflicts and do not flag them.

**Outcome.** Resolved: the Proposer revised S2.

### C7 against S2

> **Critic:** neither the 7-day suppression window nor the 30-day archive window names an owner, and the Proposer's claim that ownership is 'previously defined' is not supported by the Ledger — A1 gives Operations the 20-draft cap, not these thresholds.
>
> **Proposer:** Demote sources raising >5 unresolved flags in a week to a watchlist owned by Operations for manual review; suppress conflicts for the specific record and field resolved for 7 days, and archive conflicts unresolved after 30 days for surfacing in weekly reports.

**Outcome.** Escalated: Operations (owner of source demotion, thresholds and the watchlist) decides.

### C3 against S3

> **Critic:** the home ministry feed publishes a promotion for a delegate in the same week the host government feed publishes her departure; S3 applies both without any precedence, so the same record gets a role-update draft and a retirement/ownership-reassignment draft…
>
> **Proposer:** Precedence is given to the host government HR feed for posting changes; home ministry HR feeds are advisory.

**Outcome.** Resolved: the Proposer revised S3, adding A3.

## 8. Notes for the delivery team

- The allowlist of what counts as a 'named' official mailbox and how spoofed senders are handled under X1 are build-time details to settle (X1).
- S3 carries no restriction carve-out of its own, so its text must be read together with S1's exclusion or a restricted record's ownership is handed to a regional coordinator (S3, S1).
- With an HR feed present, retirement and reassignment fire with no human confirmation at all, on a feed that A3 makes authoritative (S3, A3).
- The record-and-field suppression and the source-level same-week suppression need a precedence rule (S2).
- The pipeline must be able to recognise a restricted record before it raises a draft or a flag, or the carve-out silently fails on a fuzzy match (S1, S2).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 5 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 7 | - | 0.80 | 0.55 |
| 2 | 6 | -1 | 0.60 | 0.58 |
| 3 | 4 | -2 | 0.90 | 0.50 |
| 4 | 3 | -1 | 0.85 | 0.50 |
| 5 | 0 | -3 | 0.70 | 0.72 |

**Confidence gaps.** Proposer Confidence 0.80 contradicts 2 open Blocking Challenges.

## Appendix B. Run details

- Proposer: `mistralai/mistral-small-2603`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 96,840 prompt, 63,154 completion
- Cost: $0.0531
- Duration: 423.2 s
