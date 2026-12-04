# Primary contact per country with verification clock

| Decision Record | |
| --- | --- |
| **Feature request** | We need a better way to track who is the right person to contact in each country. |
| **Outcome** | Agreed: 1 decision for a named owner |
| **Deliberation** | 3 Rounds between Proposer and Critic |
| **Scope** | 4 in · 2 out · 2 assumptions · 3 success criteria |

## 1. Executive summary

Each country records one primary contact — the first point of contact for country-level engagement, not project work — with a last-verified date, owned by the regional coordinator. A contact unverified for 90 days is marked stale, but only countries with an active mission or project enter the review queue, and a viewer not entitled to open the contact record sees a 'restricted — request access' marker instead of the name. The Deliberation ended satisfied in Round 3; whether a restricted contact record may be designated at all is left to the contact-record data owner (Operations).

**Key decisions**

1. The country record shows a primary contact's name and post only to viewers entitled to open that contact record; others see a 'restricted — request access' marker, and Operations decides whether a restricted record may be designated (S2, C1, X2).
2. The 90-day stale clock does not queue countries with no active mission or project; dormancy is read from existing mission data rather than a new flag (S3, C2, SC2).
3. Reassignment is flagged by a CRM-recorded edit — the contact record set inactive, or its role, ministry or post changed — and the clock starts from that edit, with the stale queue the only backstop for unreported departures (S4, SC3, C4).
4. The designation is labelled the country-level first point of contact, not project work, so one contact per country does not have to serve project teams' separate counterparts (S1, C5).
5. Automatic discovery or enrichment of contacts from email, the web or third-party sources stays out of scope; the CRM records what people enter (X1).

## 2. Decisions required

### 2.1 C1 · Blocking

**Decision needed.** May a restricted contact record be designated as a country's primary contact at all — and if so, what should the country record render for a viewer not entitled to open it: a 'restricted — request access' marker only, or also an indication that a request can be routed somewhere? Until the contact-record data owner (Operations) decides, delivery ships the marker without a request workflow.

**Owner.** The contact-record data owner (Operations)

**Why it matters.** In Country X the only authoritative counterpart is a minister's office liaison whose contact record is restricted to executive staff and a single project team. The regional coordinator designates her primary; S2 then shows her name, post and last-verified date to every project manager and operations user who can see Country X, including the staff the restriction was written to exclude. And if the coordinator herself cannot open that restricted record, she cannot verify or reassign the designation, so it rots while appearing healthy.

## 3. Agreed scope

### 3.1 In scope

- **S1** Record exactly one primary contact per country — the first point of contact for country-level engagement, not project work — with the date it was last verified; the regional coordinator owns the designation.  
  _Round 1; challenged by C5; revised in Round 2_
- **S2** The country record shows the primary contact's name and post only to viewers entitled to open that contact record; others see a 'restricted — request access' marker instead. The contact-record data owner (Operations) decides whether a restricted record may be designated.  
  _Round 1; challenged by C1; revised in Round 2_
- **S3** Mark a primary contact stale after 90 days without verification, but queue it for review only when the country has an active mission or project; countries with no active engagement are not queued. Dormancy is read from existing mission data.  
  _Round 1; challenged by C2; revised in Round 2_
- **S4** Flag a designation for reassignment when its contact record is set inactive or its role, ministry or post is edited; the regional coordinator reassigns within 5 working days of that edit. Unreported departures surface only via the stale queue.  
  _Round 1; challenged by C4; revised in Round 2_

### 3.2 Out of scope

- **X1** Automatic discovery or enrichment of contacts from email traffic, the web or third-party data sources; the CRM records what people enter.  
  _Round 1_
- **X2** Any change to who may see confidential contact records: the data owner decides that policy, and this feature inherits existing access rights.  
  _Round 1; challenged by C3_

## 4. Assumptions

| ID | Assumption | Status |
| --- | --- | --- |
| **A1** | Each country has one person who is the right first point of contact; where two counterparts are equally authoritative, the regional coordinator decides which is primary. | Accepted |
| **A2** | Regional coordinators already own country-level relationship data in the CRM, so giving them the verification duty needs no new permissions. | Accepted |

## 5. Success criteria

- **SC1** A user entitled to open a country's contact record finds its current primary contact and last-verified date in under 10 seconds from the country record; a user not entitled sees the 'restricted — request access' marker instead.
- **SC2** No primary contact in a country with an active mission or project stays unverified past 90 days without appearing in the regional coordinator's review queue.
- **SC3** A designation flagged for reassignment is reassigned by the regional coordinator within 5 working days of the triggering contact-record edit in at least 90% of cases in the first quarter after launch.

## 6. Rejected during the Deliberation

_Nothing was withdrawn._

## 7. Key tensions and how they ended

### C1 against S2

> **Critic:** Showing the primary contact and its last-verified date to every user who can already see the country silently republishes a restricted contact record at country level; the country record's audience is much wider than the contact record's.
>
> **Proposer:** The scenario is real: S2 as written shows a restricted record's name and post to every country viewer. The revision renders only what the viewer can already open on the contact record, and hands the restricted-designation question to the named data owner instead of leaving it to display code.

**Outcome.** Escalated: the contact-record data owner (Operations) decides.

### C2 against S3

> **Critic:** A flat 90-day stale clock across ~100 countries treats dormant relationships as a problem to be alerted about; the threshold must move or be scoped, not applied uniformly.
>
> **Proposer:** The scenario shows the queue filling with dormant countries and being cleared unread, which defeats SC2's purpose. Scoping the queue to countries with an active mission or project uses mission data the CRM already holds…

**Outcome.** Resolved: the Proposer revised S3.

### C3 against X2

> **Critic:** X2 claims the feature makes no change to who may see confidential contact records, but S1 and S2 together do change what a country-record viewer learns about one contact per country; the exclusion as written cannot be honoured…
>
> **Proposer:** The mechanism C3 says is missing is now in S2: a viewer who cannot open the designated contact record sees a marker, never a name or post, and the data owner decides whether a restricted record may be designated at all. With that rule written, X2's exclusion is honourable as drafted…

**Outcome.** Resolved: the Proposer's defence of X2 was accepted.

## 8. Notes for the delivery team

- The 'request access' marker has no defined destination — who receives the request and how it is answered sits with Operations under the escalated C1, so the marker should ship as a marker, not a workflow, until that is decided (S2, C1).
- SC1 measures 'current primary contact and last-verified date' while S2 speaks of 'name and post'; delivery should confirm the displayed field set once Operations rules on restricted designations (SC1, S2).
- The 5-working-day reassignment clock in S4 starts at the contact-record edit and unreported departures surface only via the stale queue; the regional-coordinator workload this implies should be watched in the first quarter alongside SC3's 90% target (S4, SC3).
- The marker itself tells a wide audience that a restricted designation exists, which warrants Operations' attention (S2).
- The S1 label must reach the country-record display, not just the data model (S1, SC1).

---

## Appendix A. Deliberation record

**Ending.** Satisfied: The Critic signalled satisfaction in Round 3 with no Blocking Challenge open; there was no Challenge left open.

The Disagreement Score counts what is still open after each Round (2 per Blocking Challenge, 1 per Minor). Confidence is each agent's own rating of the scope as it stands.

| Round | Disagreement Score | Change | Proposer confidence | Critic confidence |
| --- | --- | --- | --- | --- |
| 1 | 7 | - | 0.72 | 0.55 |
| 2 | 2 | -5 | 0.68 | 0.72 |
| 3 | 0 | -2 | 0.86 | 0.85 |

**Confidence gaps.** None.

## Appendix B. Run details

- Proposer: `deepseek/deepseek-v4.1-flash-1017`
- Critic: `deepseek/deepseek-v4.1-flash-1017`
- Summarizer: `deepseek/deepseek-v4.1-flash-1017`
- Tokens: 47,320 prompt, 29,580 completion
- Cost: $0.0146
- Duration: 197.9 s
