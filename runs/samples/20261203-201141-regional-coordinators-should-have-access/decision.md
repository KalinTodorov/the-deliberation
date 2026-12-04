# Consolidated country view scoped to managed-country list

| Decision Record | |
| --- | --- |
| **Feature request** | Regional coordinators should have access to all relevant information about the countries they manage. |
| **Outcome** | Agreed: 2 decisions for a named owner |
| **Deliberation** | 3 Rounds between Proposer and Critic |
| **Scope** | 3 in · 3 out · 2 assumptions · 3 success criteria |

## 1. Executive summary

Coordinators get one read-only country view per managed country, scoped to Operations' explicit list and limited to records they already have rights to see; the view groups records by owning project with no cross-project joins, and nothing reveals omitted records. The boundary that shapes it most is that access is never granted: the Data Owner rules on whether the union across projects may be shown. The Deliberation ended satisfied in Round 3; that ruling and the regional director's decision on several-coordinator countries remain open.

**Key decisions**

1. The country view groups records by owning project with no cross-project joins until the Data Owner rules on whether a coordinator may see the union across projects (S2, C1).
2. Operations' managed-country list overrides recorded coordinators: a coordinator absent from the list loses the country immediately, additions take up to 24 hours, and Operations clears the stale record within 5 working days (S1, A1, C7).
3. Records the coordinator may not see are omitted entirely, and a dedicated criterion tests that no count, empty state, search suggestion, facet or sort order reveals them, for every restricted record type (S3, SC3, C5).
4. Automated alerts and notifications stay out of scope; a counterpart change appears only when the coordinator opens that country's view (X3, C2).
5. Acceptance is an access audit across all ~100 countries, dormant ones included, plus a five-coordinator usability test on three fixed sample records at four clicks and under 30 seconds each (SC1, SC2, C4, C8).

## 2. Decisions required

### 2.1 C1 · Blocking

**Decision needed.** May a coordinator see the union of records across project teams in one country view, or must the view stay scoped per owning project? Until the Data Owner rules, the view ships with no cross-project joins (S2); if the union is refused, SC1's "no record she is permitted to see is missing" must be reworded to the approved scope.

**Owner.** The Data Owner

**Why it matters.** A coordinator covers Country X. Two project teams run separate, sensitive workstreams with the same ministry directorate. Each team's engagement notes are visible to her individually under her country-level rights. In the consolidated view the two workstreams sit side by side under one contact, revealing that both teams are engaging the same directorate — a link neither team discloses outside its own project.

### 2.2 C3 · Minor

**Decision needed.** When a country has several recorded coordinators, who loses visibility: does every recorded coordinator keep seeing the country with the exception flagged to Operations, or does the regional director reassign visibility to one of them — and what does the view show for a country with no coordinator until that call is made?

**Owner.** The regional director

**Why it matters.** In one country a coordinator covers the regional programme and another covers a bilateral mission; both are recorded as regional coordinator. Operations cannot 'resolve' this without telling one of them she can no longer see a country she reports on, and nothing in the Proposal says who makes that call or what the view shows until they do.

## 3. Agreed scope

### 3.1 In scope

- **S1** Operations maintains an explicit list of managed countries per regional coordinator; the coordinator's country view is scoped to exactly that list; additions apply within 24 hours and removals take effect immediately.  
  _Round 1; challenged by C7; revised in Round 3_
- **S2** A consolidated, read-only country view per managed country lists the records the coordinator is already permitted to see, grouped by owning project with no cross-project joins; the Data Owner decides whether the union across projects may be shown.  
  _Round 1; challenged by C1; revised in Round 2_
- **S3** Records the coordinator is not permitted to see are omitted from the view entirely; nothing in the view reveals their existence, count or content.  
  _Round 1_

### 3.2 Out of scope

- **X1** Changing the CRM's access model or granting coordinators rights they do not already hold; the Data Owner decides who may see confidential records.  
  _Round 1_
- **X2** Bulk export or download of country data, and offline country dossiers.  
  _Round 1_
- **X3** Automated alerts or notifications about changes in managed countries, such as counterpart changes or new engagements.  
  _Round 1; challenged by C2_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | S1's list wins over recorded coordinators: a coordinator absent from the list loses the country immediately and Operations clears the stale record within 5 working days; the regional director decides any reassignment of visibility. | Escalated to a decision owner |
| **A2** | "Relevant information" means the records the CRM already holds for that country — no external sources, no derived analytics or scoring. | Accepted |

## 5. Success criteria

- **SC1** Access audit across all ~100 countries, dormant countries included: 100% of records in a coordinator's country view fall within their existing rights, and no record she is permitted to see is missing.
- **SC2** In a usability test with five coordinators, on a country with nine or more project groups, three fixed sample records — contact, engagement, mission — are each reached in four clicks or fewer and under 30 seconds.
- **SC3** With at least one restricted record present for a managed country, no count, empty state, search suggestion, facet or sort order reveals an omitted record; tested for every restricted record type.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against S2

> **Critic:** S2 merges into one view every record the coordinator is individually permitted to see, including records owned by different project teams. Individually permitted records become a new aggregate: the coordinator can infer relationships between teams that no single record discloses. S3 only covers records she may not see; it says nothing about inference from records she may.
>
> **Proposer:** The scenario exposes a decision S2 left open: whether a coordinator may see the union of records across project teams is a visibility policy question, so I name the Data Owner rather than rule on it. The revision keeps the view inside existing rights and forbids cross-project joins until that call is made.

**Outcome.** Escalated: the Data Owner decides.

### C3 against A1

> **Critic:** A1 assumes exactly one regional coordinator per country and pushes the none-or-several case to Operations. But resolving a several-coordinator country means deciding which coordinator loses sight of a country she is accountable for — a visibility decision, not a data-cleanup task — and the assumption leaves no behaviour for the country that stays unassigned.
>
> **Proposer:** The scenario shows A1 handed a visibility decision to Operations with no rule and no behaviour for the unassigned country. The revision keeps everyone's existing sight — nobody loses a country by default — flags the exception to Operations, and names the regional director as the one who decides any reassignment.

**Outcome.** Escalated: the regional director decides.

### C2 against X3

> **Critic:** X3 excludes all notifications, but S2 includes counterpart changes as view content. A per-country view only informs a coordinator who already suspects something changed; the request is about knowing what is relevant in the countries she manages, and a counterpart change is the one item that invalidates everything else in the view.
>
> **Proposer:** X3 stands: the request is access to information, not alerting, and a digest needs its own delivery, dedupe and triage ownership — a separate feature. The counterpart change is recorded by the relationship owner (project lead or country representative), who already tells affected colleagues; the view shows the change the moment she opens the country, which is what a country view is for.

**Outcome.** Resolved: the Proposer's defence of X3 was accepted.

## 8. Notes for the delivery team

- S1 does not say what event starts the 24-hour reassignment clock; delivery should fix one reading (S1).
- What S2 shows before the Data Owner rules is buildable as the no-cross-project-join default, but the group set it displays should be confirmed with that ruling (S2).
- If the Data Owner rules that the union across projects may not be shown, SC1's "no record she is permitted to see is missing" becomes unpassable on a legitimate configuration and must be reworded to the approved scope (SC1, S2).
- A mistaken immediate removal now blinds a coordinator with no grace period, so Operations needs a re-add path it can use inside the 24-hour addition window (S1).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 3 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 6 | - | 0.70 | 0.55 |
| 2 | 3 | -3 | 0.70 | 0.70 |
| 3 | 0 | -3 | 0.78 | 0.80 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 36,918 prompt, 30,999 completion
- Cost: $0.0125
- Duration: 213.1 s
