# 11: Golden runs for all three example requests

**What to build:** Real, unedited runs of all three example requests ("goes cold", "right person to contact", "full engagement history"), committed as golden runs. They are the sample-output deliverable and the offline fallback for the demo. If the other two requests expose prompt weaknesses, those are fixed first, and the tuning log is updated.

**Blocked by:** 10

**Status:** ready-for-agent

- [ ] Each golden run has its trace, decision JSON and decision Markdown, all produced by the engine and never hand-edited
- [ ] All three show multiple Rounds, at least one rejected or justified signal decision, and real Open Questions
- [ ] All three replay correctly in the viewer
- [ ] Total cost of the runs is recorded
