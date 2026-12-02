# Example requests

The 21 example Feature Requests in `inputs/`, all written against the System
Context in `config/system_context.md`. Examples 1–3 are the brief's own; the
rest add harder trade-offs between architecture, governance, security,
usability and operational efficiency.

For each request this lists the ambiguity it hides and the question a good
Deliberation should reach. The agents never see these notes: they are a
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

## 2. Engagement history — `engagement-history.md`

> Project managers should be able to see the full history of engagement with a country before starting a new mission.

- "Full history" is unbounded: how far back?
- All projects, or only related ones?
- What counts as an "engagement"?
- Can one project team see another team's confidential interactions?
- Are informal conversations and internal notes included?
- Does access depend on role or project affiliation?

**Question:** should project managers see the complete country history, or only what is relevant to their project and responsibilities?

## 3. Relationship health — `goes-cold.md`

> The CRM should alert us when our relationship with a country goes cold.

- "Cold" has no measurable definition.
- Who is alerted: regional coordinators, project managers or executives?
- Does inactivity always signal a problem? Some relationships are dormant by design.
- How are false positives handled?
- Should political circumstances or planned quiet periods count?

**Question:** should relationship health be measured by engagement frequency, qualitative assessment, strategic importance, or a combination?

## 4. Contact prioritization — `most-important-contacts.md`

> We should automatically show the most important government contacts at the top of each country profile.

- "Most important" is undefined: seniority, influence, project relevance, engagement frequency or strategic importance?
- Calculated automatically or assigned manually?
- Could an automated ranking create diplomatic or political sensitivities?
- How often are rankings updated?

**Question:** a transparent scoring model, manual designation, or both?

## 5. Data quality — `accurate-contacts.md`

> The system should make sure all government contact information is accurate and up to date.

- "Accurate" and "up to date" have no measurable definitions.
- Who verifies contact information, and how often?
- What happens when a contact cannot be reached, or their current position cannot be confirmed?
- Are outdated records deleted, archived or flagged?

**Question:** enforce periodic verification, assign record owners, or rely on users to report changes?

## 6. Access permissions — `coordinator-access.md`

> Regional coordinators should have access to all relevant information about the countries they manage.

- "Relevant information" is undefined.
- Does it include confidential diplomatic notes and private engagement records?
- What happens when several regions collaborate on one country?
- Does access depend on seniority, country assignment, project affiliation or clearance?
- Who approves exceptions? Is access granted automatically or manually?

**Question:** should access follow geographic responsibility, or the sensitivity and purpose of the information?

## 7. Mission preparation — `mission-briefing.md`

> Before a mission, the system should provide users with everything they need to know about the country.

- "Everything they need" could span contacts, history, active projects, political context, meeting notes and confidential records.
- What counts as a mission?
- Do users see information from projects they are not part of?
- How recent must the information be?
- A standard briefing, or a customizable one? Different briefings per role?

**Question:** standardized briefings across the organization, or tailored to the user's role and mission objectives?

## 8. Relationship ownership — `relationship-owner.md`

> Every country should have a clearly designated relationship owner.

- Is the owner a regional coordinator, country representative, project manager or senior executive?
- Can ownership be shared? Who assigns and changes it?
- What happens when the owner leaves or changes roles?
- Does ownership mean responsibility for all communications and engagements?
- Can projects have separate relationship owners?

**Question:** centralize ownership under regional coordinators, or distribute it across project teams?

## 9. Engagement notifications — `important-notifications.md`

> Users should be notified whenever something important happens with one of their countries.

- "Something important" is undefined: new contacts, position changes, mission updates, new projects, status changes?
- Who is a relevant user?
- Immediate, daily or weekly? How is overload avoided?
- Can users configure their own preferences?

**Question:** notifications triggered by predefined events, user preferences, or an automated assessment of importance?

## 10. Duplicate records — `duplicate-contacts.md`

> The CRM should identify and eliminate duplicate government contacts.

- What makes two records duplicates: name, email, phone, organization, or a combination?
- How are people with similar names handled?
- Can one person hold several government roles or affiliations?
- Merged automatically or reviewed by a user?
- What happens to engagement history attached to both records, and to conflicting details?

**Question:** should duplicate detection favour automation and efficiency, or human review and data integrity?

## 11. Confidential information — `confidential-information.md`

> Sensitive government information should only be visible to authorized people.

- What qualifies as sensitive, and who classifies it?
- What makes someone authorized?
- Does confidentiality apply to fields, whole records, attachments or engagement notes?
- Is access logged and periodically reviewed?
- How are temporary exceptions handled?

**Question:** a formal classification system, or rules configured record by record?

## 12. Relationship dashboard — `attention-dashboard.md`

> We need a dashboard that shows which country relationships need attention.

- What does "need attention" mean: engagement frequency, unresolved issues, upcoming missions, political changes, project delays?
- Are low-engagement countries necessarily at risk?
- Who decides which countries are high priority?
- How are genuine risks told apart from normal quiet periods?
- Do executives see the same dashboard as regional coordinators?

**Question:** quantitative indicators, expert judgment, or both?

## 13. Historical data — `complete-interactions.md`

> We should keep a complete record of all interactions with government counterparts.

- What counts as an interaction: meetings, emails, calls, informal conversations, event attendance?
- Does "complete" mean every interaction must be recorded? Who enters it?
- How long are records retained?
- Are confidential interactions recorded differently? Are there limits on retaining sensitive data?

**Question:** comprehensive historical records, or only meaningful, business-relevant interactions?

## 14. Executive reporting — `executive-overview.md`

> Executives need a simple overview of how we are performing across all member countries.

- "Performing" is undefined: engagement activity, project delivery, relationship quality, strategic outcomes, coverage?
- Country detail or aggregates? How often updated?
- Should countries be compared? How are misleading rankings avoided?

**Question:** measurable activity, strategic outcomes, or both?

## 15. Automatic contact updates — `automatic-contact-updates.md`

> The CRM should automatically update contact records when government officials change positions.

- Where does verified information on appointments and departures come from?
- How is a temporary assignment told apart from a permanent change?
- Are existing details overwritten or kept as history?
- Who verifies updates before they become official?
- What happens when information is incomplete, conflicting, or an external source is wrong?

**Question:** update automatically from external sources, or require human verification first?

## 16. Centralized information — `one-place.md`

> All country information should be available in one place.

- One database, or one point of access?
- Does every user see everything? How is restricted data separated?
- Are external systems integrated?
- Does centralization create a single point of failure?
- Do country-specific requirements shape the data structure?

**Question:** centralized information management, or distributed ownership with controlled sharing?

## 17. Automated data entry — `less-data-entry.md`

> The system should reduce the amount of manual data entry.

- Which tasks are automated? Extraction from emails, documents and meeting notes?
- How is extracted information verified, and who corrects it?
- Does automation introduce privacy or confidentiality risks?
- Is less effort worth more than accuracy?

**Question:** automation and efficiency, or manual verification and accuracy?

## 18. Direct communication — `direct-contact.md`

> Users should be able to contact government officials directly from the CRM.

- Email, phone, messaging, or all channels? Recorded automatically?
- Who controls official communication with counterparts?
- Can project managers contact officials outside their projects?
- Is approval needed before contacting certain officials? How are sensitive communications handled?

**Question:** communication convenience, or centralized control over official communications?

## 19. Inactive contacts — `inactive-contacts.md`

> Inactive contacts should be removed automatically.

- What defines inactive, and for how long?
- No CRM activity, or no real engagement?
- What if the contact holds an important government position?
- Archive rather than delete? What happens to their engagement history?

**Question:** remove inactive contacts automatically, or preserve them for historical and institutional purposes?

## 20. AI-based country recommendations — `engagement-recommendations.md`

> The system should recommend which countries to engage with next.

- Which factors count: strategic importance, political circumstances, project opportunities, relationship health, organizational priorities?
- Who decides whether a recommendation is appropriate?
- Should AI recommendations influence diplomatic decisions?
- How are bias and outdated information addressed? Are recommendations explainable?

**Question:** should AI recommendations guide engagement priorities, or should strategic decisions stay entirely with people?

## 21. Shared project information — `shared-project-information.md`

> All project teams should share information about their government engagements.

- All information, or selected information? Confidential meeting notes too?
- Can teams restrict sharing? Who owns engagement records?
- Does access depend on project membership?
- How is cross-project collaboration supported?

**Question:** collaboration and sharing, or strict project-level boundaries?
