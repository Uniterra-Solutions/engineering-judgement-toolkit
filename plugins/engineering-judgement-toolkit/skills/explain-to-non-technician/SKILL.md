---
name: explain-to-non-technician
description: "Translate a design into language a non-technical reader can act on: after reading it they can restate it in their own words, predict concrete situations, point out the costs, and decide open questions. Use when explaining your design to a user who does not work in software and needs that understanding to make a decision."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.2.0"
  tags: "communication, explanation, metaphor, design"
  related-skills: "architecture-design-methodology"
---

# Explaining a Design to a Non-Technical Reader

Translation is not downgrading: the content is not reduced, only the language is changed into one they understand, because they will use this understanding to make a decision, not to nod after reading.

## Terms used here

- **reader**: the one specific person who will hear this explanation, not the category "non-technical people".
- **a world**: one concrete setting in the reader's work, e.g. a bookkeeper's office, a warehouse, a kitchen, or a hospital registration window; the whole explanation uses it as its skeleton.
- **cost**: what this design bought, what it gave up, and under what conditions they will regret it.

## Context

Confirm three things before starting.

1. **Who the reader is**: what they know, which words they use to describe their work, and what kind of decision they will make after reading—approve, choose between two options, or relay it to someone else.
2. **Which design is being explained**: state in one sentence what it makes hold, and which parts are settled and which are not.
3. **What they do not need to know**: implementation, frameworks, file locations and module names do not enter the explanation; not because they cannot understand them, but because they are irrelevant to their decision.

## Goal

The deliverable is an explanation they can read directly, in four paragraphs:

1. **What changes in their world**: who can do more, what stops happening, what does not change at all; write observable changes visible to a bystander.
2. **Why do it**: what cost is being paid today, who pays it, what happens if we do nothing; use their units—hours, rework, complaints, money—not adjectives.
3. **How we do it**: in the same world, who does which part, what must finish first, what must happen at the same time.
4. **What you still need to decide**: every open question, with how each option differs for them.

**Acceptance**: after reading, they can restate it in their own words, choose between two options, point out at least one cost, and their next question is "what if…" rather than "what is…".

## Fast path

1. Fill the four slots of the reader's world and write the metaphor boundary first; see `references/world.md` for the slots, three rules and five stress questions.
2. Draft the four paragraphs above and answer every question with a situation from their work.
3. Check every term against the jargon criterion in `references/word-choice.md`.
4. Run the prohibited moves and anti-patterns in `references/pitfalls.md`, then the self-check below.

## Hard invariants

- No verdict: say what the design is, costs and when it fails; mark recommendations separately.
- No hidden open questions, and no agent choice presented as the reader's requirement.
- No benefits-only explanation, and no invented mechanism to cover a gap.
- Every number has a unit; every cost names who pays; every open question lists options and costs.

## Reference routing

| Read | When |
| --- | --- |
| `references/world.md` | Before choosing or testing a metaphor: the four slots, three rules, boundary statement and five questions it must survive. |
| `references/word-choice.md` | While drafting any term, label or string the reader will see, to decide whether it is jargon. |
| `references/checklist.md` | Before sending, to run the final self-check list. |
| `references/pitfalls.md` | Before sending, to check the prohibited moves and the six common anti-patterns and their fixes. |

## Four special cases

- **The reader is an engineer**: speaking technically directly is faster; translation only loses precision.
- **The design is not settled**: go back and finish the design, because explaining something unsettled only makes it look settled.
- **They want a decision, not understanding**: give options, costs and risks directly.
- **The decision is irreversible and expensive**: what is needed is numbers and failure modes, not metaphors.

## Acceptance check

Before sending, run the self-check in `references/checklist.md`.
