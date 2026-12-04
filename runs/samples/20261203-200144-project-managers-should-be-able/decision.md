# Country engagement timeline before a new mission

| Decision Record | |
| --- | --- |
| **Feature request** | Project managers should be able to see the full history of engagement with a country before starting a new mission. |
| **Outcome** | Agreed: no decision left open |
| **Deliberation** | 3 Rounds between Proposer and Critic |
| **Scope** | 4 in · 2 out · 3 assumptions · 2 success criteria |

## 1. Executive summary

Project managers get a read-only country engagement timeline — missions, meetings, project affiliations and counterpart changes, newest first, each labelled with the name and role held at the time — one click from the new-mission screen. Access rules are untouched (X2): the view shows only the engagement the user may open, labels that coverage (S4), and says 'no engagement visible to you' (S3). All four Challenges closed satisfied in Round 3. Country-wide read goes to the access-rights owner and the coverage label's confidentiality to the data protection officer.

**Key decisions**

1. Project managers keep their current read rights: the timeline lists only records they may already open, and any country-wide read stays with the access-rights owner (X2, A3, SC2).
2. The view labels its own coverage — it states that it shows the engagement the requesting user may open and never presents itself as the country's complete history (S4, C1).
3. The empty state describes visibility, not existence: 'no engagement visible to you', never a claim that no engagement exists (S3, C2).
4. Each event renders under the counterpart name and role recorded at the event date, so mid-mission role changes are not rewritten (S1, C4).
5. The timeline sits in the mission creation flow as a one-click 'Country history' view, rendering in under 3 seconds for a country with 200 records (S2, SC1).

## 2. Decisions required

_None: the Deliberation settled every point it raised._

## 3. Agreed scope

### 3.1 In scope

- **S1** Provide a country engagement timeline for project managers covering the years held in the CRM — past missions, meetings, project affiliations and counterpart changes for one country, newest first, each event labelled with the counterpart name and role at the time.  
  _Round 1; challenged by C4; revised in Round 3_
- **S2** Surface that timeline in the mission creation flow: a 'Country history' view reachable in one click from the new-mission screen, before the mission is saved.  
  _Round 1_
- **S3** Show an explicit state when a country has no engagement the requesting user may open, worded as 'no engagement visible to you' and never as a claim that no engagement exists.  
  _Round 1; challenged by C2; revised in Round 3_
- **S4** Label the timeline with its coverage: it shows the engagement the requesting user may open, and says so, rather than presenting itself as the country's complete history.  
  _Round 3; answers C1_

### 3.2 Out of scope

- **X1** No capture, editing or backfilling of engagement records: the feature reads what the CRM already holds and adds no new engagement types or historical imports.  
  _Round 1_
- **X2** No new access rights or permission model: the feature neither widens project managers to country-wide visibility nor overrides existing restrictions; the access-rights owner decides any such change.  
  _Round 1; challenged by C1_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | Engagement history already exists as structured records in the CRM; no unstructured narrative archive has to be assembled for the timeline to be useful. | Upheld after challenge |
| **A2** | 'Before starting a new mission' is the CRM's mission creation flow, so the history attaches there rather than in offline briefing packs or email threads. | Accepted |
| **A3** | Project managers' current read rights may be project-scoped rather than country-scoped, so some will see a partial timeline; whether that changes is for the access-rights owner, not this feature. | Accepted |

## 5. Success criteria

- **SC1** A project manager reaches a country's engagement timeline in one click from the new-mission screen, and it renders in under 3 seconds for a country with 200 engagement records.
- **SC2** For 20 sampled countries, the timeline lists every engagement record the requesting user is entitled to open and no record they are not, checked against the access-rights audit.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against X2

> **Critic:** X2 excludes any change to project managers' read scope … If project managers stay project-scoped (A3), the feature delivers a subset of one country's history presented as that country's history — the exclusion defeats the stated purpose rather than protecting it.
>
> **Proposer:** On C1 I hold X2: access policy is not a feature decision … I take the Critic's second option instead — a new Scope Item makes partiality explicit and unmissable, with its own Success Criterion. … The scenario's harm — a subset presented as the country's history — is answered by the new coverage item, which makes the timeline state what it shows.

**Outcome.** Resolved: the Proposer's defence of X2 was accepted, adding S4.

### C2 against S3

> **Critic:** S3 claims the empty state lets a project manager 'tell an empty history from a history they cannot see', but SC2 restricts the timeline to records the user is entitled to open. The system therefore cannot distinguish 'no engagement' from 'no visible engagement' without either lying … or disclosing that restricted engagement exists.
>
> **Proposer:** The scenario is right that S3 as written forces a choice between lying and disclosing restricted engagement. S3 is rewritten to describe visibility, not existence.

**Outcome.** Resolved: the Proposer revised S3.

### C3 against A1

> **Critic:** Across ~100 countries, older relationships are often recorded only in mission reports, briefing packs and email, so the timeline will be near-empty for exactly the long-standing relationships a new mission most needs to understand.
>
> **Proposer:** A1 and X1 claim structured records as the source, not exhaustive coverage across 100 countries. The timeline is accurate about what the CRM holds, and X1 already excludes backfilling paper-era relationships as a separate decision.

**Outcome.** Resolved: the Proposer's defence of A1 was accepted.

## 8. Notes for the delivery team

- The build must decide whether the coverage label also renders when the empty state shows; the Critic recorded S3 and S4 as complementary, not duplicates (S3, S4).
- Whether acknowledging in the UI that further engagement may exist is itself acceptable is a confidentiality judgement for the data protection officer (S4).
- SC1's 200-record benchmark should be checked against the oldest countries whose history spans many years (SC1).
- The Critic flagged S2's placement of the view only inside the mission-creation flow as a point for the delivery team (S2).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 3 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 6 | - | 0.72 | 0.45 |
| 2 | 6 | +0 | 0.60 | 0.40 |
| 3 | 0 | -6 | 0.60 | 0.78 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 49,771 prompt, 34,000 completion
- Cost: $0.0171
- Duration: 193.4 s
