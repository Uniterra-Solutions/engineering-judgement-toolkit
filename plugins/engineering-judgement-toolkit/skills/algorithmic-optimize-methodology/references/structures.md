# Layout and data structures: concrete ways to reduce constants

On the same order curve, constants can differ by an order of magnitude, and the difference almost always comes from the same thing: **where the data sits, and how many steps it takes to reach it**.

## Build a sense of scale first

| Level | Approximate capacity | Hit cost | Miss cost |
| --- | --- | --- | --- |
| registers | tens of words | 0 | — |
| L1 | 32 to 64 KB | about 4 cycles | — |
| L2 | 256 KB to 1 MB | about 12 cycles | — |
| L3 | several MB to tens of MB | about 40 cycles | — |
| main memory | GB | — | about 100 to 300 cycles |
| disk or network | — | — | 10⁵ to 10⁶ cycles |

**A cache line is 64 bytes.** When you fetch a `u64`, what actually moves is 8 of them, so "how big each record is" decides constants more than "how many records there are".

The corollary: walking the same data twice is cheaper than walking it once while missing every step; and walking twice beats one missing walk only when the second walk is still in cache.

## Pointer chasing

- **Linked lists, trees, and objects wrapped in `Box` or `Rc`**: every `next` is a possible miss and cannot be prefetched, because the address is only known from the previous node.
- **Array plus index**: addresses can be computed, prefetched and vectorized. Almost every legend about "`Vec` is ten times faster than `LinkedList`" comes from here.
- **When insertion must happen in the middle**: use a gap buffer, chunked array or B-tree, not a linked list.
- **Legitimate uses of pointer chasing**: data too large to relocate, e.g. nodes of varying sizes and lifetimes.

## AoS and SoA

```text
AoS: [x0 y0 z0][x1 y1 z1][x2 y2 z2]        // good when whole records are used together
SoA: [x0 x1 x2 …][y0 y1 y2 …][z0 z1 z2 …]  // good when scanning only one field
```

- **Use SoA for scans that read only one or two fields**: one cache line brings in 8 useful values instead of 2.
- **Use AoS when processing whole objects together**: one fewer address computation and one fewer allocation.
- **Split hot and cold**: put fields used every time apart from fields used only on the error path, because error-handling fields should not occupy hot-path cache lines.

## Allocation is a hidden cost

- **Every `malloc`, `Box::new`, or growth of `Vec::push`** may cost at the syscall level, e.g. arena boundaries and page mapping.
- **Arena, slab or pool**: allocate and free small objects with the same lifetime together; the cost is "cannot free individually", so confirm the semantics allow it.
- **`reserve` in advance**: when the upper bound is known, allocate once to avoid relocation on growth, which is the spike of amortized `O(1)`.
- **Look at the allocator for allocation hotspots**: when `malloc` is a large share, changing the data structure is often more effective than changing the allocator.

## Three knobs of a hash table

| Knob | Choice | Effect |
| --- | --- | --- |
| load factor | 0.5 to 0.7 (open addressing) | Probing length explodes above 0.8 |
| collision handling | open addressing (cache-friendly) or chaining (deletion-friendly) | Open addressing needs tombstones for deletion and degrades over time |
| hash function | fast and uniformly distributed (SipHash, xxHash, FxHash) | Too simple invites hash-flooding attacks; too slow loses to a linear scan |

- **Knowing the key source decides the hash function**: cheap for internal integer keys, collision-resistant for external string keys, otherwise the worst-case `O(n)` can be triggered.
- **Do not hash small tables**: below n = 8 to 16, a linear scan is faster because hashing and pointer chasing cost more than 8 comparisons.

## Bitsets and compressed representations

- **Dense booleans** (existence, deduplication, set operations) use a bitset: one word does 64 tests, and intersection is `AND`.
- **Sparse cases** use a Roaring bitmap or sorted array, because a bitset turns memory into garbage when sparse.
- **Integer sequences** use varint or delta encoding: compression ratios for timestamps and increasing IDs often exceed 10 times; the cost is decoding on random access.
- **Quantization**: replace `f64` with `u8`, `u16` or fixed point, directly halving or quartering memory bandwidth, provided the value domain and precision have been proved.

## SIMD-friendly shapes

Common reasons automatic vectorization fails, ordered by frequency:

1. **A branch inside the loop**, especially an unpredictable one. Split into two loops, or partition first.
2. **Uncertain aliasing**, i.e. two pointers may point to the same block. Use a type or language mechanism that expresses "non-overlapping".
3. **Cross-element dependency**, e.g. the previous result feeds the next. Change to two phases: compute local sums first, then prefixes.
4. **Gather**, i.e. jumping by index to fetch. Rearrange data into contiguous order: sort first, then scan.

**Sort then scan** is often an order of magnitude faster than "fetch by index", even with the extra sort.

## Four cases where layout should not be touched

- **Data is smaller than one cache page**: layout optimization has nothing to optimize.
- **The compiler or runtime already handled it**: JIT and managed runtime object layout is outside your control; forcing changes is usually futile.
- **Readability and portability would break**: hand-written alignment and padding fail on different platforms, so first confirm this path is really the hotspot.
- **Cross-language boundaries**: layout changes at FFI or serialization boundaries are eaten by conversion cost.

## Criteria

- On the hotspot path, is each data access a computed address or pointer chasing?
- Of the data brought in by one cache line, what fraction is actually used?
- Is allocation on the hot path? Can it be done once in advance?
- Does this path have branches? Are those branches predictable?
- After the change, how much did memory use rise, and who pays for it?
