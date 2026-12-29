# kernel — two unified declarations: state machine and data

The content of the kernel is not utility functions but **two declaration forms**: one to declare a state machine and one to declare data. What these two forms define is "what the basic units of this software consist of", so they are used at every layer, and only for form. [worked-example-library.md](worked-example-library.md) shows the two kernel files in a complete small project tree: no business nouns, no concrete states or fields.

A macro here means a template written once and expanded into code by a machine: the writer writes only "what exists", and the machine does the expansion.

## Why these two things

State machines and data are two things every piece of software needs, because without data structures nothing can be expressed, and without state machines behaviour cannot be enumerated and therefore cannot be tested. Once these two are declared uniformly, three things follow:

1. **One standard**: state machines look the same across the system, and data looks the same, so the cost of reading and checking across modules is constant instead of paid per module.
2. **Each layer can declare its own state machine**: component and plugin state machines are declared by the same macro, and the one handed to external calls is its task machine; because the way of declaring is unified, the declarer need not be known to the caller.
3. **Each layer can declare private data**: not all data belongs in shared positions, and private data is declared by the same macro with consistent syntax while visibility stays in that layer, so shared data is not polluted by unrelated structures.

## Why kernel must not contain business rules

A system legitimately contains components of very different complexity. A complex component may need a task machine with many states and many named failure outcomes; a simple component may need only three states (waiting, succeeded, failed). If the kernel fixed business rules, state counts, event sets or thresholds, it would force one central policy onto all components: a simple one would be over-constrained and a complex one would be unable to express its real states. That is over-centralisation and disrespect for the objective complexity of different components. The kernel supplies only the basic way to declare a state machine and a record; each layer declares its own complexity using that form.

## Why machine-checkable forms instead of convention and review

Software engineering should be treated as engineering, not as a craft relying on artisan feel and reviewers remembering every rule. Convention cannot check missing cells, unreachable states, duplicate targets or untyped fields at scale; a machine can. AI agents make large-scale code production possible, so verification must be industrialised to keep pace: declarations must be machine-readable data so a checker can reject erroneous usage automatically, rather than hoping a reviewer notices.

The shape below is suggested; it is only illustrative, not a syntax promise:

```
machine <name> {
    states      { <state>, <state>, ... }
    transitions { <from> --<event>--> <to>, ... }
}
```

The value of the macro is not saving keystrokes but that one definition is therefore both a **declaration** and **machine-readable data**. A qualified state-machine macro must at least answer these four questions:

- Can all states be listed, together with where each state goes under each event?
- Can **missing cells** be found, i.e. a state with no definition under an event? A missing cell is an error, not default behaviour; otherwise a caller can reach an undefined state.
- Can **unreachable** states be found? An unreachable state is dead policy or a missing event that would otherwise go unnoticed.
- Can cells with the same target be found, because that may be duplication that should be merged, or a distinction that was missed?

Convention cannot do this, because convention relies on people remembering while a macro relies on a machine remembering, and only what a machine remembers can be checked.

## 1. The unified declaration of a state machine

The definition of a state machine is made of two things: first which states exist, second the transition steps between states.

The concrete operation task machines (register member, cancel membership, book operations, loan-record operations, plugins and host flows) are declared in their owning layers using this form. Every exposed operation has its own task machine, including simple CRUD/lookup/verify; its complexity determines how many states/outcomes it declares, not whether it has a machine.

## 2. The unified declaration of data

The definition of data is likewise made of two things: first which data exists, i.e. the fields; second the data type of each field.

Three things must be guaranteed by the macro:

- Every field has a type; no field without a type exists.
- One kind of thing has one spelling across the system: basic shapes such as identifiers, time and money are unified in the kernel rather than written separately at each layer. **Why?** If one layer represents money as cents and another as decimal, or one uses a raw integer for time and another an instant, values drift at boundaries and tests can pass while production disagrees; one spelling gives one truth.
- The type produced by the macro can be named by other positions, because a type is a declaration not an implementation; but **the write entry point is not here**, write access belongs to the host. **Why?** The kernel owns the form of data, not authority over it; allowing writes here would create another writer and break the single-writer rule.

These two macros are two sides of the same thing: which cells behaviour has is declared by the state machine, and "what those cells act on" is declared by data.

## 3. When the macro is not capable enough: upgrade the macro, do not bypass it

When a state machine or data structure cannot be written with the existing macro, there are two paths: hand-write around it, or upgrade the macro.

**Upgrading the macro is the better solution**, and the reason can be calculated:

- Once the macro is upgraded, all software depending on the kernel upgrades together, so one rule is fixed once and every declaration benefits.
- The hand-written spot only upgrades itself, and it immediately becomes a **second standard**; the existence of a second standard invalidates the first standard's checks, because the checker only recognises shapes produced by the macro and the hand-written one is outside checking from then on.
- The system's completeness comes from "all declarations are checked by the same machine", so bypassing it once opens a hole in the guarantee.

So the order is: first ask "is the form insufficient, or am I being lazy"; if the form is insufficient, upgrade the macro, on the precondition that existing declarations still pass—add first, migrate next, delete last. Breaking old declarations means the upgrade mixed a new shape with an incompatible change; split it into two steps.

Before upgrading the macro, confirm the addition is **form** not **business**. Writing "this state machine may have only three events" into the macro mixes business rules into the form layer; what the macro expresses is "how a state machine is written", not "what this state machine should be".

## Criteria: three checkable questions

1. **If you delete these two macros, would state machines and data at each layer grow into different shapes?** If not, the kernel bought nothing.
2. **Are there business nouns in the macro?** If so it has overstepped; concretely, list the business vocabulary and search for it in the macro definition and its comments.
3. **Is any declaration hand-written?** If so it falls outside checking and will become a second standard sooner or later.

## Not here (and where it belongs)

| Thing | Where it belongs |
| --- | --- |
| Concrete state sets and event sets | the layer that declares them, declared with the macro; not written into the kernel |
| Concrete fields and business types | same: declared in the layer that uses it, syntax from the kernel |
| Business rules, validation, policy | components |
| Network, file, clock, third-party SDK | plugins / host runtime, not form |
| String handling, time utilities, math helpers | the layer that uses them, or the language itself; not form |
| Assembly and configuration parsing | host |

## Failure modes

| Symptom | How it shows | Fix |
| --- | --- | --- |
| Hollow | The macro is only a wrapper around a struct; asking it to list states or find missing cells yields no answer | Add enumeration and checking; if you cannot, delete it and let layers use language mechanisms directly |
| Bloated | util, helper, misc appear in the kernel; things unrelated to "two basic units" are placed there | Make every member answer "what form does it declare"; if it cannot, move it back to the layer that uses it |
| Hand-written bypass | Someone writes a state machine or data structure without the macro | Add the capability to the macro first, then move that spot back; do not tolerate two standards coexisting |
| Business absorbed by the macro | The event count or maximum amount of some business starts being specified by the macro | Once the form layer knows the business, move it out; it over-centralises and ignores differing component complexity |
| Readability lowered by the macro | A three-state state machine takes four layers of expansion to read a branch | A state machine whose branches cannot be read cannot be reviewed, so simplify the macro or change the spelling |
| Private data leaks | A structure meant to stay private to a plugin or component appears in a shared position | Move it back to the layer that declared it; shared positions hold only types really named by multiple parties |
| Interface as contract | Changing the macro shape forces every declaration in the repo to change | This is inherent to the form layer; when upgrading, add the new shape, migrate, then delete the old shape |

## How to test this layer

The kernel tests whether the form can reject erroneous usage, not business behaviour:

- **Form test**: declare a toy state machine and a toy data with the macro, then confirm the four questions above all have answers: states can be listed, transitions can be listed, missing cells can be found, unreachable states can be found.
- **Rejection test**: deliberately write something wrong, e.g. omit a cell for an event, leave a field without a type, hand-write a second standard, then confirm it **cannot pass**; the oracle of this layer is "what it rejects".
- **Upgrade test**: after adding a macro capability, all existing declarations still pass. An upgrade must not make someone else's code fail, because failure means the upgrade touched the old shape and should be split into two steps.
- No business nouns should appear in kernel tests.
- State-machine declarations contain only the form and the owning layer's concrete states/events; data declarations contain fields and types, never lifecycle status or judgement.

## Reconciliation checklist (the agent can run this itself)

- List every state-machine declaration and mark those not produced by the macro.
- Check the macro item by item: can states be listed, transitions be listed, missing cells be found, unreachable states be found?
- Scan the macro's identifiers and comments and list the business nouns.
- List private data declared at each layer and confirm it has not entered shared positions.
- List every write entry point and confirm writes to shared data stay only in the host.
- Run an old declaration through the upgraded macro and confirm it still passes.
