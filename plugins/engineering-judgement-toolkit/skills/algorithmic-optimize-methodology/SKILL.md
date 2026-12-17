---
name: algorithmic-optimize-methodology
description: "Replace the cost function rather than making code faster: first identify the real scale parameter and the kind of cost (work, constants, movement), then choose a technique you can name—order reduction, amortization, a different data structure, pruning, or vectorization—and use a scale curve to prove that a curve, not a single number, was replaced. Use when a computation is too slow, too expensive, or uses too much memory."
license: MIT
compatibility: "Cross-platform (Linux, macOS, Windows); requires only an Agent Skills-compatible host."
metadata:
  author: "Tsz Kin Lai (LaiTszKin), Hermes Agent"
  version: "1.2.0"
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

## Fast path

1. **Measure before touching code**: fix the scale parameter and take a scale curve at n and 4n, with a negative control; see `references/measure.md`. Check whether waiting, not computing, dominates before picking a line.
2. **Pick the line and name the technique** from the catalogue in `references/techniques.md`; use `references/complexity.md` for order reduction, `references/structures.md` for constants and layout. If a picked technique's condition does not hold, it will fail—choose another.
3. **Change one structure at a time**, keep correctness as a proof, and reconcile where the cost moved.
4. **Measure again** on the same machine and input, and report the new curve and the reconciled axes.

## Reference routing

| Read | When |
| --- | --- |
| `references/complexity.md` | When reducing order or choosing DP, pruning or approximation: scale parameter, order detection, `O(n²)` sources, amortized vs worst case, DP, pruning, approximation bounds and when not to reduce order. |
| `references/structures.md` | When reducing constants: cache levels, pointer chasing, AoS/SoA, allocation, hash-table knobs, bitsets, SIMD-friendly shapes and layout cases to leave alone. |
| `references/techniques.md` | When choosing a technique: order-reduction, amortization/preprocessing, data-structure/layout, domain-pruning and parallelism techniques with when each holds and fails. |
| `references/measure.md` | Before and after each change: scale curves, hotspot, statistics, negative control, waiting vs computing, false victories, reconciliation and regression detection. |
| `references/pitfalls.md` | Before making or reporting a change: prohibited shortcuts and why each invalidates the claim. |
| `references/checklist.md` | Before handing over the result: overall criteria and final self-check. |

## Hard invariants

- Never claim speed without measuring, measure a single size point, hide the tail behind an average, or work outside the hotspot.
- Never mask an algorithmic problem with parallelism, use a cache without an invalidation condition, or tune the constant of an `O(n²)` algorithm.
- Never call moving the cost elsewhere "optimization" without saying who pays.

Full table and reasons: `references/pitfalls.md`.

## Five special cases

- **Cost is in I/O or network**: algorithmic optimization does nothing; what is needed is batching, prefetch, and moving computation next to the data.
- **n is small and will never grow**: constants and cache behaviour dominate; asymptotics are meaningless, and readability is worth more than complexity.
- **Exact results are required**: approximation does not apply unless the error bound can be proved and the error falls within tolerance.
- **The compiler has already optimized**: manual unrolling and manual vectorization often do nothing; look at the assembly the compiler produced before touching anything.
- **The data distribution is unknown**: measure once with production samples or a worst-case distribution, otherwise you optimize synthetic input.
