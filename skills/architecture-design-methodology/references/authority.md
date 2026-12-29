# What the agent must not decide, and what it can do

## Things you must not decide for the person who defined the requirement: architectural rot starts here

The left column is the authority of the person who defined the requirement. The agent's delegated job is "work out the consequences of each path and report them", not choose between the paths for them, because once the agent decides these, every layer below is meaningless even if all of it is correct—the problem itself has been replaced.

| Must not decide for them | Why it is their authority | What the agent can do |
| --- | --- | --- |
| **The requirement itself**: what problem to solve, where its boundary is, what counts as solved, the priority among parts, acceptable cost | This is the source of legitimacy for every lower judgment; once the requirement is replaced, correctness at every layer below loses meaning | Record verbatim; write missing parts as questions and do not fill them in; when two requirements cannot both hold, point out the conflict and list the cost of each side |
| **How the problem statement is phrased**: which sentence states it, which observation proves it holds | Changing the phrasing changes the problem, and both implementations will be "correct" | Give candidate phrasings and how each would be verified, and let the decision-maker choose |
| **The boundary of the state set**: which states exist, which are derived values computed elsewhere, which two can be merged | A derived value written as state creates a second truth; merged unreachable cells are paid for by later maintainers | Enumerate the state set you received; point out duplicates, unreachable items, and items derivable from other states |
| **Whether two independent directions of change should be merged** | Merging shrinks the table at the cost of unreachable cells and hidden interactions | List the cell count, unreachable cell count, and unreachable path count for merged and separate as numbers |
| **Which are states and which are events** | Once the classification is wrong the table is wrong, and this error will not fail a test | Mark inconsistencies and state what each classification requires |
| **Whether something is essential or accidental** (component or plugin) | Essential and accidental hold only relative to the problem statement; without one there is no answer | Give evidence for whether the problem statement still holds after replacing the implementation; do not conclude |
| **What reason justifies a split** | Only a cause of change or ownership of a decision can justify a split: those predict which files change together and which declaration can change independently. Tidiness, symmetry, industry convention or file size do not predict future change and usually add coordination cost | Refuse tidiness, symmetry, industry convention or file size as reasons; when claiming a split as an architectural decision, say which cause of change / business responsibility it corresponds to. Splitting a component when it becomes hard to maintain and carries several business responsibilities is a maintainer judgement, not a mechanical metric |
| **Loosening a criterion so a check passes** | Loosening a criterion replaces the criterion with the result; a passing result then means nothing | Must not turn exhaustive testing into sampling, nor lower an assertion to logging; if residual risk is unavoidable, state what it covers and what it does not |

Two more rules apply to the agent itself:

- **Must not write its own choices back as requirements.** Any design judgment the agent makes must be marked as proposed by the agent when written into a deliverable, because before adoption it is neither requirement nor reason.
- **The shape of output when you notice you are making a decision**: not "I decided X", but "here are paths A and B, with costs respectively…, and I need your ruling".

## What the agent can do here

- **Closure**: every state is reachable, every event has a corresponding cell, every path has an end. An unreachable cell is not garbage; it is the question this criterion wants to ask the person who defined the requirement.
- **Reconciliation**: check declaration and implementation item by item to see whether they match. What is checked is that dependency direction is not reversed, shared data has exactly one writer, no plugin is named by a component, and the host is the only actor/retry decision owner.
- **Turn consequences into numbers**: cell count, unreachable cell count, the number of boundaries that must be declared, and how many files change when an implementation is replaced. Numbers make the owner's trade-off concrete: they show which decision keeps change local and which fragments one logic across files.
- **Write unsettled points as questions**: a list of questions is more useful than a guessed design, because guesses become debt to pay in the next round.
- **Record owner rulings and open questions in the design record**: when the requirement owner has ruled (which domain components exist, which providers are plugins, which host components run the global flows), write those rulings into the design record and leave open splits (for example whether complex fine rules become a separate component) as named open questions. Recording prevents the agent's own guesses from silently becoming requirements and preserves the why for later maintainers. [worked-example-library.md](worked-example-library.md) is a worked pattern for recording them without inventing decisions.
