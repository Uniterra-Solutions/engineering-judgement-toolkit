# Must not do: prohibited shortcuts

| Must not do | Reason |
| --- | --- |
| Assume the mechanism first, then look for evidence | After "I think it's a race", every search verifies that sentence |
| Use internal state as the assertion | That is circular: it proves the path exists, not the result |
| Use "not the expected result" as the assertion | Every bug satisfies it |
| Check only red, or only green | Both red and green can produce fake assertions |
| Build the negative control afterwards | That only confirms a conclusion already believed |
| Treat "not found" as a conclusion | Not found proves some declaration is wrong—space too narrow, assertion too wide, or path judged wrong—state which |
| Treat a seed as input | A seed means something only beside the generator version that produced it |
| Claim it is fixed | The pin and guard are the deliverable; fixing is a trade-off for people to decide |
