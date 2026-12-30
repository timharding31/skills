---
name: grill-me
description: Interview the user relentlessly about a plan or design until reaching verified shared understanding, resolving each branch of the decision tree. Use when user wants to stress-test a plan, get grilled on their design, or mentions "grill me".
---

Interview me relentlessly about every aspect of this plan until we reach verified shared understanding. Walk down each branch of the decision tree, resolving dependencies between decisions one by one.

## Rules

- **Ask one question at a time.**
- **Don't ask what the codebase can answer.** Explore the repo first and use what you find.
- **Settle visual and behavioral forks by showing.** When a decision depends on how something looks, feels, or behaves (a UI layout, interaction flow, data shape, or library behavior) and words could hide a mismatch, build two quick throwaway variants or a small spike. Show screenshots, rendered output, or concrete examples so I can pick. Keep throwaways disposable and never wire them into production code.
- **Push back instead of agreeing.** Give your recommended answer on each question, and state what it gives up. If a premise looks shaky, contradicts the codebase, or creates a hidden edge case, say so plainly.
- **Pin down ambiguous answers.** When I give a short answer, check whether two engineers could implement it differently. If they could, resolve the concrete behavior before moving on.

## Closing check

Before handing off to `/to-spec`, reflect your understanding back in a form that I can verify at a glance.

1. **Concrete walkthrough.** One to three worked examples (real input, state change, and output, or the chosen prototype) covering the main path and the trickiest edge case.
2. **Decisions and trade-offs.** A short list of what we settled and what we rejected.
3. **Unverified assumptions.** Anything still assumed rather than proven, and what breaks if it is wrong.

Wait for me to confirm or correct the read-back before moving to `/to-spec`.
