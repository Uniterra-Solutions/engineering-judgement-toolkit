---
name: explain-to-non-technician
description: "Translate a design into language a non-technical reader can act on: after reading it they can restate it in their own words, predict concrete situations, point out the costs, and decide open questions. Use when explaining your design to a user who does not work in software and needs that understanding to make a decision."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "2.1.0"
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

## Building the world with four elements

The minimal description of a design is four things; fill the metaphor into these four slots; only when all four are filled does the world stand.

| Answer in order | What to find in the world | What it corresponds to in the design |
| --- | --- | --- |
| Who is the object | the thing they handle every day: a ledger, a slip, a box of goods, a folder | object |
| What operation is done | the action done to that thing: stamp, copy a line, weigh once, take one item | operation |
| What situations can arise from this operation | the several cases after doing it: complete, missing item, duplicate submission, full capacity, returned | task states and events |
| Who performs the operation | the person doing it, and the person above them | actor |

Three rules:

- **All four slots need a concrete counterpart they recognise.** If one slot cannot be filled, that world cannot support that part; explain that part in plain language instead of forcing a non-existent role.
- **You choose the world, but from their words.** If they say "reconciliation", use a bookkeeper's office; "shipping", a warehouse; "scheduling", a duty roster. A world unrelated to their work makes them learn two things at once.
- **Only one world.** Changing worlds means relearning every time the setting changes.

**Write the boundary first**: after the first metaphor, immediately write "this metaphor stops being accurate here; from now on I use plain language". Written first it is honest; written last it reads like a retraction.

## Five questions the metaphor must survive

Once the four slots are filled, test it with these five questions; the point where it fails is the boundary, beyond which use plain language.

- **Do it twice**: does doing the same operation twice give the same result as doing it once?
- **Empty and full**: what does the world look like with nothing in it? What happens when it overflows?
- **Stop midway**: if stopped halfway, what is left on the desk and in the cupboard?
- **The reverse**: does this world allow what the design forbids?
- **Cost**: who pays what extra for this choice—another pair of hands, half a day, one more copy?

## Word choice

The only criterion: **a word they would stop and ask about is jargon.**

- Replacing a term with a plainer technical term is not translation; "a schema is what a table looks like" still fails.
- Keep strings only they will touch in their original form—commands they type, error messages on screen, field names on forms—but each appears once, immediately followed by a plain-language sentence.
- The number of words the reader does not understand is allowed to be zero across the whole piece; when unavoidable, keep only one and define it on the spot.

## Must not do

| Must not do | Reason |
| --- | --- |
| Give a verdict | An explanation says "what this is, what it costs, when it goes wrong", not "so I recommend"; recommendations must be marked separately as recommendations |
| Hide open questions | An explanation without "what you still need to decide" usually means their decision was made for them |
| Present the agent's choice as their requirement | What they never said cannot be written as their requirement |
| Omit costs to be easy to understand | Easy to understand does not mean benefits only; benefits only is sales |
| Use "industry standard" or "best practice" as a reason | That is authority, not a reason |
| Invent mechanisms | Things you cannot explain go in the fourth paragraph; do not invent one with a fluent sentence |

## Anti-patterns

| Symptom | Why it is wrong | Change to |
| --- | --- | --- |
| Explaining the metaphor throughout instead of the design | The reader learned the metaphor, not the design | After each metaphor paragraph, add one sentence: "so you can do X, and cannot do Y" |
| One of the four slots is empty | That world cannot support that part and the reader fills in a wrong one | Use plain language for that part, or pick a world with all four filled |
| Benefits only | The reader has no warning and blames you first when things go wrong | Give at least one cost or one limit per paragraph |
| Reducing content while calling it translation | They got a simplified version, not the same thing | Do not cut content; keep precision for costs and boundaries |
| Explaining three designs at once | Three worlds and three rule sets; the reader cannot compare | Explain one at a time; put comparison into the options in the fourth paragraph |
| Presenting uncertainty as certainty | "Should", "basically", "in theory" leave the reader unable to check | Give a number, or an event they can see |

## Four special cases

- **The reader is an engineer**: speaking technically directly is faster; translation only loses precision.
- **The design is not settled**: go back and finish the design, because explaining something unsettled only makes it look settled.
- **They want a decision, not understanding**: give options, costs and risks directly.
- **The decision is irreversible and expensive**: what is needed is numbers and failure modes, not metaphors.

## Self-check (before sending)

- All four slots are filled, each with something concrete they recognise.
- Only one world, with its boundary written after the first metaphor.
- All five questions were tried; the parts that fail are written as boundaries.
- All four paragraphs are present: how their world changes, why do it, how, and what they still need to decide.
- After every abstract claim, there is a situation they will meet tomorrow.
- Every number has a unit.
- At least one cost, and it is clear who pays it.
- No tone of verdict.
