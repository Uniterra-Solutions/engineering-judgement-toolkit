# Must not do: optimization traps that invalidate a claim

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

