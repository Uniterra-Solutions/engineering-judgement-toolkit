# Worked example — library lending system: five layers

This reference turns a small classic three-layer library lending application into the
five-layer, four-element architecture. All five layers are recorded here: kernel, data,
components, plugins and host, with the reason for each design choice so an agent learns both
how to build it and why it is built that way.

## Classic architecture

A familiar classic three-layer / MVC application looks like this. Extensions are omitted
because the method is language-neutral.

```text
library-classic/
├── web/
│   └── library_controller.*     # HTTP endpoints; reads/writes status fields
├── service/
│   ├── book_service.*           # book and copy CRUD
│   └── loan_service.*           # lending rules + due/overdue/fine + DB writes + email SDK
├── repository/
│   ├── book_repository.*
│   ├── member_repository.*
│   └── loan_repository.*
├── model/
│   ├── book.*
│   ├── copy.*                   # includes status = "available" | "on_loan"
│   ├── member.*                 # includes status = "active" | "suspended"
│   ├── loan.*                   # includes status = "borrowed" | "returned"
│   └── fine.*
└── db/
    └── schema.sql
```

The request flow in pseudo-code shows where decisions and dependencies land:

```text
POST /loans
  controller:
    member = service.member(member_id)
    if member is null or member.status != "active": return 400
    copy = service.copy(copy_id)
    if copy is null or copy.status != "available": return 409
    loan = service.create_loan(member, copy)
    email.send(member.email, "Book borrowed")
    return 201, loan

  service.create_loan(member, copy):
    due_at = now() + 14 days
    loan = Loan(new_id(), copy.id, member.id, borrowed_at=now(), due_at=due_at,
                status="borrowed")
    copy.status = "on_loan"
    db.save(loan)
    db.save(copy)
    return loan

  service.return_loan(loan_id):
    loan = db.load(loan_id)
    if loan.status != "borrowed": raise InvalidState
    loan.status = "returned"
    loan.returned_at = now()
    if now() > loan.due_at:
      fine = Fine(new_id(), loan.id, member.id, amount=overdue_days(loan) * 1.0,
                  assessed_at=now())
      db.save(fine)
    db.save(loan)
```

The classic structure is easy to start, but it has no single owner for a decision:

- the controller and the service both inspect status fields, and the repository/schema carries
  the same lifecycle as strings; **why this hurts**: the same condition has multiple owners
  and drifts — one path may treat a suspended member differently from another;
- the service mixes lending rules, due dates, fines, database writes, the wall clock and the
  email SDK in one place; **why this hurts**: essential policy cannot be tested or changed
  without the implementation environment, and every provider change edits lending code;
- records carry process `status` fields; **why this hurts**: the record cannot be freely
  reused, and impossible combinations appear (for example a loan simultaneously "borrowed"
  in one field and "returned" in another after a partial update);
- changing a notification or payment provider touches lending code; **why this hurts**:
  accidental complexity is coupled to essential complexity;
- tests need a database, a clock or an email mock to exercise a lending rule; **why this
  hurts**: end-to-end/real-environment tests are slow, tightly coupled to implementation
  details, brittle on every evolution, and cannot run everywhere.

## Classic vs five-layer contrast

Placed side by side, the structural change is:

```text
classic three-layer / MVC             five-layer separation
──────────────────────────             ──────────────────────
web/         controller + status      kernel/      only declaration forms
service/     rules + clock + DB       data/        pure records (recorded facts, no lifecycle)
             + email SDK              components/  atomic operations + task machines
repository/  SQL access               plugins/     email, DB and identity adapters
model/       fields + status + ifs    host/        global flows, composition, single writer
db/          status rows
```

| Concern | Classic architecture | Five-layer placement |
| --- | --- | --- |
| Lifecycle/process state | `status` strings on `copy`, `member` and `loan`; checks repeated in controller and service | Data records carry only recorded facts. Each exposed atomic operation is declared by its own task machine with states and typed outcomes (for example a lookup that is waiting, succeeded, or failed with a named reason) |
| Decision owner | Split between controller and service; the same state is inspected in several places | Kernel contains form only; data contains shape/facts only; components own their answer sets and task machines; host owns global flow decisions |
| Data | Model classes mix fields, status and helper methods; rows mirror database tables | `data/` contains pure records: fields and types only, with no methods, status, judgement, clock or I/O |
| Time, money and identity | Service calls `now()`, computes fines inline and reads member rows | `Instant` and `Money` are values passed in by the host; data never reads a clock or computes policy |
| Database, email and identity | Repository and email SDK called directly from service code | Each replaceable provider is a plugin adapter (SQLite/PostgreSQL, Google Mail, EdDSA); host composes them, drives both sides and owns writes |
| Change impact | Replacing email or payment touches lending code; changing storage can change model shape | Kernel and data stay unchanged when an external provider or storage implementation changes; replacing a plugin changes only the plugin and host wiring |
| Test oracle | Lending tests need a database, a clock or an email mock; end-to-end tests break on every implementation change | Kernel tests reject malformed declarations; data tests check shapes; each task machine is tested by bounded exhaustive traversal; private pure functions are tested exhaustively or by properties; host tests check wiring/ordering/lifecycle with machine doubles |

The contrast is the point of the transformation: the classic tree names technical layers
(web, service, repository, model, db), while the new tree names **who owns each declaration**
(kernel, data, components, plugins, host). Technical splitting scatters one policy across
files; ownership splitting keeps one decision in one place, makes change local and lets
machine checks cover the transitions.

## Working interpretation

- **Object**: book, copy, member, loan record and fine — recorded facts and values.
- **Operation**: eligibility, due-date, overdue and fine calculations, and the borrow, return
  and renew decisions; each exposed operation is declared by its own task machine.
- **Task**: each operation's task machine (for example register member, cancel membership,
  look up book) plus the cross-operation host flows that drive those tasks.
- **Actor**: the library system as a whole, handled by host components that receive all
  component/plugin outcomes; components and plugins are atomic units that do not know global
  state.

The five layers place those pieces by whose declaration is read by whom. This reference records
all five layers.

## File tree

Extensions are omitted (`.*`) because the methodology is language-neutral.

```text
library/
├── kernel/
│   ├── state_machine.*          # form for declaring a state machine
│   └── data_model.*             # form for declaring data records
├── data/
│   ├── shared.*                 # shared value types: identifiers, text, instant, money
│   ├── book.*                   # Book
│   ├── copy.*                   # Copy
│   ├── member.*                 # Member
│   ├── loan_record.*            # LoanRecord
│   └── fine.*                   # Fine
├── components/                  # each exposed operation has its own task machine
│   ├── book_management.*        # lookup/copy situation/shelf/loan-change operations
│   ├── member_management.*      # lookup/register/cancel/fine-record operations
│   └── loan_record_management.* # loan-record create/read/update/delete operations
├── plugins/                     # each adapter operation has its own task machine
│   ├── email_google.*           # Google Mail task: CRUD + webhook
│   ├── db_sqlite.*              # SQLite task: CRUD operations
│   ├── db_postgres.*            # PostgreSQL task: CRUD operations
│   └── identity_eddsa.*         # EdDSA task: verify/compare/search operations
└── host/
    ├── member_management.*      # global member flow (member component + identity + fine)
    ├── book_management.*        # global book flow
    ├── loan_record_management.* # global loan-record flow
    ├── notification.*           # notify users, webhook delivery
    └── runtime.*                # composes host components, owns lifecycle and scheduler
```

**Why this layout?** Directories follow declaration ownership, not technical layers. Each
component/plugin feature keeps its private pure functions and its task machine together, so
one operation changes in one place; a separate `tasks/` wrapper that only forwards would own
no states/outcomes. Host files are split by global flow, with runtime only composing and
supplying I/O/clock/scheduling. The dependency direction is visible: components/plugins do
not import each other's internals; only host wiring connects concrete names by value.

## Kernel — the two declaration forms

Kernel contains no library facts. It defines only **how** a state machine is written and
**how** a data model is declared, so every layer declares its own states and data in one
machine-checkable shape.

**Why only forms, not business rules?** A system legitimately has components of different
complexity. A complex component may declare many states and named failures; a simple one may
declare only waiting, succeeded and failed. If the kernel fixed event counts, statuses or
business rules, it would over-centralise and disrespect that difference. It supplies only the
declaration forms; each layer declares its own complexity with them.

**Why machine-checkable instead of convention/review?** Software engineering should not rely
on artisan feel and human memory. AI agents make large-scale code production possible, so
verification must be industrialised to keep up: the form must be machine-readable data so a
checker rejects missing cells, unreachable states, duplicate targets or untyped fields.

### `kernel/state_machine.*`

The form for declaring a state machine: the states, the events, the transition table, the
initial position, and the result or permit each accepted event hands out. It must let a
machine check that every state-event cell is answered, unreachable states are reported, and
duplicate targets are visible. It contains no concrete library state or event names.

The concrete operation task machines (register member, cancelling membership, book
operations, loan-record operations, plugins and host flows) are declared in their owning
layers below using this form. Every exposed operation has its own task machine, even a
simple lookup or CRUD call.

### `kernel/data_model.*`

The form for declaring a record: named fields, one type per field, and one spelling for
shared value kinds (identifiers, time, money). **Why one spelling?** If one layer stores money
as cents and another as decimal, or one layer reads its own clock, values disagree at the
boundary; one spelling gives one truth. The data form rejects a field without a type and has
no write entry point; writes belong to the host so there is only one writer.

### What must not appear in kernel

No `Book`, `Member`, `Loan`, `Borrowed`, `Returned`, `Overdue`, fine amount or any other
business noun. No business rule, I/O, clock, network or third-party type. If a form cannot
express a state machine or record, upgrade the form rather than hand-writing a second shape:
a hand-written shape becomes a second standard outside the checker, so the guarantee that all
declarations are checked is lost. When upgrading: add first, migrate next, delete last, and
keep existing declarations passing.

## Data — pure recorded facts

Data contains only fields and types: no methods, no judgement, no I/O and no clock reads.
A type is shared here only when more than one position needs its shape. Private types stay in
the component or plugin that declares them; otherwise shared data becomes a dependency dumping
ground that no owner can change alone.

### Why records carry facts, not status

If a record carries `status = "returned"` or `status = "overdue"`, the data can no longer be
freely borrowed/reused by other operations, and classic OOP ghost states follow: one order
can be "paying", "paid" and "shipped" at the same time, or a copy can be marked available
while a loan record says it is on loan. A fact such as `returned_at` records what happened;
"overdue" depends on a caller-supplied instant and `due_at`, and "available" depends on
current loans, so those are derived judgements computed by the owning operation, not stored
status fields. If performance needs derived data, it is a rebuildable cache, not a second
truth.

### `data/shared.*`

Shared value shapes used by the record types, declared once so every layer spells them the
same way: `BookId`, `CopyId`, `MemberId`, `LoanId`, `FineId`, `Text`, `Instant` and `Money`.
An `Instant` or `Money` value is supplied by the caller (through the host); data does not read
a clock or perform currency policy.

**Why must the host be the single inlet for now/randomness?** Besides reproducible fast tests,
it eliminates local data inconsistency: if two threads/components call the clock separately,
an unexpected multithreading/scheduling change can give them different "now" values for the
same operation. One host-produced value gives one truth.

### `data/book.*` — `Book`

| Field | Type | Meaning |
| --- | --- | --- |
| `book_id` | `BookId` | Title identifier |
| `title` | `Text` | Title name |
| `author` | `Text` | Author name |
| `isbn` | `Text` | ISBN as recorded |

### `data/copy.*` — `Copy`

| Field | Type | Meaning |
| --- | --- | --- |
| `copy_id` | `CopyId` | Physical copy identifier |
| `book_id` | `BookId` | Which title this copy belongs to |

### `data/member.*` — `Member`

| Field | Type | Meaning |
| --- | --- | --- |
| `member_id` | `MemberId` | Member identifier |
| `name` | `Text` | Member display name |
| `registered_at` | `Instant` | Recorded registration instant |
| `cancelled_at` | `Option<Instant>` | Recorded cancellation instant, if cancelled (a fact, not a status) |

### `data/loan_record.*` — `LoanRecord`

| Field | Type | Meaning |
| --- | --- | --- |
| `loan_id` | `LoanId` | Loan identifier |
| `copy_id` | `CopyId` | Borrowed copy |
| `member_id` | `MemberId` | Borrowing member |
| `borrowed_at` | `Instant` | When the copy was borrowed |
| `due_at` | `Instant` | Recorded due instant for this loan |
| `returned_at` | `Option<Instant>` | When the copy was returned, if returned (a fact, not a status) |

### `data/fine.*` — `Fine`

| Field | Type | Meaning |
| --- | --- | --- |
| `fine_id` | `FineId` | Fine identifier |
| `loan_id` | `LoanId` | Loan the fine belongs to |
| `member_id` | `MemberId` | Member charged |
| `amount` | `Money` | Recorded fine amount |
| `assessed_at` | `Instant` | When the fine was assessed |
| `paid_at` | `Option<Instant>` | When the fine was paid, if paid |

### What must not appear in data

No lifecycle stage (`Borrowed`, `Returned`, `Overdue`) and no `status` field that tries to
replace a state machine: those states belong to a task declaration made with the kernel form.
No methods such as `is_overdue()` or `calculate_fine()`: hidden judgement belongs in the
owning component's private pure functions, where it is explicit and testable. No clock read,
network call, database access, email SDK type or mutable global.

## Components — essential policy, abstract operations behind task machines

A data record is only data: `Book`, `Copy`, `Member`, `LoanRecord` and `Fine` carry no
lifecycle state of their own. **Operations do have state.** Looking up a book, registering a
member or updating a loan record can be pending, waiting, succeeded or failed; those are
states of the operation, not fields on the data. That is why every exposed atomic operation
is declared by its own task machine using the kernel form.

**Why one machine per operation, not one `Member` lifecycle machine?** An entity-wide machine
mixes unrelated operations, has a large state/event space and becomes hard to boundedly
exhaust; bounded exhaustive traversal is one of the main ways to get confidence at scale.
Separate operations keep the state space small, give precise failure outcomes and localize
change (`RegisterMember` failures differ from `CancelMembership` failures).

Inside each component the judgement is written as **private pure functions**; the task
machine is the only public door. A simple lookup still declares its own states and outcomes
(for example requested → waiting/succeeded / failed); a complex operation declares a richer
machine with named failure kinds (for example not found, conflict, unavailable, refused).
The caller receives typed outcomes and must handle every outcome exhaustively. In Rust the
compiler's exhaustive `match` on the outcome enum forces the caller to cover every possible
result instead of guessing what a raw return value means. Private functions let the
implementation change without changing callers, while public helpers would let callers bypass
preconditions and create two judgement logics.

The component does not open a socket, read a clock, call a database or decide retry/terminal
policy. It emits neutral **permits** when an external effect is needed. **Who drives the
plugin?** The host. The host receives the component's neutral permit, drives the matching
plugin task machine or runtime I/O, then maps the plugin outcome to the neutral result event
declared by the component's task machine and passes it back. The component never names or
drives a plugin. **Why?** If the component called the plugin, essential and accidental
complexity would be coupled; replacing a provider would require editing the generic
component. A component is generic (SaaS always has account management); providers (OAuth,
email, DB) are replaceable plugins. Only the host knows both sides and global state.

**Why use a task machine instead of exposing the private function directly?** A raw function
would return one value or error and hide whether the operation was waiting, partial or
failed; the host would have to guess what failure kinds exist and duplicate the operation's
state in its own flow. With a task machine, the operation's state has one owner, the typed
outcome enum makes Rust force an exhaustive `match` at the caller (a new failure variant
becomes a compile error everywhere), named failure outcomes let the host handle the
corresponding branch without guessing, and private pure functions stay free to change behind
the stable declaration. The machine is small for a simple lookup and rich only where the
operation has many failure kinds.

### Component boundaries: answer sets, not nouns

The component boundary is the coherent answer set / business responsibility: copy
availability and shelf/loan-situation decisions belong with book/copy management because
that is the answer that owns whether a copy can be borrowed; loan record facts CRUD is the
loan-record answer set; member registration/cancellation/fine recording is the member answer
set. This is not a split by noun (`Book`, `Copy`, `Loan`) or file size: splitting a complex
policy across fragments makes one logic change jump across files and disrespects the
objective complexity of the problem. Split a component only when maintaining it becomes hard
because it carries several business responsibilities; then split by business responsibility.
If fine rules grow too complex and become their own policy answer set, they may split into an
independent fine-rule component; that option is left open, not decided speculatively.

Each component's names stay neutral. `ApprovedRoute { venue, route }` is a component word;
`ApprovedOrca` or `MarginfiAccount` leaks the implementation hidden under the task machine,
makes replacing it require edits, and tells no reader what sits underneath. Names must be
self-evident without a comment; comments drift while public names remain.

### `components/book_management.*`

Each of the following is its **own task machine**, with private parsing/lookup judgement
functions and typed outcomes. The host receives neutral permits, drives the appropriate
plugin/runtime I/O, maps the result back into the component's declared neutral event, and
matches every outcome exhaustively.

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `LookupBook` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadBook(book_id)` | `Found(Book)`; `Failed(BookFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `LookupCopyLoanSituation` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadCopyLoans(copy_id)` | `Found(Vec<LoanRecord>)`; `Failed(BookFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `ChangeBookShelf` | `Idle` → `AwaitingStore` → `Changed` / `Failed` | `WriteBookChange(book_id, shelf_change)` | `Changed(Book)`; `Failed(BookFailure::NotFound \| Conflict \| StoreUnavailable \| PermissionDenied)` |
| `ChangeLoanSituation` | `Idle` → `AwaitingStore` → `Changed` / `Failed` | `WriteLoanSituation(copy_id, change)` | `Changed(LoanSituation)`; `Failed(BookFailure::LoanNotFound \| Conflict \| StoreUnavailable \| PermissionDenied)` |

The private functions decide what a book lookup or shelf/loan change means; the host only
sees the task machine and its typed result. `ChangeLoanSituation` is here because a copy's
loan-situation/availability is the book/copy answer set; loan-record CRUD facts are a
separate answer set.

### `components/member_management.*`

Each operation is its own task machine; registering a member and cancelling a membership are
separate machines, not two functions on one vague "member lifecycle" machine and not status
fields on the `Member` record.

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `LookupMembership` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadMembership(member_id)` | `Found(Member)`; `Failed(MemberFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `RegisterMember` | `Idle` → `AwaitingStore` → `Registered` / `Failed` | `StoreMember(member)` | `Registered { member_id }`; `Failed(MemberFailure::InvalidData \| AlreadyRegistered \| StoreUnavailable \| PermissionDenied)` |
| `CancelMembership` | `Idle` → `AwaitingStore` → `Cancelled` / `Failed` | `WriteCancellation(member_id)` | `Cancelled { member_id }`; `Failed(CancelFailure::MemberNotFound \| AlreadyCancelled \| OutstandingLoans \| StoreUnavailable \| PermissionDenied)` |
| `RecordFine` | `Idle` → `AwaitingStore` → `Recorded` / `Failed` | `StoreFine(fine)` | `Recorded(Fine)`; `Failed(FineFailure::MemberNotFound \| LoanNotFound \| DuplicateFine \| StoreUnavailable \| PermissionDenied)` |

If fine rules grow into a separate business responsibility, they may be split into an
independent fine-rule component; that split is left open rather than decided here, but the
fine-recording operation still has its own task machine and typed outcomes.

#### Example transition table: `RegisterMember`

| state | event | next state | permit / outcome |
| --- | --- | --- | --- |
| `Idle` | `RegisterMember(input)` valid | `AwaitingStore` | permit `StoreMember(member)` — host drives the storage plugin task machine |
| `Idle` | `RegisterMember(input)` invalid | `Failed` | outcome `Failed(MemberFailure::InvalidData)` |
| `AwaitingStore` | `MemberStored(member_id)` | `Registered` | outcome `Registered { member_id }` |
| `AwaitingStore` | `StoreFailed(Unavailable)` | `Failed` | outcome `Failed(MemberFailure::StoreUnavailable)` |
| `AwaitingStore` | `StoreFailed(Permission)` | `Failed` | outcome `Failed(MemberFailure::PermissionDenied)` |
| `AwaitingStore` | `StoreFailed(AlreadyExists)` | `Failed` | outcome `Failed(MemberFailure::AlreadyRegistered)` |

```text
RegisterMemberOutcome =
  | Registered { member_id }
  | Failed(MemberFailure)

MemberFailure =
  | InvalidData
  | AlreadyRegistered
  | StoreUnavailable
  | PermissionDenied
```

The host drives this task machine through the flow: it receives `StoreMember`, drives the
storage/database plugin task machine (or runtime I/O), maps its neutral outcome to
`MemberStored` or `StoreFailed(...)`, and sends the event back. The component's transition
table maps `StoreFailed(AlreadyExists)` to `AlreadyRegistered`; the host does not invent that
classification. When the component returns `Failed(StoreUnavailable)`, the host flow decides
whether to retry, recover or stop. **Why is this split valuable?** Failure classification is
owned by the component/plugin that knows what happened; retry/recovery business policy is
owned by the host flow that knows global state; neither layer duplicates the other. If a
fail-closed outcome should later be recovered, only host policy changes.

The host never guesses what the operation returned and never calls the private validation
function directly. The private validation pure function implements `Idle -> AwaitingStore`
or `Idle -> Failed(InvalidData)`; it is tested directly, but not exposed as the public API.

#### Example transition table: `CancelMembership`

| state | event | next state | permit / outcome |
| --- | --- | --- | --- |
| `Idle` | `CancelMembership(member_id)` allowed | `AwaitingStore` | permit `WriteCancellation(member_id)` |
| `Idle` | `CancelMembership(member_id)` unknown member | `Failed` | outcome `Failed(CancelFailure::MemberNotFound)` |
| `Idle` | `CancelMembership(member_id)` already cancelled | `Failed` | outcome `Failed(CancelFailure::AlreadyCancelled)` |
| `Idle` | `CancelMembership(member_id)` has outstanding loans | `Failed` | outcome `Failed(CancelFailure::OutstandingLoans)` |
| `AwaitingStore` | `CancellationStored` | `Cancelled` | outcome `Cancelled { member_id }` |
| `AwaitingStore` | `StoreFailed(Unavailable)` | `Failed` | outcome `Failed(CancelFailure::StoreUnavailable)` |

Again private functions decide whether cancellation is allowed; the public task machine
carries state and typed outcomes. Business refusals such as `OutstandingLoans` are normal
typed outcomes, not exceptions, so the caller must handle them and the compiler can check
every failure.

### `components/loan_record_management.*`

Create, read, update and delete are four separate task machines, each with its own permit,
states and typed failure outcomes. Even a simple CRUD operation uses a task machine; its
private validation/record-building functions are never called by the host.

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `CreateLoanRecord` | `Idle` → `AwaitingStore` → `Created` / `Failed` | `StoreLoanRecord(record)` | `Created(LoanRecord)`; `Failed(LoanFailure::InvalidRecord \| AlreadyExists \| MemberNotActive \| CopyUnavailable \| StoreUnavailable \| PermissionDenied)` |
| `ReadLoanRecord` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadLoanRecord(loan_id)` | `Found(LoanRecord)`; `Failed(LoanFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `UpdateLoanRecord` | `Idle` → `AwaitingStore` → `Updated` / `Failed` | `WriteLoanRecord(record, change)` | `Updated(LoanRecord)`; `Failed(LoanFailure::NotFound \| Conflict \| InvalidRecord \| StoreUnavailable \| PermissionDenied)` |
| `DeleteLoanRecord` | `Idle` → `AwaitingStore` → `Deleted` / `Failed` | `DeleteLoanRecord(loan_id)` | `Deleted { loan_id }`; `Failed(LoanFailure::NotFound \| Conflict \| StoreUnavailable \| PermissionDenied)` |

## Plugins — accidental complexity, replaceable providers behind task machines

A plugin is the replaceable implementation of one accidental concern: one provider,
implementation or cause of change. **Why a plugin and not a component?** The problem statement
still holds if the implementation is replaced. A SaaS always has account management (a
component), but OAuth providers change; Google OAuth and GitHub OAuth are separate plugins
plus host wiring, and the account component changes not a word. The same applies to email
providers, database engines and identity formats.

**Why one plugin per provider/implementation rather than a config switch inside one plugin?**
A provider branch keeps all SDKs in one shared plugin; an SDK change or new provider touches
the shared plugin and risks the others. Separate plugins make replacement additive, isolate
each provider's tests/replay vectors, and keep accidental complexity inside its owner. Avoid
plugin explosion: split by cause of change / business responsibility, not by tiny differences
or symmetry.

**Why failure facts, not retry/terminal policy, in plugin outcomes?** A provider timeout may
mean the request was never sent or may have reached the provider with side effects. The plugin
knows what it did and can classify the provider result (unavailable, refused, malformed,
ambiguous/possibly sent), but only the host knows global state, stop/budget conditions and
whether repeating the operation is safe. If the plugin also decided retry/terminal, plugin and
host would have two judgement logics. The plugin reports what happened; the host flow decides
retry/recover/stop/next. A plugin may wait on its own I/O request timeout, but must not hide
business retries that change outcomes or duplicate non-idempotent effects; waits/backoff/
attempt bookkeeping are runtime scheduler matters, outside task-machine states.

**Why are provider protocol rules allowed inside a plugin?** They are accidental rules needed
only to make one replaceable implementation work (encoding, decoding, fee/instruction
building, error classification). They live as private pure functions in that plugin. The
product's own policy (which venue to use, eligibility, fine-due rules) stays in the component.

A plugin never names the host or another plugin and never calls another plugin. **Why?** If
one plugin depended on another, composition/ordering would be hidden inside an implementation,
dependencies could cycle, and replacing one provider could require changing another. The
host owns composition and drives both plugin task machines; components never call plugins.

There is no universal contract layer. Each plugin declares its own operation task machines
with the kernel form and neutral result classes; host wiring connects neutral component
permits/events to the chosen plugin. **Why no central contract layer?** A central interface
would become a second owner that every provider change must edit and would tend to absorb
provider-specific fields; same-shaped task machines provide replaceability and contract tests
without that bottleneck.

Every adapter operation is declared by its own task machine in a shape the host can match,
over **private** pure functions. A simple CRUD/verify call still has a small machine; a
complex call has named failure kinds and ambiguity where it matters.

### `plugins/email_google.*`

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `CreateMail` / `ReadMail` / `UpdateMail` / `DeleteMail` | `Idle` → `AwaitingProvider` → `Succeeded` / `Failed` | `SendProviderRequest(op)` | success payload; `Failed(MailFailure::Unauthorized \| NotFound \| RateLimited \| ProviderUnavailable \| Rejected \| MalformedResponse)` |
| `ReceiveWebhook` | `Idle` → `AwaitingProvider` → `Received` / `Failed` | `ReadWebhook` / `AcknowledgeWebhook(event_id)` | `Received(events)`; `Failed(WebhookFailure::Unauthorized \| Malformed \| ProviderUnavailable \| Rejected)` |

Email and provider details stay private; another email provider is another plugin with the
same task-machine shape and its own internal pure functions. The host decides whether a
`RateLimited`/`ProviderUnavailable` outcome triggers retry, recovery or stop.

### `plugins/db_sqlite.*` and `plugins/db_postgres.*`

One database adapter per storage engine. Each CRUD operation is a separate task machine with
the same operation shape across engines; SQLite and PostgreSQL are separate plugins, so
switching the store changes no component or data shape.

| operation (task machine) | states | permit/outcome boundary |
| --- | --- | --- |
| `CreateRecord` / `ReadRecord` / `UpdateRecord` / `DeleteRecord` | `Idle` → `AwaitingStore` → `Succeeded` / `Failed` | SQL is private and maps provider errors to neutral result classes; typed outcomes `Succeeded(result)` or `Failed(StoreFailure::Unavailable \| NotFound \| Conflict \| ConstraintViolation \| PermissionDenied \| StorageFull \| AmbiguousWrite)` |

Database constraint/SQL errors are translated at the plugin boundary; they never leak to
components. The component's task machine decides what a neutral conflict/constraint result
means for its own answer (for example `RegisterMember` maps conflict to `AlreadyRegistered`);
the host decides retry/recovery from the resulting outcome.

### `plugins/identity_eddsa.*`

EdDSA-style identity verification adapter (for example Ed25519). Verification, comparison and
search are separate task machines with their own failure outcomes; other signature or
identity formats become their own adapter plugins with the same task-machine shape.

| operation (task machine) | states | typed outcomes and failure kinds |
| --- | --- | --- |
| `VerifySignature` | `Idle` → `AwaitingInput` → `Verified` / `Rejected` / `Failed` | `Verified { signer }`; `Rejected(VerifyFailure::BadSignature)`; `Failed(VerifyFailure::MalformedSignature \| MalformedPublicKey \| UnsupportedAlgorithm)` |
| `CompareKeys` | `Idle` → `AwaitingInput` → `Equal` / `Different` / `Failed` | `Equal` / `Different`; `Failed(InputFailure::MalformedKey \| UnsupportedAlgorithm)` |
| `SearchKey` | `Idle` → `Searching` → `Found` / `NotFound` / `Failed` | `Found(key)` / `NotFound`; `Failed(InputFailure::MalformedKey \| UnsupportedAlgorithm \| StorageUnavailable)` |

Even a pure verification call has its own task machine because its possible result classes and
failure states are part of its public declaration; private pure functions do the decoding and
comparison.

## Host — global flows, single writer and single "now"

The host is the only actor that receives outcomes from every component and plugin. **Why?**
Components and plugins are atomic units of a flow; they cannot and should not know what the
whole program's global state looks like. Only the host receives all returned results and has
the ability to advance global state. It is also the single writer of shared data (if several
positions wrote, only a god could know which value is true at any moment), the single inlet
for "now"/randomness/request identifiers (otherwise concurrent parts can observe different
times), the composition root and the owner of lifecycle/scheduling.

The host may be several **host components**, one per global flow, plus a runtime. **Why not
one giant host?** One giant wiring file mixes unrelated flows, makes one change touch others,
and makes unwinding/testing unreadable; one flow per host component keeps each task machine
small enough to boundedly exhaust and test independently. The runtime only composes, wires
the lower layers, holds lifecycle order and executes scheduled waits.

A host component's global flow is itself declared as a **task machine** with logical
business states/transitions. **Why?** Host flow decisions (retry, recover, stop, next task)
are business rules too; declaring them makes the Rust compiler enforce exhaustive handling of
every component/plugin outcome and allows bounded exhaustive testing of the flow. Imperative
if/else orchestration would hide the rules and escape checking.

### Host flow task machine example: `RegisterMemberFlow`

The host drives the `RegisterMember` component task machine (and, through its permit, the
chosen storage plugin task machine). Its own task machine has logical states; it contains no
timer/backoff/attempt bookkeeping.

| state | event/outcome from lower task | next state | outcome/action |
| --- | --- | --- | --- |
| `Idle` | `Start(memberInput)` | `AwaitingMember` | drive `RegisterMember` task machine with input |
| `AwaitingMember` | `Registered { member_id }` | `Completed` | outcome `Completed { member_id }` |
| `AwaitingMember` | `Failed(InvalidData \| AlreadyRegistered \| PermissionDenied)` | `Stopped` | outcome `Rejected(MemberFailure::...)` |
| `AwaitingMember` | `Failed(StoreUnavailable)` | `RetryRequested` | outcome `RetryRequested(StoreUnavailable)` — host business decision to retry |
| `AwaitingMember` | unexpected/late event | `Stopped` | outcome `ProtocolViolation` |

**Retry decision vs scheduler**: `RetryRequested` is the host flow's logical business
decision (for example a `StoreUnavailable` outcome is recoverable). The runtime scheduler owns
the wait time, backoff and attempt count outside this state machine, then starts/resumes the
next attempt according to its policy. Putting timers/attempt counters into the flow's state
set would make its state set a function of time, no longer finite/enumerable, and break
bounded exhaustive testing. The host flow decides *whether* and *what* business transition;
the scheduler decides *when* and tracks *how many*.

The host never re-checks a lower precondition (for example it does not itself check
`OutstandingLoans` before calling `CancelMembership`): doing so would duplicate the
component's rule and create a time-of-check/time-of-use race. It consumes the typed outcome
and advances its own flow table. Wiring may name concrete types to pass values between
layers, but must not invent a business rule or decide a point the lower task already answered.

### Host components in the library example

- **`host/member_management.*`**: global member flow driving the `member_management`
  component tasks (register/cancel/lookup/fine-record) and identity verification, matching
  every typed outcome and choosing logical retry/recover/stop/next.
- **`host/book_management.*`**: global book flow driving `book_management` task machines over
  host storage/lookup plugins.
- **`host/loan_record_management.*`**: global loan-record flow driving
  `loan_record_management` task machines together with member/book flows.
- **`host/notification.*`**: global notification flow driving email/provider task machines to
  notify users and deliver webhooks, deciding retry/stop from typed outcomes.
- **`host/runtime.*`**: composes the host components, supplies concrete plugin connections,
  owns startup/reverse-order shutdown/failure cleanup, the single "now"/random/request-id
  inlet and the runtime scheduler for waits/backoff/attempt bookkeeping.

### Why this architecture is testable

Classic tests need a database, clock or email mock to exercise a lending rule; end-to-end
tests are tightly coupled to implementation details, slow, break on every evolution, and real
providers/databases may not be available locally. The five-layer split makes verification
industrial:

- Each task machine has a finite declared state/event/outcome set → bounded exhaustive
  traversal gives strong confidence over its transitions and failure paths.
- Private pure functions take explicit inputs (time, money passed in) → enumerable input
  domains can be exhaustively tested with complete certainty; larger domains use property
  tests plus invariants for statistical confidence.
- Host wiring/ordering/lifecycle can be tested with scripted test doubles that are **machines**,
  not fixed stubs, returning success/failure/delayed/ambiguous outcomes in arbitrary order;
  no real database, clock or email provider is needed.
- Contract tests run the same neutral operation shape/result classes against both SQLite and
  PostgreSQL (or two email providers) without a central contract layer.
- End-to-end tests remain useful for integration, but they are no longer the main source of
  confidence and no longer cast a wide, brittle failure net over unrelated implementation
  details.

## Boundaries that stay after the recording

- Every exposed component/plugin operation is declared by its own task machine with states,
  permits/events and typed outcomes; implementation pure functions stay private inside the
  feature file. There is no "where a real process exists" exception.
- Components never call, name or drive plugins; they emit neutral permits/events and receive
  declared neutral results through host wiring. Only the host knows both sides.
- Components/plugins classify failure facts/ambiguity; the host flow task machine decides
  logical retry/recovery/stop/next. Plugins/components never encode retry/terminal policy.
- Runtime scheduling (wait/timer/backoff/attempt bookkeeping) lives outside business task
  machines; host flow tables contain only logical states/outcomes.
- Data records carry recorded facts only; operation states live in task machines; derived
  values are computed, not stored as status.
- The host is the single actor, single writer of shared data and single inlet for
  "now"/randomness/request identifiers.
- Component/plugin boundaries follow business responsibility/answer sets; split only when
  maintenance is hard because several business responsibilities coexist; do not split by
  noun, technical role, file size or symmetry, and do not create a universal contract layer.
- Kernel holds only machine-checkable declaration forms, no business nouns or rules; the
  format is checked automatically because verification must be industrialised with production.
