# Essential and accidental complexity

This distinction holds only relative to one sentence, the problem statement: what still holds after the implementation is replaced is accidental; what no longer holds is essential. Away from that sentence there is no answer to "is this essential or accidental", which is why this is later listed among the things an agent must not decide for the person who defined the requirement.

This is not about difficulty either. "This code is hard to write" and "this module is large" are about workload, not essence. The difference is their fate: accidental complexity can be deleted, because changing an implementation or removing an interface makes it disappear; essential complexity can only be enumerated, because refactoring does not make it smaller, only turns scattered branches into a table you can read through.

| | Lives in | Its task state machine | After replacing it |
| --- | --- | --- | --- |
| Essential complexity | component | declaration only; knows no implementation | the problem statement no longer holds, so it cannot really be replaced |
| Accidental complexity | plugin | the machine injected by the component | the problem statement still holds |

Misclassifying produces three shapes, each with a distinct look in code:

- **Treating essential as accidental**: business rules end up in a plugin. The symptom is that changing an SDK or protocol requires changing rules rather than the sending and receiving of data; the cost is that rules become bound to an implementation and tests need a real service to reach them.
- **Treating accidental as essential**: how far the world has evolved (not ready yet, time is up, which attempt) is judged by the component itself. The symptom is that its state set becomes the product of world states and business states; the cost is a second truth, whose drift and omissions cannot be avoided.
- **Mixing both in one machine**: one state set holds both business stages and retry counts. The symptom is that the machine cannot be read through, even after pruning.

When you truly cannot tell, there is only one question: after replacing this implementation with another, does the problem statement still hold? Failing to answer usually means the problem statement itself is not clear yet; go back and ask, do not fill it in here.

[worked-example-library.md](worked-example-library.md) shows the classification in a small system: book/member/loan rules and their task machines are components, replaceable email/database/identity providers are plugins, and owner rulings are recorded (including the open option that complex fine rules may split into their own component).
