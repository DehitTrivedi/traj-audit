# Decisions

One entry per decision, newest last. Each says what was decided, what else was
considered, why, and what would change our mind.

## 1. Split the data by task, with 30% for tuning

**Decision:** Every task goes to one of two sets by a fixed hash of its ID: 30% for
tuning and 70% held out. Rules are designed on the tuning set and measured on the
held-out set. The 25 tasks looked at during design are forced into tuning.

**Alternatives:**
- Split by run. Rejected: runs of the same task are alike, so the same task would be
  in both sets and the measured results would look better than they are.
- No split. Rejected: a rule tuned on the same runs it is measured on proves little.
- A larger tuning set. Not needed: 30% already gives 24,378 runs over 1,050 tasks.

**Why:** The measured precision should describe runs the rules have not seen. A hash
gives the same answer every time and needs no stored list.

**What would change our mind:** A check that flags so few runs that the tuning set has
too few examples to design it. Moving a task from held-out to tuning is allowed before
it is measured, never after.
