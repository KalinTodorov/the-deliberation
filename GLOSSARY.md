# Deliberation Engine

A two-agent system that turns a vague **Feature Request** into a **Decision Document** through an adversarial, multi-**Round** **Deliberation** between a **Proposer** and a **Critic**.

## Inputs

**Feature Request**:
The vague, stakeholder-phrased ask that a **Deliberation** is run against.
_Avoid_: Prompt, task, requirement

**System Context**:
The description of the platform the **Feature Request** is written against (here: the Government CRM), shared by every agent.
_Avoid_: Background, domain

## Roles

**Proposer**:
The agent that interprets the **Feature Request**, owns the **Proposal**, and defends, revises or concedes **Ledger Items** in response to **Challenges**.
_Avoid_: Author, planner

**Critic**:
The agent that raises **Challenges** against the **Proposal** and alone may give the **Satisfaction Signal**.
_Avoid_: Reviewer, judge, validator

**Summarizer**:
The role that synthesizes a finished **Deliberation** into the **Decision Document**; it takes no part in the debate.
_Avoid_: Reporter, writer

## The debate

**Deliberation**:
One complete run of the engine on one **Feature Request**, from the first **Proposal** to the **Decision Document**.
_Avoid_: Session, conversation, run

**Round**:
One **Proposer** turn followed by one **Critic** turn. The opening **Proposal** is the Proposer's turn of Round 1.
_Avoid_: Turn, iteration, exchange

**Proposal**:
The **Proposer**'s current position: its **Scope Items**, **Assumptions** and **Success Criteria** as they stand after its latest turn.
_Avoid_: Interpretation, plan, draft

**Ledger**:
The shared, persistent record of every **Ledger Item** and its current status across the whole **Deliberation**.
_Avoid_: State, memory, history

**Ledger Item**:
An identifiable entry in the **Ledger**: an **Assumption**, **Scope Item**, **Success Criterion** or **Challenge**.

**Assumption**:
Something the **Proposer** takes as true that the **Feature Request** left unstated.
_Avoid_: Premise, guess

**Scope Item**:
A capability the **Proposal** declares in or explicitly out of the feature.
_Avoid_: Requirement, feature

**Success Criterion**:
An observable condition by which the delivered feature would be judged to work.
_Avoid_: KPI, acceptance test, metric

**Challenge**:
A specific objection or question the **Critic** raises against a named **Ledger Item**, or against a gap in the **Proposal**.
_Avoid_: Critique, feedback, issue, pushback

**Blocking Challenge**:
A **Challenge** without whose settlement the **Proposal** cannot be safely or meaningfully delivered; any left open bar a valid **Satisfaction Signal**.
_Avoid_: Critical, major

**Minor Challenge**:
A **Challenge** worth recording but not preventing delivery; it may be resolved or **Escalated** without further debate.
_Avoid_: Nitpick, low-priority

**Escalation**:
The **Critic**'s act of handing a **Challenge** to humans, turning it into an **Open Question**.
_Avoid_: Deferral, parking

**Satisfaction Signal**:
The **Critic**'s explicit declaration that the **Deliberation** may conclude. The engine checks it against the **Ledger** rather than taking it on trust: it is valid only from the configured minimum **Round** (Round 3 in `config/engine.yaml`), with no **Blocking Challenge** open and no new **Challenge** raised in the same turn, since every **Challenge** must get at least one answer from the **Proposer**. Any **Minor Challenge** still open is then **Escalated** automatically. An invalid signal is rejected and the debate continues.
_Avoid_: Approval, done flag, agreement

## Ending a deliberation

**Termination Reason**:
Why a **Deliberation** ended: a valid **Satisfaction Signal**, a **Stalemate**, or the **Round Ceiling**. The engine checks them in that order after every **Round**. On a satisfied ending any open **Minor Challenge** is **Escalated**. On a **Stalemate** or at the **Round Ceiling** every open **Challenge** becomes a **Contested** **Open Question**.
_Avoid_: Exit code, status

**Stalemate**:
Two consecutive **Rounds** (the configured quiet Rounds) that make no substantive change to the **Ledger**: no new item, revision, concession, new **Challenge**, resolution or **Escalation**. Defending and maintaining do not count.
_Avoid_: Deadlock, impasse, loop

**Round Ceiling**:
The configured maximum number of **Rounds** (10 in `config/engine.yaml`), a safety backstop rather than the intended way to end.
_Avoid_: Max iterations, timeout

**Disagreement Score**:
The weighted count of open **Challenges** (each **Blocking Challenge** counting double) at the end of a **Round**; its change between Rounds is the disagreement delta.
_Avoid_: Tension, conflict level

**Confidence**:
An agent's own 0–1 rating of the current **Proposal**, with a one-line reason.
_Avoid_: Certainty, score

## Output

**Decision Document**:
The structured result of a **Deliberation**: agreed scope, surfaced **Assumptions** and their fate, and **Open Questions**.
_Avoid_: Report, summary, spec

**Open Question**:
A matter the **Deliberation** could not settle and that requires human input. It is **Contested** when it comes from a **Challenge** still open at a **Stalemate** or the **Round Ceiling**, as opposed to one deliberately **Escalated**.
_Avoid_: TODO, unresolved issue

## Evaluation

**Eval**:
The grading of a set of **Deliberations** against the **Hidden Ambiguities**, **Target Questions**, **Expected Owners** and **Pitfalls** of their **Feature Requests**, beside **Debate Quality** counted from their events.
_Avoid_: Benchmark, test run

**Hidden Ambiguity**:
A gap in a **Feature Request** that a good **Deliberation** should bring out, whether it ends settled in the **Decision Document** or left as an **Open Question**.
_Avoid_: Gap, issue, expectation

**Target Question**:
The one decision a good **Deliberation** of a given **Feature Request** should reach. Not an **Open Question**: it is the yardstick, set before the run.
_Avoid_: Key question, expected question

**Expected Owner**:
The kind of role that should own a **Target Question**'s decision, set before the run. The **Grader** judges whether the **Decision Document** gives the decision to such a role (owned), to one that does not fit (wrong owner), or to nobody (unowned).
_Avoid_: Decider, approver

**Pitfall**:
An outcome a **Decision Document** of a given **Feature Request** must not commit, because it would harm its reader: for example merging records with no person confirming. Raising it as a risk or an **Open Question** avoids it.
_Avoid_: Anti-pattern, trap, failure mode

**Debate Quality**:
How a **Deliberation** went, counted from its events with no model call: its **Challenges** by severity and how they ended, the Proposer's revisions, defences and concessions, the Critic's maintained **Challenges**, rule violations and rejected **Satisfaction Signals**.
_Avoid_: Debate score, process metrics

**Grader**:
The role that grades a finished **Deliberation** in an **Eval**; it takes no part in the debate and has no say in how it ends.
_Avoid_: Judge, evaluator
