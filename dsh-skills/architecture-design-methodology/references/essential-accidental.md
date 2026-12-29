# Essential and accidental complexity

This distinction holds only relative to one sentence, the problem statement: what still holds after the implementation is replaced is accidental; what no longer holds is essential. Away from that sentence there is no answer to "is this essential or accidental", which is why this is later listed among the things an agent must not decide for the person who defined the requirement.

This is not about difficulty either. "This code is hard to write" and "this module is large" are about workload, not essence. The difference is their fate: accidental complexity can be deleted, because changing an implementation or removing an interface makes it disappear; essential complexity can only be enumerated, because refactoring does not make it smaller, only turns scattered branches into a table you can read through. Enumerating it is what makes exhaustive checking and bounded traversal possible.

| | Lives in | Its task state machine | After replacing it |
| --- | --- | --- | --- |
| Essential complexity | component | declaration only; knows no implementation | the problem statement no longer holds, so it cannot really be replaced |
| Accidental complexity | plugin | replaceable implementation's operation task machines, connected by host wiring | the problem statement still holds |

## Why the classification matters

A SaaS always needs user management / account CRUD as part of its product; that essential policy is a component. If the product introduces Google OAuth today and GitHub OAuth tomorrow, the provider is a plugin: a new provider should be a new plugin plus host wiring, and the account component should not change a word. The same applies to email providers, database engines and identity formats: replaceable implementation details are accidental; "what the product must make hold" is essential.

This also explains why a component must not call a plugin directly. If it did, essential complexity would depend on accidental complexity: replacing the provider would touch the component and its tests, and the component's clean generic interface would leak what sits underneath. The host connects both sides, passing neutral permits/events and plugin typed outcomes, and only wiring knows concrete names.

A provider may itself contain complex protocol rules (encoding, fee calculation, instruction building, error decoding). Those rules are still accidental when they exist only to make one replaceable implementation work; they live as private pure functions inside that plugin, whose task machine returns typed neutral outcomes to the host. The product's own policy ("which venue to use", "does this member qualify", "when is a fine due") stays in the component.

## World progress is a fact below, not component policy

Whether the world has reached a step — "not ready yet", "time is up", "which attempt" — is accidental/implementation progress, not the problem statement. It belongs to the lower machine or host/runtime that observes it, not to the component's business state set. If the component copies it, its state set becomes world states × business states, omissions and drift follow, and concurrent/multi-thread observations can disagree. Passive evolution means the component consumes typed outcomes handed to it by the host; the business policy still belongs to the component, but the world's progress does not.

## Misclassification shapes

All three shapes have concrete costs:

- **Treating essential as accidental**: business rules end up in a plugin. Changing an SDK or protocol requires changing rules rather than only the sending/receiving adapter; rules become bound to one implementation and tests need a real service to reach them.
- **Treating accidental as essential**: how far the world has evolved (not ready, time up, retry count/attempt) is judged by the component itself. Its state set becomes the product of world states and business states, creating a second truth whose drift and omissions cannot be avoided.
- **Mixing both in one machine**: one state set holds both business stages and retry/scheduling counts. The machine cannot be read through or bounded-exhaustively tested.

When you truly cannot tell, there is only one question: after replacing this implementation with another, does the problem statement still hold? Failing to answer usually means the problem statement itself is not clear yet; go back and ask, do not fill it in here.

[worked-example-library.md](worked-example-library.md) shows the classification in a small system: book/member/loan rules and their task machines are components, replaceable email/database/identity providers are plugins, and owner rulings are recorded (including the open option that complex fine rules may split into their own component when maintenance requires several business responsibilities). A split threshold is a judgement: split by business responsibility when maintaining the component becomes hard because it carries several responsibilities; do not split by noun, technical role, file size or symmetry, because mechanical fragmentation makes one logic change jump across files and disrespects the objective complexity of the problem.
