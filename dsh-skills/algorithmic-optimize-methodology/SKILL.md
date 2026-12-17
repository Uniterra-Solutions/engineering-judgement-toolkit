---
name: algorithmic-optimize-methodology
description: "Replace the cost function rather than making code faster: first identify the real scale parameter and the kind of cost (work, constants, movement), then choose a technique you can name—order reduction, amortization, a different data structure, pruning, or vectorization—and use a scale curve to prove that a curve, not a single number, was replaced. Use when a computation is too slow, too expensive, or uses too much memory."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.1.0"
  tags: "performance, algorithms, complexity, data-structures, measurement"
  related-skills: "architecture-design-methodology, search-based-crash-reproduction"
---

# Algorithmic Optimization Methodology

Optimization is not making code faster; it is **replacing the cost function**. Doing the same thing in n seconds and in log n seconds is not two points on the same curve. Halving a constant only shifts the same curve down. Someone who cannot tell these two apart will tune a parameter where they needed to replace a curve.

## Terms used here

- **cost function**: maps the input size to the actual work. It has three addends: **work** (the number of operations the algorithm determines), **constants** (how expensive each operation is, e.g. cache, branches and configuration), and **movement** (moving data, e.g. memory, disk and network).
- **scale parameter**: the quantity that actually drives cost. It is not "number of files" but number of elements, bit length, round trips, and number of nodes.
- **hotspot**: the call path that accounts for most of the total cost. Optimization outside the hotspot is only rhetoric.
- **scale curve**: the measured relationship between cost and size, with at least two size points; a single-point measurement only answers "how fast is it now".
- **negative control**: proof that the measuring instrument can distinguish differences, done by running the same code twice and checking whether the variation is smaller than the effect you want to detect.

## Context

Before touching anything, measure three things clearly.

1. **The current curve**: measure at n and at 4n at least, because this decides which kind of problem you face—slow constants (the ratio between the two points stays the same) or a worse complexity class (the ratio explodes).
2. **How large the size will get**: the upper bound on n decides whether order reduction is worthwhile. If n never exceeds 32, an `O(n²)` double loop will beat the allocation cost of a hash table.
3. **The basis for correctness**: existing tests, invariants, and a reference implementation for differential comparison. Optimization most easily breaks boundaries, and boundaries usually have no tests.

Also confirm: can the data be rearranged (layout optimization needs it), can multiple cores or SIMD be used, and what is the memory budget.

## Goal

Deliver four artefacts:

1. **A new scale curve**, not merely "it got faster". It must be nameable as `O(n log n)`, `O(n)`, `O(n/64)`.
2. **Every change corresponds to a named technique**. If you cannot name the technique, you probably tuned a parameter rather than changing the structure.
3. **Correctness**: the same inputs produce the same outputs, and any difference (approximation, precision, ordering) is proved acceptable rather than ignored.
4. **Reconciliation**: what memory, I/O and parallelism each paid. Work going down while movement goes up often just changes who is paying.

## Three main lines

| Line | Symptom | Move |
| --- | --- | --- |
| **Reduce order** | 4n takes more than 10 times as long as n | Change the algorithm or data structure so the shape of the curve changes |
| **Reduce constants** | Ratio is normal but every unit is expensive | Layout, branches, configuration and vectorization; the curve is unchanged, everything shifts down |
| **Reduce movement** | Time is spent waiting: memory miss, syscall, network round trip | Batching, prefetch, compressed representation, and moving computation next to the data |

This order is not a preference; it is economics: the gain from order reduction grows with n, the gain from constant reduction is fixed, and the gain from movement reduction depends on distance. So if n will grow, reduce order first; once n hits its ceiling, talk about constants.

## Technique catalogue

### Reduce order

| Technique | When it holds | When it fails |
| --- | --- | --- |
| **An index instead of a scan**: hash table, B-tree, inverted index | Queries outnumber inserts, and keys are comparable or hashable | Every query uses a different key and only once, because building the index costs more than scanning |
| **Sorting buys structure**: sort first, then use two pointers or binary search | Data is already sorted, or the sort pays off repeatedly | Only one query |
| **Sliding window or two pointers** instead of a double loop | The condition is monotone over the interval: adding an element only makes it harder to satisfy | The condition is not monotone; sliding needs undo, or use a segment tree |
| **Prefix sum or prefix product** | Many range queries and no updates | There are updates; use a Fenwick tree or segment tree |
| **Segment tree or Fenwick** | Range queries and point updates interleave | Only a few queries; a direct scan is enough |
| **Difference array** | Many range additions, evaluated once at the end | Queries are needed in between |
| **Monotonic stack or monotonic queue** | Finding the "next greater" or a sliding-window extremum | Arbitrary ranges are needed; use a sparse table |
| **Coordinate compression** | The value domain is huge but only a few distinct values exist | The value domain is already small |
| **Divide and conquer** (merge sort, CDQ, quickselect) | The problem splits into non-overlapping subproblems and merging is cheap | Merging costs more than computing |
| **DP with memoization** | Subproblems repeat and can be derived from solved subproblems | State space is the same order as the input, so nothing is saved |
| **Greedy with sorting** (interval scheduling, Huffman) | Exchange argument or optimal substructure can be proved | Greedy cannot find the global optimum; use DP or LP |
| **Union-find** | Dynamic connectivity, offline merging | Splits are needed, i.e. operations are not reversible |

### Amortization and preprocessing

| Technique | Condition | Cost |
| --- | --- | --- |
| **Precomputation** (build a table, scan once in advance) | The same data is queried many times | Cold start is slower, memory rises |
| **Memoization** | Pure function, finite parameter domain, high repeat rate | Cache invalidation and memory growth, and an impure function returns wrong answers |
| **Incremental update** | Input changes only slightly | Needs an extra aggregate structure, which easily drifts from the real state |
| **Lazy evaluation** | Most results are never used | Harder to debug, peak memory unpredictable |
| **Amortized analysis** (dynamic array, O(1) amortized) | An expensive operation "pays off" later cheap operations | A single worst case is still expensive, so it does not apply under a latency cap |

### Data structures and layout

| Technique | When to use | Trap |
| --- | --- | --- |
| **Contiguous array instead of linked list** | Traversal outnumbers insertion | Insertion in the middle gets expensive; use a gap buffer or chunking |
| **AoS versus SoA** | SoA when scanning only a few fields; AoS when using whole records together | Cross-field queries pull in more cache lines |
| **Open addressing versus chaining** | High load factor, many queries | Deletion needs tombstones |
| **Bitset** | Dense booleans and set operations | Wasteful when sparse; use a Roaring bitmap |
| **Arena or slab allocation** | Many small objects with the same lifetime | Growth requires relocation, invalidating pointers |
| **Ring buffer** | Bounded stream and log | Overwrites must handle the reader |
| **Structured sort key** (compress several comparisons into one) | Comparison is expensive, e.g. strings and composite objects | Needs extra space |

### Narrow the input domain and prune

- **Sparse representation**: when most entries are zero, store only the non-zero part, e.g. CSR and sparse vectors.
- **Quantization and bit packing**: replace floats with integer or fixed-point domains, and use just enough bit width (`u8` rather than `usize`).
- **Branch and bound**: with a computable lower bound, prune the whole subtree.
- **Early exit**: return on a hit, but first confirm the semantics allow it and that it does not change observable results.
- **Approximation**: sampling, Bloom filter, LSH, HyperLogLog all trade cost for an error bound, so the error bound and the distribution where it fails must be written down.

### Parallelism and vectorization

| Technique | Condition | Failure condition |
| --- | --- | --- |
| **Divide and conquer or map-reduce** | Subtasks are independent and merging is cheap | Global dependency, or merging costs more than computing |
| **Pipeline** | Stages can overlap | Uneven stage lengths, because the slowest stage sets throughput |
| **SIMD or automatic vectorization** | Data is contiguous, no branches, no cross-element dependency | Gathers, branches, or uncertain aliasing |
| **Branchless style** | Branches are hard to predict, e.g. random conditions | Slower when branches are highly predictable |
| **Avoid false sharing** | Multiple threads write different variables | Excessive padding wastes memory |

**Parallelism does not change complexity.** Running an `O(n²)` algorithm on 16 cores is still `O(n²)`; only the constant is divided by 16 and the slope is unchanged, so it returns to square one once n grows.

## Three detail files

- **`references/complexity.md`**: how to recognise the real scale parameter, measure order with two and four points, the four sources of `O(n²)` and how to replace each, amortized versus worst case, the three conditions for DP, pruning, error bounds for approximation algorithms, and when not to reduce order.
- **`references/structures.md`**: how to reduce constants—cache levels and the 64-byte cache line, pointer chasing, AoS and SoA, allocation and arenas, the three knobs of a hash table, bitsets and compressed representations, and the shapes that make automatic vectorization succeed.
- **`references/measure.md`**: making "faster" checkable—scale curves, finding the hotspot (including looking one layer down), statistics and negative controls, separating waiting from computing, seven false victories, and the table of where the cost moved.

## Measurement and proof

- **A curve needs at least two points**: n and 4n. Time multiplied by 2 is linear, by 4 is `n log n` or linear with a changing constant, by 16 is quadratic. A single-point measurement only answers "how fast is it now".
- **Same machine, same input, warmup, median**: the first run includes loading and JIT, and the mean is dragged by the tail.
- **Negative control**: run the same code twice and see how large the variation is; if the variation exceeds the effect you want to detect, the measurement is invalid.
- **Look at the worst case**: fast on average does not mean fast at p99; with a skewed data distribution, the average is only self-comfort.
- **Report the curve, not the speedup**: "2.3 times faster" can become "4 times slower" after n grows tenfold.
- **Reconcile every axis**: latency, throughput, memory, number of I/O operations and correctness. If a win on one axis is paid for on another, write that down.

## Criteria

- Can you name the new cost function? If not, you only measured a number.
- What is the scale parameter, and how large will it grow?
- What is the worst case for this technique, and can that case occur?
- How is correctness proved? Where is the error bound for an approximation algorithm?
- Where did the cost move: time for space, CPU for I/O, or latency for throughput?
- Is the hotspot really on this path?

## Must not do

| Must not do | Reason |
| --- | --- |
| Claim speed without measuring | When the change is the same order as noise, "faster" is just regression to the mean |
| Measure a single size point | It cannot distinguish a replaced curve from a shaved constant |
| Hide the tail behind an average | p99 is the user's experience; the average is for slides |
| Call it "optimization" while moving the cost elsewhere | Trading memory for time is still a trade; say who pays |
| Work outside the hotspot | It reads as diligent but has no effect on total cost |
| Mask an algorithmic problem with parallelism | The slope is unchanged, so it returns to square one once cores are exhausted |
| Use a cache without an invalidation condition | A cache is the optimization most likely to produce wrong answers |
| Tune the constant of an `O(n²)` algorithm until it runs | That is deferred payment, not payment |

## Five special cases

- **Cost is in I/O or network**: algorithmic optimization does nothing; what is needed is batching, prefetch, and moving computation next to the data.
- **n is small and will never grow**: constants and cache behaviour dominate; asymptotics are meaningless, and readability is worth more than complexity.
- **Exact results are required**: approximation does not apply unless the error bound can be proved and the error falls within tolerance.
- **The compiler has already optimized**: manual unrolling and manual vectorization often do nothing; look at the assembly the compiler produced before touching anything.
- **The data distribution is unknown**: measure once with production samples or a worst-case distribution, otherwise you optimize synthetic input.

## Self-check

- A scale curve with at least two points, both before and after the change.
- Every change can name its technique and its new cost function.
- A negative control was done and the variation is smaller than the gain.
- The worst case (worst input or worst distribution) was measured or is at least bounded.
- The costs in memory, I/O and parallelism are written down.
- Correctness rests on tests, invariants, or an error bound.
