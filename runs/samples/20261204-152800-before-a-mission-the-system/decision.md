# On-demand country briefing with offline PDF export

| Decision Record | |
| --- | --- |
| **Feature request** | Before a mission, the system should provide users with everything they need to know about the country. |
| **Outcome** | Agreed: no decision left open |
| **Deliberation** | 4 Rounds between Proposer and Critic |
| **Scope** | 5 in · 3 out · 2 assumptions · 1 success criteria |

## 1. Executive summary

Each country gets one on-demand briefing page assembled from existing CRM records — counterparts and their relationship owners, active missions, project affiliations and 12 months of engagement — exportable as a PDF limited to records the requesting user can open. Capturing or verifying counterpart data, scheduled delivery and external risk content stay out. The Deliberation ended satisfied in Round 4 with every Challenge resolved; no question was escalated. Two residuals sit with delivery and Operations: enforcing the access check during PDF assembly and tuning the 12-month default.

**Key decisions**

1. One on-demand briefing page per country is assembled from existing records — counterparts, relationship owners, active missions, project affiliations and 12 months of engagement — and never widens visibility beyond the viewer's existing access rights (S1, S2, A2).
2. Engagement history uses a single 12-month default owned by Operations rather than per-country or per-role configuration; older engagements remain visible in their source modules (S3, C1, C7).
3. A section with no records states its absence explicitly ("No active mission", "No engagement logged in the last 12 months") instead of rendering blank (S5, C6).
4. The PDF export contains only records the requesting user can open in the CRM; where the filter runs is delivery's choice (S4, C5).
5. Scheduled or automatic delivery, counterpart data capture or verification, and travel advisories or risk ratings are excluded (X1, X2, X3).

## 2. Decisions required

_None: the Deliberation settled every point it raised._

## 3. Agreed scope

### 3.1 In scope

- **S1** Provide one on-demand Country Briefing page per country, assembled from existing records: current counterparts, relationship owners, active missions and project affiliations. It never widens visibility beyond the viewer's existing access rights.  
  _Round 1; challenged by C4_
- **S2** Show each counterpart's ministry, role, relationship owner and date of last logged engagement, so a coordinator sees who owns which relationship before travel.  
  _Round 1_
- **S3** List the last 12 months of logged engagement for the country, newest first, with date, counterpart, engagement type and owner; Operations owns the 12-month default.  
  _Round 1; challenged by C1; challenged by C7_
- **S4** Export a briefing to a single PDF containing only records the requesting user can open in the CRM, for use offline during travel.  
  _Round 1; challenged by C5_
- **S5** Each briefing section with no records states so explicitly ("No active mission", "No engagement logged in the last 12 months") instead of rendering blank, so absence is never read as completeness.  
  _Round 4; answers C6_

### 3.2 Out of scope

- **X1** Automatic or scheduled briefing delivery: no pre-mission emails, calendar triggers or mission-linked generation. Users open the briefing themselves.  
  _Round 1_
- **X2** Capturing or verifying counterpart data: no new fields, no data-quality workflow, no external verification of ministry contacts.  
  _Round 1; challenged by C2_
- **X3** Travel advisories, security or political risk ratings and country context narrative — these are not CRM records and are not assembled here.  
  _Round 1_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | Counterpart, engagement and active-mission data already exist and are maintained per member country; this feature assembles existing records and does not collect new data. | Upheld after challenge |
| **A2** | Who may see confidential records is settled by the CRM's existing access model; any change to that is an executive-level policy decision, not part of this feature. | Accepted |

## 5. Success criteria

- **SC1** In a timed test, five regional coordinators each assemble a complete briefing for a country in under 3 minutes, and no tester sees a record they cannot open in its source module.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against S3

> **Critic:** The 12-month default for engagement history is arbitrary and may not match the needs of all users or countries.
>
> **Proposer:** The window cuts both ways: four quarterly policy reviews fit inside 12 months, and a dormant country shows a short list, not years of noise — the scenario argues for the fixed default. … Operations owns the one default; delivery applies it uniformly.

**Outcome.** Resolved: the Proposer's defence of S3 was accepted.

### C6 against A1

> **Critic:** The assumption that counterpart, engagement, and active-mission data already exist and are maintained per member country may not hold for all countries, particularly those with no active mission or dormant relationships.
>
> **Proposer:** A1 claims records exist, not that countries are active … The scenario's harm is blank sections reading as completeness, which I close with a new scope item rather than by excluding countries from S1 or adding dormant-status fields (X2).

**Outcome.** Resolved: the Proposer's defence of A1 was accepted, adding S5.

### C7 against S3

> **Critic:** The 12-month default for engagement history may not account for countries with seasonal or irregular engagement patterns, leading to misleading briefings.
>
> **Proposer:** S3's window is a default owned by Operations, and the scenario's harm is already covered twice: S2 shows each counterpart's date of last logged engagement … Per-country dynamic windows are scope creep; Operations can tune the default.

**Outcome.** Resolved: the Proposer's defence of S3 was accepted.

## 8. Notes for the delivery team

- S4 requires that the access model be rigorously enforced during PDF assembly, so a restricted record cannot pass into the exported file.
- S3's 12-month default should be confirmed against operational expectations for dormant countries, with any tuning done by Operations rather than as new scope.

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 4 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 6 | - | 0.72 | 0.72 |
| 2 | 0 | -6 | 0.72 | 0.90 |
| 3 | 3 | +3 | 0.90 | 0.75 |
| 4 | 0 | -3 | 0.72 | 0.90 |

**Confidence gaps.** Critic Confidence 0.75 contradicts 1 open Blocking Challenge(s).

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `mistralai/mistral-small-2603`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 41,722 prompt, 11,827 completion
- Cost: $0.0076
- Duration: 97.2 s
