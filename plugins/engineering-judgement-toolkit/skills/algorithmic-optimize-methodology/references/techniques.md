# Technique catalogue: named moves and when each holds

## Reduce order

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

## Amortization and preprocessing

| Technique | Condition | Cost |
| --- | --- | --- |
| **Precomputation** (build a table, scan once in advance) | The same data is queried many times | Cold start is slower, memory rises |
| **Memoization** | Pure function, finite parameter domain, high repeat rate | Cache invalidation and memory growth, and an impure function returns wrong answers |
| **Incremental update** | Input changes only slightly | Needs an extra aggregate structure, which easily drifts from the real state |
| **Lazy evaluation** | Most results are never used | Harder to debug, peak memory unpredictable |
| **Amortized analysis** (dynamic array, O(1) amortized) | An expensive operation "pays off" later cheap operations | A single worst case is still expensive, so it does not apply under a latency cap |

## Data structures and layout

| Technique | When to use | Trap |
| --- | --- | --- |
| **Contiguous array instead of linked list** | Traversal outnumbers insertion | Insertion in the middle gets expensive; use a gap buffer or chunking |
| **AoS versus SoA** | SoA when scanning only a few fields; AoS when using whole records together | Cross-field queries pull in more cache lines |
| **Open addressing versus chaining** | High load factor, many queries | Deletion needs tombstones |
| **Bitset** | Dense booleans and set operations | Wasteful when sparse; use a Roaring bitmap |
| **Arena or slab allocation** | Many small objects with the same lifetime | Growth requires relocation, invalidating pointers |
| **Ring buffer** | Bounded stream and log | Overwrites must handle the reader |
| **Structured sort key** (compress several comparisons into one) | Comparison is expensive, e.g. strings and composite objects | Needs extra space |

## Narrow the input domain and prune

- **Sparse representation**: when most entries are zero, store only the non-zero part, e.g. CSR and sparse vectors.
- **Quantization and bit packing**: replace floats with integer or fixed-point domains, and use just enough bit width (`u8` rather than `usize`).
- **Branch and bound**: with a computable lower bound, prune the whole subtree.
- **Early exit**: return on a hit, but first confirm the semantics allow it and that it does not change observable results.
- **Approximation**: sampling, Bloom filter, LSH, HyperLogLog all trade cost for an error bound, so the error bound and the distribution where it fails must be written down.

## Parallelism and vectorization

| Technique | Condition | Failure condition |
| --- | --- | --- |
| **Divide and conquer or map-reduce** | Subtasks are independent and merging is cheap | Global dependency, or merging costs more than computing |
| **Pipeline** | Stages can overlap | Uneven stage lengths, because the slowest stage sets throughput |
| **SIMD or automatic vectorization** | Data is contiguous, no branches, no cross-element dependency | Gathers, branches, or uncertain aliasing |
| **Branchless style** | Branches are hard to predict, e.g. random conditions | Slower when branches are highly predictable |
| **Avoid false sharing** | Multiple threads write different variables | Excessive padding wastes memory |

**Parallelism does not change complexity.** Running an `O(n²)` algorithm on 16 cores is still `O(n²)`; only the constant is divided by 16 and the slope is unchanged, so it returns to square one once n grows.

