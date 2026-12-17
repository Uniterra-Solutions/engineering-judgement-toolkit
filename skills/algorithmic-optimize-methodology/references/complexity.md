# Replace the cost function: recognise order, reduce order, and when not to reduce order

Order reduction is the most expensive and most effective technique, because its gain grows with n; it is also the least often actually done, because most so-called "optimization" only lowers a constant on the same curve and then claims it is fixed.

## First recognise the scale parameter

Three questions; if you cannot answer them, you have not started:

1. **What is growing?** Number of elements, bit length, number of nodes, number of requests, or number of round trips; not a proxy such as "number of files".
2. **Where does it come from?** User input, the number of rows in a database, or the number of messages in a time window. The source decides whether it can run away.
3. **What is the upper bound?** n always below 32 and n reaching 10⁹ are two completely different engineering problems.

**The scale parameter is often not the one you think.** In a function that "processes a hundred thousand rows", the real cost may be opening a database connection per row, so the scale parameter is the number of connections, not rows, and the order-reducing move is batching, not a different sorting algorithm.

## Determining the order

**Two-point method**: measure n and 4n and look at the time ratio.

| Ratio | Order | Explanation |
| --- | --- | --- |
| About 4 | `O(n)` | Linear |
| About 4 but slightly higher | `O(n log n)` | Sorting-like; the log factor is not visible at small n |
| About 16 | `O(n²)` | Double loop, all-pairs comparison |
| About 64 | `O(n³)` | Triple loop, matrix multiplication |
| Almost unchanged | `O(1)` or `O(log n)` | Or a huge fixed cost hides it |
| Non-monotonic | Constants are changing | Usually a cache stair-step, see below |

**Watch for steps**: a curve that looks `O(n²)` may actually be linear, losing a level each time it exceeds L2. Measure more points (n, 2n, 4n, 8n) to see whether the slope changed or it is a staircase.

**Average and worst case of a hash table**: average `O(1)` relies on a uniform hash function and a controlled load factor, while the worst case is `O(n)`. Systems whose keys are chosen by external input must consider this worst case: hash flooding from predictable keys.

## Four sources of `O(n²)`

`O(n²)` almost always comes from one of these four things, so treating the cause is faster than swapping algorithms:

| Source | Symptom | Replacement |
| --- | --- | --- |
| **Repeated scanning** | Scanning the array again for every element | Index (hash or sort plus binary search), inverted index |
| **Repeated computation** | The same subcomputation is done many times in different loops | Prefix sum, memoization, or hoisting an invariant out of the loop |
| **All-pairs comparison** | Checking pairs two by two | Two pointers after sorting, hash grouping, bitset |
| **Overlapping subproblems** | Recursion expands exponentially | DP with memoization, or state compression |

**Prefix sums and differences**: many range queries and few updates means prefix sum; many range modifications and few queries means a difference array; both many means a Fenwick tree or segment tree. Choose the wrong direction and you build something "faster" that is still O(n) each time.

**Monotonicity check**: sliding window and two pointers hold only when "expanding the window only makes the condition harder to satisfy". Forcing a sliding window on a non-monotone condition gives an answer that is occasionally correct, which is the most expensive kind of bug because it runs fast and the test data often passes.

## Amortized versus worst case

- **Amortized `O(1)`** (appending to a dynamic array) holds because an expensive operation pays off later cheap ones. It is true for total throughput but a lie for the **single-operation latency cap**, because that relocation is a spike.
- **When there is a latency SLO, look at the worst case, not the amortized case**; either reserve in advance, or chunk (deque, chunked list).
- **The cost of incremental is drift**: maintaining an incremental aggregate adds a second copy of data that can differ from the real state, so you must answer "when does it become inaccurate, and how do we rebuild it when it does".

## Three conditions for DP

- **Optimal substructure**: the global optimum is composed of the optima of subproblems; it holds only if you can write the recurrence.
- **Overlapping subproblems**: the same subproblem is solved many times; without overlap it is just divide and conquer, and memoization only wastes memory.
- **State can be compressed**: the number of states times the cost per state must be smaller than the original problem; when the state space explodes, DP is not order reduction, just a different kind of slow.

**Space compression**: when only the previous row or previous layer is needed, do not keep the whole table (rolling array). This often turns "not enough memory" directly into "it runs".

**DP criterion**: can you say in one sentence what `dp[i]` means? A DP you cannot explain is copied.

## Pruning

- **Only prune with a lower bound**: compute the "best possible remaining cost" for each branch and discard the whole subtree when it exceeds the current best solution; without a computable lower bound, pruning is guessing.
- **Sort then stop early**: handle the most promising branch first (a greedy initial solution); the earlier the optimum appears, the more gets pruned.
- **The cost of early exit**: it changes the semantics of "scan everything", and parallelism, streaming and auditing all break because of it, so first confirm the semantics allow it.

## Approximation: trade an error bound for cost

Approximation is not "close enough"; it is **an explicit error bound plus the distribution where it fails**.

| Technique | Error | Failure condition |
| --- | --- | --- |
| Sampling count | Relative error about `1/√k`, k is sample count | Skewed distribution; small groups are never sampled |
| Bloom filter | False positive rate about `(1 - e^{-kn/m})^k`, k hashes, m bits, n elements | Deletion is needed; the approximate number of duplicates is needed |
| HyperLogLog | Standard error about `1.04/√m`, m registers | Exact values are needed for small cardinalities |
| Sampling sort or quantile | Quantile error shrinks with the sample | Tail quantiles (p99.9) need a huge sample |
| Reduced precision (fp32, fp16, fixed point) | Error accumulates at every step | Long accumulation, large dynamic range, or values near a threshold |

**How to write an error bound**: "On a uniform distribution of ten thousand elements, the error is below 2%." If you cannot write that sentence, you are not yet entitled to call it acceptable.

## When not to reduce order

- **n has a hard, small upper bound**: `O(n²)` with n ≤ 32 beats a hash table, because allocation and hashing cost more than a linear scan.
- **Constants dominate**: an `O(n)` implementation that misses cache on every operation loses to an `O(n log n)` implementation with a good layout, so measure first.
- **Implementation cost exceeds the gain**: a batch that runs once a year and goes from 40 minutes to 4 minutes is not worth three days of work and a new bug.
- **Correctness risk**: order reduction often changes boundary behaviour, e.g. ordering, stability and duplicate elements; without differential tests you are not ready.

## Anti-patterns

- **"It's O(1), so it's fast"**: this ignores constants, since hashing itself may cost more than scanning the first few elements linearly.
- **Micro-optimizing the big-O**: unrolling the inner loop of `O(n²)` does not change the slope.
- **Reducing order with parallelism**: the core count is a constant, while the slope is a constant times n².
- **Looking only at the average n**: with a skewed distribution, cost is decided by the worst element.
- **Treating an architecture problem as an algorithm problem**: if the cost is a network crossing on every call, no algorithm will make it fast.
