# Reachability and satisfiability

## Answer reachability and satisfiability separately

- **Satisfiable but unreachable**: the condition can hold but an earlier guard excludes it. That is not this path—either take another path, or that guard itself is the defect.
- **Reachable but unsatisfiable**: the path can be walked but some segment of the condition chain cannot be achieved under legal input. That bug needs an illegal state, and that fact is itself a finding.
- **Both hold** and it is a reproduction.

## Reachability

Satisfiability is not reachability: all conditions hold but the path cannot be walked, because an earlier guard excluded it.

- **With a state machine, search the state graph directly**: enumerate `(state, event)` and BFS from the initial state to the failing state; that gives the shortest event sequence and is far more reliable than "try a few times".
- **Without a state machine, use the call graph**: BFS from entry points to the call path of the failure point; unreachable means dead code or blocked by a guard.
- **Unreachability has two conclusions**: either that state does not exist at all (the defect is elsewhere), or the guard blocking it is the defect, because it allows a state that should not be allowed.

