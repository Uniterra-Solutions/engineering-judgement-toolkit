# Reversal: turning guards into constraints

Once the assertion is fixed, the remaining question is "what input reaches that result". The answer is usually not in searching but in reversing guard conditions, because readable code need not be run.

## Three objects of reversal

From the failure point upward, ask the same set of questions at each layer; there are only three kinds of thing being reversed:

| Object | Question | Example |
| --- | --- | --- |
| **value** | What range or relation must the incoming value satisfy | `idx` must be ≥ `len`, so `idx` must come from outside |
| **structure** | The shape of data: length, cardinality, required and optional fields, nesting depth | the body must be 8 MiB + 1 byte |
| **state** | Which state the system must be in before reaching here | the task must be `Retrying` and the retry count must have reached its limit |

Write one row per layer reversed: the guard's `path:line`, which way it must go, and therefore what the input must satisfy. That sequence is the condition chain, and its value is being checkable, not looking good.

## Catalogue of reversible predicates

| Form | To make it hold, input must satisfy | Trap |
| --- | --- | --- |
| `x > C` | integer: `x ≥ C+1`; float: `x > C` | units (ms versus s, bytes versus chars) |
| `x >= C` / `x <= C` | the boundary value itself is the solution | boundary values are often blocked by earlier guards |
| `x == C` | set `x` directly to C | `C` comes from configuration; read its default |
| `a <= x && x < b` | pick `a`, `b-1`, `(a+b)/2` | off-by-one between open and closed intervals |
| `len(s) > MAX` | `MAX+1` **bytes**; if characters are compared, pick multi-byte characters | UTF-8: one CJK character is 3 bytes, an emoji 4 bytes |
| `len(s) < N` (make it false) | `N` units | empty string and `null` are different branches |
| `a + b > C` | make the sum exceed `C`; if the type is bounded, use an overflow value | debug builds panic, release builds wrap, and both count as findings |
| `idx + n <= len` (make it false) | make the right side overflow, or make `n > len` | the overflow check itself may be the defect |
| `x % n == 0` | `x = k*n` | handling of negatives and 0 |
| `x as u8 == C` | `x = C + 256k` | truncation is a common guard bypass |
| float comparisons | `NaN` makes all comparisons false; `-0.0 == 0.0` | `NaN` is often that "matches nothing" path |
| bit mask `x & mask != 0` | set a bit inside the mask | arithmetic right shift of signed integers |
| one arm of `match` or `switch` | a value of that variant | can the variant be constructed from outside? |
| time comparison `t1 < t2` | a specific ordering, not a specific difference | TOCTOU: the window between check and use |

## The four structural boundaries

Besides value boundaries, shape has boundaries, and they are more easily missed:

1. **Empty**: `""`, `[]`, `{}`, `None`, or zero items.
2. **Single**: only one element, because many bugs appear only when there is "only one", e.g. deduplication, pairing and taking the maximum.
3. **Full**: exactly at the limit.
4. **One more**: one above the limit.

These four values together often walk most branches of a unit, at lower cost than sampling.

## Solving input from conditions

A condition chain is usually underdetermined, because there are more degrees of freedom than constraints; solve in this order:

1. **Fix the least free first**: enums, bounded integers, `bool` and required fields.
2. **Then pick boundaries**: do not pick middle values, because middle values pass checks that boundary values fail.
3. **Finally solve the coupled one**: e.g. for "the time difference must be less than X", freeze the clock rather than constructing a real delay.
4. **Verify immediately after solving**: feed the input into the assertion; if it does not hold, some row of the condition chain is wrong—go back and fix that row, do not add more inputs to force it.

## What to do when irreversible

Three fallbacks, in order:

- **Divide and conquer**: split the condition chain into reversible and irreversible segments; solve the reversible segment into concrete values first, so the irreversible space becomes much smaller (e.g. the hash input has only one undecided field left).
- **Use an equivalent condition**: for the irreversible segment, use a representative of the equivalence class. A hash need not be inverted, because if the guard compares "the first 4 bytes equal some value", those 4 bytes are an enumerable space.
- **Guided search**: treat the condition chain as fitness—how many guards were passed, how far from the failure point. This is when space declaration, seed and budget are needed, and try three seeds before increasing budget, because narrow spaces and flat fitness both look like "needs more runs".

## Reachability

Satisfiability is not reachability: all conditions hold but the path cannot be walked, because an earlier guard excluded it.

- **With a state machine, search the state graph directly**: enumerate `(state, event)` and BFS from the initial state to the failing state; that gives the shortest event sequence and is far more reliable than "try a few times".
- **Without a state machine, use the call graph**: BFS from entry points to the call path of the failure point; unreachable means dead code or blocked by a guard.
- **Unreachability has two conclusions**: either that state does not exist at all (the defect is elsewhere), or the guard blocking it is the defect, because it allows a state that should not be allowed.

## Commonly missed guards

- **Early return**: the `if ... { return }` lines at the top of a function, most easily skipped as boilerplate.
- **Validation layers**: schema, deserialization and whitelists.
- **Authorisation**: role, owner and tenant.
- **Cache**: the second run of the same input takes a different path from the first.
- **Feature flags and configuration defaults**: which way it goes when unset.
- **Initialisation order**: whether singletons, connection pools and registries are ready before the failure point.
- **Type width and encoding**: `u8` versus `usize`, bytes versus chars, and timezones.

## Anti-patterns

- **Reversing along a guessed mechanism**: you will bend the condition chain toward that guess.
- **Picking only middle values**: middle values pass all checks and reproduce nothing.
- **Treating "add more inputs to force it" as solving**: when the assertion does not hold, some row of the condition chain is wrong, not that there were too few inputs.
- **Skipping early returns**: the condition chain misses a segment, so the input never reaches the failure point.
- **Using sampling as the first move**: not reversing what can be reversed is using sampling to solve a problem with an analytic solution.
- **Answering only reachability or only satisfiability**: reproduction needs both.
