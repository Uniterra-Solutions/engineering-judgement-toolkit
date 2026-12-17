# assertion: how to write it, how to check it, what it cannot establish

The assertion is the foundation of this skill. If it is wrong, every step after it will "succeed", because you will find a path that really reaches the failure point and then treat it as the cause of this bug.

## Write the assertion first

**One, state it from the result.** The assertion reads what the caller can get: return value, exception, status code and written bytes. An assertion that reads internal state writes the guessed mechanism into the premise: it proves "this path exists", not "this result exists".

**Two, build the negative control now.** Another bug's stack trace, another revert path, or the same symptom on another code path can serve. A control built afterwards only confirms what you already believe.

**Three, check both red and green.** An assertion that only passes on the green commit may just mean "no exception"; one that only holds on the red commit may mistake the bug's message for the specification.

## What the assertion reads

It reads only what the caller can get:

| Surface | How to read it |
| --- | --- |
| Return value | the value itself, its type, and the `Option`/`Result` variant |
| Exception | type plus the **structure** of the message (see below) |
| Error code / status code | the value, and key fields of the body |
| Written bytes | contents of files, sockets and database rows |
| Process exit code and the shape of stderr | CLI and worker |
| Side effects | how many requests were sent, how many rows written, how many messages emitted |

What it does not read: internal state, local variables, which function was called, which branch was taken, and logs.

## How to compose the fingerprint

The fingerprint is the part of the assertion that "counts as reproduced", and **necessary and accidental elements must be separated**:

| Element | Necessary | Accidental (do not use as fingerprint) |
| --- | --- | --- |
| Exception type | yes | — |
| Message | structure: regex or substring | absolute paths, thread ids, timestamps, pointer addresses |
| Stack trace | function name plus file name | line numbers (they drift) and inline depth |
| Error code | yes | message text |
| Assert id | yes | the literal value inside the assertion itself |

**When the message contains a path, time or address, do not compare the whole string**: it fails on another machine or timezone, and that is fragility, not reproduction. Use a regex to swallow variable segments; what remains is the fingerprint.

## Three strength levels

There are three strength levels; first recognise which one you need:

| Level | What it establishes | When to use |
| --- | --- | --- |
| 1 | the same result: type, message and status code | the minimum for reproduction |
| 2 | the same failure point: `site`'s `file:line` | when pinning, because messages change but locations do not wander |
| 3 | the same mechanism: the same missing guard | the regression test after the fix |

A level 3 assertion already contains the mechanism, so it can only be written after the condition chain exists, not as the starting point of the search.

## Three practical traps on the strength ladder

- **Level 1 (same result)**: the message is the easiest thing to change, e.g. localisation or added fields; so compare structurally, otherwise what you pin is something a good-faith change will break.
- **Level 2 (same failure point)**: use function name plus file name, not line numbers, because line numbers change in the commit that fixes the bug, the pin then fails, and it fails for a reason unrelated to the bug.
- **Level 3 (same mechanism)**: this level must state "which guard is missing"; if you cannot, you do not have a condition chain yet and cannot write level 3.

## Negative control

Its **purpose** is to prove the assertion does not also say "reproduced" for other failures. Four ways; pick one you can do now:

1. **Another bug's trace**: any other failure at hand; the assertion must be false for it.
2. **Another revert path**: the same contract failing under a different revert selector.
3. **Same symptom, another path**: the same `400` produced by another handler.
4. **Synthetic**: a call that must fail, e.g. wrong type or empty input; the assertion must be false for it.

**Build the control before the assertion is final**, because a control built afterwards will unconsciously pick an example that happens to be excluded.

## Red-green verification

- **Unfixed fails**: on a clean clone, with the pinned input, the assertion holds.
- **Fixed passes**: the same assertion does not hold.
- **Both sides must actually run, not be skipped**: skipped tests, compile failures and missing fixtures all look like passing.
- **The assertion reads the result independently of the bug's message**: if the assertion itself cites that message, it may hold on the fixed commit too, because the message still exists elsewhere.

## Making an unobservable failure observable

Silent errors, data corruption and numeric drift all need a readable result surface first:

- **Record once at the boundary**: take a reading before and after writing to disk, then compare.
- **Check**: compute a sum, count or hash, then compare with the expectation.
- **Use properties rather than values**: monotonicity, idempotence, conservation, and order invariance.
- **Do not change semantics**: added observation points must not change execution order or data shape, otherwise you reproduce the behaviour after adding the observation.

## What cannot be an assertion

- **Internal state**: writes the guessed mechanism into the premise.
- **Which function was called, which branch was taken**: that is the path, not the result.
- **Logs**: can be changed, downgraded or filtered, and are not an external promise.
- **Coverage**: says which line ran, not whether the result is right.
- **"No panic"**: that is "nothing happened", and any input that does nothing satisfies it.

## Criteria

- Can someone who does not know the mechanism decide reproduction from the assertion alone?
- Is the assertion false on the fixed commit?
- Is the negative control false?
- Does the fingerprint contain things that drift naturally, such as paths, times, addresses, line numbers?
- Does the assertion cite the bug's own message while using it as evidence of "reproduced"?
