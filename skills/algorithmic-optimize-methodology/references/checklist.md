# Acceptance criteria and self-check

- Can you name the new cost function? If not, you only measured a number.
- What is the scale parameter, and how large will it grow?
- What is the worst case for this technique, and can that case occur?
- How is correctness proved? Where is the error bound for an approximation algorithm?
- Where did the cost move: time for space, CPU for I/O, or latency for throughput?
- Is the hotspot really on this path?


## Self-check

- A scale curve with at least two points, both before and after the change.
- Every change can name its technique and its new cost function.
- A negative control was done and the variation is smaller than the gain.
- The worst case (worst input or worst distribution) was measured or is at least bounded.
- The costs in memory, I/O and parallelism are written down.
- Correctness rests on tests, invariants, or an error bound.
