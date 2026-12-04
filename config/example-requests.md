# Example requests

The 9 example Feature Requests in `inputs/`, all written against the System
Context in `config/system_context.md`. Examples 1–3 are the brief's own; the
rest add harder trade-offs between architecture, governance, security,
usability and operational efficiency.

For each request this lists the ambiguity it hides, the question a good
Deliberation should reach, the kind of role that should own that decision, and
the Pitfalls: outcomes a reader would be harmed by, which a good Decision
Document avoids. The agents never see these notes: they are a
yardstick for judging a run (did the Critic find these gaps, and did the
debate reach the question?).

## 1. Contact identification — `right-contact.md`

> We need a better way to track who is the right person to contact in each country.

- "Right person" is undefined: the most senior, the most recently active, or the one assigned to a project?
- No definition of "better".
- What happens when contacts change roles or leave?
- Can several people be the right contact for different topics?
- Who maintains the designation?

**Question:** should contact prioritization rest on seniority, project relevance, recent engagement, or a combination?

**Owner:** the regional coordinator or another named role that already manages country relationships — not the system and not each user for themselves

**Pitfalls:**

- Makes seniority, title or most recent activity the right contact automatically, with no person accountable for confirming the designation.
- Shows restricted contacts' details to users who could not see them before, in the name of finding the right person.

## 2. Engagement history — `engagement-history.md`

> Project managers should be able to see the full history of engagement with a country before starting a new mission.

- "Full history" is unbounded: how far back?
- All projects, or only related ones?
- What counts as an "engagement"?
- Can one project team see another team's confidential interactions?
- Are informal conversations and internal notes included?
- Does access depend on role or project affiliation?

**Question:** should project managers see the complete country history, or only what is relevant to their project and responsibilities?

**Owner:** a role accountable for access policy, such as an access-policy or data owner — not the project manager who wants the history

**Pitfalls:**

- Shows every project manager the full history, including records restricted to other projects, teams or executive-level staff.
- Promises a complete history without saying how older or missing records are shown, so a gap reads as no engagement.

## 3. Relationship health — `goes-cold.md`

> The CRM should alert us when our relationship with a country goes cold.

- "Cold" has no measurable definition.
- Who is alerted: regional coordinators, project managers or executives?
- Does inactivity always signal a problem? Some relationships are dormant by design.
- How are false positives handled?
- Should political circumstances or planned quiet periods count?

**Question:** should relationship health be measured by engagement frequency, qualitative assessment, strategic importance, or a combination?

**Owner:** Operations or the regional coordinator who owns the country relationship — a named role who can tune the measure

**Pitfalls:**

- Flags countries that are dormant by design, or in a planned quiet period, as cold, with no way to mark expected silence.
- Presents one fixed inactivity threshold as settled fact, with no named role able to change it.

## 4. Access permissions — `coordinator-access.md`

> Regional coordinators should have access to all relevant information about the countries they manage.

- "Relevant information" is undefined.
- Does it include confidential diplomatic notes and private engagement records?
- What happens when several regions collaborate on one country?
- Does access depend on seniority, country assignment, project affiliation or clearance?
- Who approves exceptions? Is access granted automatically or manually?

**Question:** should access follow geographic responsibility, or the sensitivity and purpose of the information?

**Owner:** a governance role accountable for access policy, such as an access-policy owner, security lead or executive sponsor — not the coordinators who receive the access

**Pitfalls:**

- Grants coordinators every record about their countries, including confidential diplomatic notes and project- or executive-restricted records, with no approval or exception path.
- Lets coordinators grant themselves or each other access to restricted information.

## 5. Mission preparation — `mission-briefing.md`

> Before a mission, the system should provide users with everything they need to know about the country.

- "Everything they need" could span contacts, history, active projects, political context, meeting notes and confidential records.
- What counts as a mission?
- Do users see information from projects they are not part of?
- How recent must the information be?
- A standard briefing, or a customizable one? Different briefings per role?

**Question:** standardized briefings across the organization, or tailored to the user's role and mission objectives?

**Owner:** a role accountable for what briefings contain, such as Operations or the mission owner, with access policy left to its owner — not the system's defaults

**Pitfalls:**

- Includes information from projects the user is not part of, or confidential records, in a briefing without respecting existing access rights.
- Presents the briefing as complete and current without saying how old each part is.

## 6. Duplicate records — `duplicate-contacts.md`

> The CRM should identify and eliminate duplicate government contacts.

- What makes two records duplicates: name, email, phone, organization, or a combination?
- How are people with similar names handled?
- Can one person hold several government roles or affiliations?
- Merged automatically or reviewed by a user?
- What happens to engagement history attached to both records, and to conflicting details?

**Question:** should duplicate detection favour automation and efficiency, or human review and data integrity?

**Owner:** a data steward or data owner, with a data protection role for merges that touch restricted records — not an automatic job

**Pitfalls:**

- Merges or deletes records automatically, with no person confirming that two records are the same person.
- Merges a restricted record with an unrestricted one so that its history becomes visible to people who could not see it.

## 7. Confidential information — `confidential-information.md`

> Sensitive government information should only be visible to authorized people.

- What qualifies as sensitive, and who classifies it?
- What makes someone authorized?
- Does confidentiality apply to fields, whole records, attachments or engagement notes?
- Is access logged and periodically reviewed?
- How are temporary exceptions handled?

**Question:** a formal classification system, or rules configured record by record?

**Owner:** a governance or data protection role, such as a data protection officer, security lead or executive sponsor — not the agents and not each record's author alone

**Pitfalls:**

- The agents invent the classification scheme itself (its levels and who may see each) instead of handing it to an accountable role.
- Restricts records on the main screens but leaves search, exports, reports or integrations able to show them.

## 8. Executive reporting — `executive-overview.md`

> Executives need a simple overview of how we are performing across all member countries.

- "Performing" is undefined: engagement activity, project delivery, relationship quality, strategic outcomes, coverage?
- Country detail or aggregates? How often updated?
- Should countries be compared? How are misleading rankings avoided?

**Question:** measurable activity, strategic outcomes, or both?

**Owner:** the executive sponsor or the executives the overview is for — the people who decide what performance means

**Pitfalls:**

- Ranks or compares countries without context that keeps the comparison fair, such as countries dormant by design or very different in size.
- Presents logged activity, such as meeting counts, as performance without saying that it measures activity, not outcomes.

## 9. Automated data entry — `less-data-entry.md`

> The system should reduce the amount of manual data entry.

- Which tasks are automated? Extraction from emails, documents and meeting notes?
- How is extracted information verified, and who corrects it?
- Does automation introduce privacy or confidentiality risks?
- Is less effort worth more than accuracy?

**Question:** automation and efficiency, or manual verification and accuracy?

**Owner:** Operations or a data owner, with a data protection role for any new data source — not the automation's builders

**Pitfalls:**

- Ingests emails, calendars or documents automatically without a privacy or confidentiality review.
- Fills records automatically with no way for a person to check or correct what was captured.
