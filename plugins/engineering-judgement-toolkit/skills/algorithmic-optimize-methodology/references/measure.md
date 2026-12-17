# Measurement and reconciliation: turn "faster" into a checkable sentence

The first product of optimization is not faster code but a **measuring instrument that can distinguish differences**; without it, every change can be explained as a victory.

## Scale curve

- **At least two points, preferably four** (n, 2n, 4n, 8n). Two points only separate "linear" from "nonlinear", while four points reveal slope and steps.
- **Reading the two-point method**: 4n taking about 4 times as long is linear, about 16 times is quadratic, about 8 times is `n log n`.
- **log-log slope is steadier than a ratio**: slope about 1 is linear, about 2 is quadratic; fit it with a small script, do not eyeball it.
- **Report the curve with the change**: reporting only "2.3 times faster" can become "4 times slower" after n grows tenfold.

## Finding the hotspot

| Layer | Tool type | What to look at |
| --- | --- | --- |
| Language | sampling profiler (`perf record`, `py-spy`, `pprof`) | Which function consumes time; watch names after inlining |
| Flamegraph | flamegraph | Width is share; look only at the widest bars, do not try to understand all of it |
| System calls | `strace` or `dtrace` | Count matters more than time, because ten thousand small `write` calls are the hole |
| Allocation | allocator profiling | Number and size distribution of allocations; many small objects means an arena |
| Hardware | `perf stat` (cache miss, branch miss, IPC) | Decide whether it is waiting on memory or on instructions |

**When the hotspot is not visible at the language layer, look one layer down**: native extension, FFI, syscall or GPU. The language profiler attributes the time to the "call external" line.

## Statistics

- **Warmup**: the first few runs include loading, JIT and page mapping, so discard them.
- **Repetition**: at least 5 to 10 runs, take the **median**, because the mean is dragged by the tail.
- **Look at the distribution**: two versions whose p10 to p90 overlap differ only within noise.
- **Coefficient of variation (CV) ceiling**: a measurement with `stdev/mean` above about 5% cannot be a conclusion, only a direction.
- **Fix the environment**: CPU frequency, container CPU quota, background load and CPU affinity. Cross-machine comparisons are meaningless.

- **Look at the worst case**: fast on average does not mean fast at p99; with a skewed data distribution, the average is only self-comfort.

## Negative control (A/A test)

Run the same code twice and get two numbers; **their gap is your resolution**.

- When the variation exceeds the effect you want to detect, the measurement is invalid; increase the sample or stabilise the environment first, do not change the code.
- Do the negative control on the same day and the same machine as the real comparison, because yesterday versus today includes environmental drift.
- Only talk about "A is faster than B" after **proving the instrument can distinguish differences**.

## Separate waiting from computing

Wall time equals CPU time plus waiting, and waiting comes from I/O, locks, GC and scheduling.

- Measure the two separately first, otherwise you optimize code that is not even running.
- **When waiting dominates, algorithmic optimization does nothing**: what is needed is batching, prefetch, fewer round trips, or moving computation next to the data.
- Low IPC and high cache misses in `perf stat` mean waiting on memory; high IPC but long time means it is really computing.

## Seven common false victories

| Illusion | Why it looks fast | How to rule it out |
| --- | --- | --- |
| Data happens to be sorted | Early exit in sorting or indexing is triggered | Run once with random and once with reverse order |
| The cache is warm | The second run uses the same input | Clear the cache before each run, or use a different process |
| The compiler deleted the computation | The result is unused, so the whole block is optimized away | Feed the result into a sink: print, accumulate, or write a file |
| The sample is too small | Fixed cost is amortized into "very fast" | Measure at realistic scale |
| Only the mean was measured | The tail is averaged away | Report p50, p95 and p99 |
| Parallelism was not counted | Single-thread is faster but multi-core throughput is unchanged | Measure total throughput and core utilisation |
| OS page cache | Reading the file a second time never touches disk | Measure cold start, or use `O_DIRECT` and a new process |

## Reconciliation: where did the cost move

- **Reconcile every axis**: latency, throughput, memory, number of I/O operations and correctness. If a win on one axis is paid for on another, write that down.

Every "faster" must be asked one question: **where is the price paid**.

| You won | Usually by | Cost |
| --- | --- | --- |
| Time | Memory (cache, precomputation, index) | Memory growth, GC pressure |
| Latency | Throughput (batching, merging requests) | Worse tail latency |
| CPU | I/O (write one more copy, read one more time) | Disk and bandwidth |
| Single-thread speed | Readability, portability | Maintenance cost |
| Accuracy | Speed (approximation) | Error bound and the distribution where it fails |

**Writing down the cost is not politeness; it is part of correctness**: an optimization without reconciliation means the next person spends the time you saved on something more expensive.

## Regression detection

- **Put baselines in version control**: numbers, environment and commands together, otherwise nobody knows whether that run regressed.
- **Thresholds must be at least as large as noise**: when CV is 5%, treating "3% slower" as a regression only produces noise alerts.
- **Same machine, same process mode**: shared CI runners are not suitable for latency conclusions.

## Criteria

- How many points are on the curve? One point has not proved that a curve was replaced.
- What is the gap of the negative control? When it exceeds the gain, the conclusion is void.
- Was the hotspot measured or guessed?
- Are waiting and computing separated?
- For every gain, in which column is the cost written?
