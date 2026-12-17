# Falling back to search: irreversible segments and guided search

## When to fall back to search

When some segment of the condition chain is irreversible or unreadable:

- the internals of hash, encryption, signature and serialization formats;
- external state: time, randomness, and other services;
- a dependency with no source code;
- data a guard depends on that only exists at runtime.

Before falling back, finish the part that can be reversed, because it usually shrinks the space by an order of magnitude. Order the remainder by cost: enumerate (small space), bounded sampling (large space, shallow path), then guided search (long path). Space, seed and budget matter only for sampling, so they appear here, not up front.

## What to do when irreversible

Three fallbacks, in order:

- **Divide and conquer**: split the condition chain into reversible and irreversible segments; solve the reversible segment into concrete values first, so the irreversible space becomes much smaller (e.g. the hash input has only one undecided field left).
- **Use an equivalent condition**: for the irreversible segment, use a representative of the equivalence class. A hash need not be inverted, because if the guard compares "the first 4 bytes equal some value", those 4 bytes are an enumerable space.
- **Guided search**: treat the condition chain as fitness—how many guards were passed, how far from the failure point. This is when space declaration, seed and budget are needed, and try three seeds before increasing budget, because narrow spaces and flat fitness both look like "needs more runs".

