# 07: Replay viewer: the debate timeline and presenter mode

**What to build:** A presenter opens the viewer, picks a saved run and steps through the Deliberation one event at a time while narrating. The Proposer's turns appear in a blue column and the Critic's in an amber column, grouped under Round dividers. Each card shows the message, the actions with their Ledger IDs, and the agent's Confidence. Rejected Satisfaction Signals and rule violations appear inline as highlighted system cards, and a termination banner explains why the Deliberation ended. The design reads well on a projector and loads nothing from the internet.

**Blocked by:** 06

**Status:** ready-for-agent

- [ ] Run picker listing golden and local runs
- [ ] Next/previous with the arrow keys and Space, jump to start/end, a progress indicator
- [ ] Auto-play with speed control
- [ ] Two coloured columns grouped by Round, with action lines that cite IDs
- [ ] Inline cards for rejected signals and rule violations; a termination banner with its reason and explanation
- [ ] Plain HTML/CSS/JS in a few small modules, no build step and no CDN; large type and high contrast
