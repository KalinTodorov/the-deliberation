# Access-scoped executive country activity overview

| Decision Record | |
| --- | --- |
| **Feature request** | Executives need a simple overview of how we are performing across all member countries. |
| **Outcome** | Agreed: 2 decisions for a named owner |
| **Deliberation** | 3 Rounds between Proposer and Critic |
| **Scope** | 5 in · 4 out · 4 assumptions · 4 success criteria |

## 1. Executive summary

The feature is a read-only Executive Overview page: one row per member country with five activity indicators from existing CRM records, filterable by region, sortable, with one-click drill-down to the country's record page. Access scoping shapes it: every figure counts only records the viewer could open, and no score, rank or system ordering is produced. The Deliberation ended satisfied in Round 3 with no Blocking Challenge open. Two disclosure questions remain with the system owner: aggregate counts over restricted records, and per-row partial marking.

**Key decisions**

1. Every row and every count aggregates only over records the viewer could open; a record they cannot open contributes zero to every figure, and countries with no visible records are excluded with the excluded count stated on the page (S3, SC2).
2. No composite score, rating, rank, tier or system-labelled cross-country ordering is computed or displayed; sorting and filtering are viewer actions on raw counts and any framing of the resulting order is the executive's own (X1, SC1).
3. The primary-contacts indicator counts only contact records the CRM already marks as current for that country, excluding former, inactive, departed and reassigned contacts, with no new status field or manual override (S5, SC4, X2).
4. Indicators are computed from live records, refreshed at least every 24 hours and shown with an as-of timestamp; because no cross-viewer aggregate may carry a restricted record, per-viewer aggregation from one shared record snapshot is the only compliant build (S4, SC3, S3).
5. The page reads existing records only: no new fields or manual ratings, no digests or PDF/CSV export, no outcome, financial or political indicators, and drill-down opens the country's existing record page rather than a new detail view (X2, X3, X4, S2).

## 2. Decisions required

### 2.1 C2 · Blocking

**Decision needed.** May executives ever see aggregate counts over records they cannot open: keep the rule that such records contribute zero to every figure, or widen it so counts aggregate over all records and are labelled as totals? Until you decide, the feature builds the zero-contribution rule (S3, SC2) and any widening is a separate decision.

**Owner.** The system owner (with the data protection officer)

**Why it matters.** A country's only engagements in the last 90 days are a restricted diplomatic exchange visible to one project team. An executive with no access to that project opens the overview and sees a non-zero engagement count for that country, inferring that confidential activity exists — or sees zero, contradicting the regional coordinator's own view of the same page.

### 2.2 C6 · Minor

**Decision needed.** May a row that is only partially visible to the viewer be marked as partial, or does the page-level statement stand alone? Marking a row discloses that restricted activity exists on that country; the interim rule is the page-level statement only, with no per-row flag (S3).

**Owner.** The system owner

**Why it matters.** An executive holds region-wide country access but no access to the 'Health Systems' project. Country A's row shows 2 engagements in the last 90 days and 1 active project; in fact 8 further engagements sit in project-restricted records she cannot open. Country B, fully visible to her, shows 6. She sorts by engagement count, reads A as the quieter and more neglected of the two, and nothing on the page tells her that A's figure is a subset of A's activity while B's is the whole of it.

## 3. Agreed scope

### 3.1 In scope

- **S1** A single read-only Executive Overview page: one row per member country, showing five indicators drawn from existing CRM records — active missions, active projects, engagements logged in the last 90 days, days since last recorded engagement, and primary contacts on record — filterable by region and sortable by any column, with no per-user configuration.  
  _Round 1; challenged by C3_
- **S2** Drill-down: one click on a country row opens that country's existing record page; the overview adds no new detail views of its own.  
  _Round 1_
- **S3** S3 Access-scoped figures: every row and every count on the overview aggregates only over records the viewer could open under their existing access rights; a record the viewer cannot open contributes zero to every figure, including the 90-day engagement count. A country with no records visible to the viewer is excluded from the figures and the page states how many countries were excluded, so a total is never silently incomplete. Counting records the viewer cannot open is not built by this feature; any such widening is a separate decision for the system owner and is out of scope here.  
  _Round 1; challenged by C2; challenged by C6; revised in Round 2_
- **S4** Freshness: the indicators are computed from live CRM records, refreshed at least once every 24 hours, and the page displays the as-of timestamp of the data it is showing.  
  _Round 1; challenged by C7_
- **S5** Primary-contacts counting rule: the 'primary contacts on record' indicator counts only contact records the CRM already marks as current for that country. Contacts the CRM marks as former, inactive or departed, and contacts whose country affiliation now sits on another country's record, are excluded from the count. No new status field and no manual override is added (X2 stands); keeping the existing status current is data maintenance outside this feature (A3).  
  _Round 2; answers C5_

### 3.2 Out of scope

- **X1** X1 No composite performance score, red/amber/green rating, index, rank number, tier, or system-labelled cross-country ranking/league table is computed or displayed; no row is presented by the system as better or worse than another. The overview reports counts and dates only. Sorting and filtering the table are viewer actions on those raw figures: the system attaches no label, rank or judgement to the resulting order, and any framing an executive puts on that order is the executive's own.  
  _Round 1; challenged by C1; revised in Round 2_
- **X2** No new fields and no manual performance ratings entered by coordinators or country representatives; the overview reads existing records only.  
  _Round 1_
- **X3** No scheduled email digests and no PDF or CSV export of the overview; it is a live page in the CRM.  
  _Round 1_
- **X4** No outcome, financial or political indicators (budget spend, project delivery milestones, election calendars, diplomatic incident tracking); the CRM does not hold them and adding them is a separate feature.  
  _Round 1_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | "Performance" in this request means activity volume and recency already recorded in the CRM (missions, projects, engagements, contacts), not outcomes or results. If executives mean outcome performance, this feature cannot deliver it and the request needs re-scoping. | Accepted |
| **A2** | Executive-level staff already hold, or will be granted by the system owner, read access to the country data behind the indicators. The feature grants no access and widens none; the system owner decides any widening, including whether executives may see aggregate counts over records they cannot open. | Accepted |
| **A3** | Existing mission, project, engagement and contact records carry dates and statuses reliable enough for counts to be meaningful; no data-cleaning or backfill programme is part of this feature. | Accepted |
| **A4** | Exactly one country record exists per member country, so one row per country gives a complete picture of the ~100 member countries. | Accepted |

## 5. Success criteria

- **SC1** With 100 member countries the overview renders in under 3 seconds, and an executive can sort it to identify the 10 countries with the longest gap since last recorded engagement in under 30 seconds, then reach any country's record in one click.
- **SC2** Access audit: given a sample of records restricted to a specific project or team, an executive-level viewer sees 0 restricted records on the overview and 0 restricted records counted in any figure, and the number of excluded countries is displayed.
- **SC3** Every view of the overview shows an as-of timestamp no older than 24 hours, verified against the underlying record timestamps for all 100 countries.
- **SC4** Contact-count audit: given a country with five contact records of which two are marked inactive or departed in the CRM, the overview shows a primary-contacts count of three, and no contact marked inactive or departed is counted in any figure on the page.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against X1

> **Critic:** X1 excludes any 'cross-country ranking/league table', but SC1 requires the executive to sort the page to identify the 10 countries with the longest gap since last recorded engagement — a sortable recency table *is* the worst-performers league table…
>
> **Proposer:** I accept the ambiguity, not the conclusion… The boundary itself stands — the system must not produce a performance ordering — so I sharpen X1 instead of dropping the sort SC1 requires.

**Outcome.** Resolved: the Proposer revised X1.

### C2 against S3

> **Critic:** S3 says every count is limited to records the viewer's access rights permit, but A2 openly leaves to the system owner whether executives may see aggregate counts over records they cannot open. Those are two different implementations of the same indicator…
>
> **Proposer:** The two readings cannot both stand, and the leak in the second one is real: a non-zero count over a record the viewer cannot open tells the executive that confidential activity exists… S3 now states one rule — counts aggregate only over records the viewer could open, everything else contributes zero…

**Outcome.** Escalated: the system owner (with the data protection officer) decides.

### C6 against S3

> **Critic:** a row where the viewer can open some of the country's records and not others shows a partial count with no indication at all. That is a silently incomplete total at row level…
>
> **Proposer:** Per-row 'partial' flagging is refused on purpose: telling the viewer that a specific row hides further records is itself a disclosure that restricted activity exists on that country…

**Outcome.** Escalated: the system owner decides.

## 8. Notes for the delivery team

- A4's assumption that exactly one country record exists per member country is carried by delivery and is not verified by any Success Criterion (A4).
- The page-header access-scope line ('each figure counts only records you can open; N countries excluded') is a delivery commitment not yet written into S3's wording (S3).
- Where the snapshot job writes, how it is cached and how a row is assembled are delivery details, provided no cross-viewer count carries a restricted record (S4, S3).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 3 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 7 | - | 0.72 | 0.55 |
| 2 | 2 | -5 | 0.62 | 0.70 |
| 3 | 0 | -2 | 0.78 | 0.82 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 49,719 prompt, 44,805 completion
- Cost: $0.0211
- Duration: 311.6 s
