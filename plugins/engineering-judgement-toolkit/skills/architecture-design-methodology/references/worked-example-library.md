# Worked example — library lending system: five layers

This reference turns a small classic three-layer library lending application into the
five-layer, four-element architecture. All five layers are recorded here: kernel, data,
components, plugins and host.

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
  the same lifecycle as strings;
- the service mixes lending rules, due dates, fines, database writes, the wall clock and the
  email SDK in one place;
- changing a notification or payment provider touches lending code;
- tests need a database, a clock or an email mock to exercise a lending rule.

## Classic vs five-layer contrast

Placed side by side, the structural change is:

```text
classic three-layer / MVC             five-layer separation
──────────────────────────             ──────────────────────
web/         controller + status      kernel/      only declaration forms
service/     rules + clock + DB       data/        pure records (no lifecycle, no judgement)
             + email SDK              components/  atomic operations + task machines
repository/  SQL access               plugins/     email, DB and identity adapters
model/       fields + status + ifs    host/        global flows, notification and runtime
db/          status rows
```

| Concern | Classic architecture | Five-layer placement |
| --- | --- | --- |
| Lifecycle state | `status` strings on `copy`, `member` and `loan`; checks repeated in controller and service | Data records carry no status. Every exposed atomic operation is declared by a task machine with states and typed outcomes (for example a lookup that succeeded, is waiting/retrying, or failed with a named reason) using the kernel form |
| Decision owner | Split between controller and service; the same state is inspected in several places | Kernel contains form only; data contains shape only; components own the lending requests and their task machines |
| Data | Model classes mix fields, status and helper methods; rows mirror database tables | `data/` contains pure records: fields and types only, with no methods, judgement or I/O |
| Time, money and identity | Service calls `now()`, computes fines inline and reads member rows | `Instant` and `Money` are values passed in; data never reads a clock or computes policy |
| Database, email and identity | Repository and email SDK called directly from service code | Each replaceable provider is a plugin adapter (SQLite/PostgreSQL, Google Mail, EdDSA); the host composes them and owns writes |
| Change impact | Replacing email or payment touches lending code; changing storage can change model shape | Kernel and data stay unchanged when an external provider or storage implementation changes |
| Test oracle | Lending tests need a database, a clock or an email mock | Kernel tests reject malformed declarations; data tests check shapes; each operation task machine is tested by bounded exhaustive traversal and scripted doubles; private pure functions are tested exhaustively or by properties; host tests check wiring and lifecycle |

The contrast is the point of the transformation: the classic tree names technical layers
(web, service, repository, model, db), while the new tree names **who owns each declaration**
(kernel, data, components, plugins, host).

## Working interpretation

- **Object**: book, copy, member, loan record and fine.
- **Operation**: eligibility, due-date, overdue and fine calculations, and the borrow, return
  and renew decisions; each exposed operation is declared by its own task machine.
- **Task**: each operation's task machine (for example register member, cancel membership,
  look up book) plus the cross-operation loan flow that drives those tasks.
- **Actor**: the library system as a whole, handling one task after another over shared state.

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
├── components/                  # each operation is declared by a task machine
│   ├── book_management.*        # lookup/copy status/shelf/loan-change operations
│   ├── member_management.*      # lookup/register/cancel/fine-record operations
│   └── loan_record_management.* # loan-record create/read/update/delete operations
├── plugins/                     # each adapter operation is declared by a task machine
│   ├── email_google.*           # Google Mail task: CRUD + webhook
│   ├── db_sqlite.*              # SQLite task: CRUD operations
│   ├── db_postgres.*            # PostgreSQL task: CRUD operations
│   └── identity_eddsa.*         # EdDSA task: verify/compare/search operations
└── host/
    ├── member_management.*      # global member flow (member component + identity)
    ├── book_management.*        # global book flow
    ├── loan_record_management.* # global loan-record flow
    ├── notification.*           # notify users, webhook delivery
    └── runtime.*                # composes the host components into the runtime
```

## Kernel — the two declaration forms

Kernel contains no library facts. It defines only **how** a state machine is written and
**how** a data model is declared, so every layer declares its own states and data in one
machine-checkable shape.

### `kernel/state_machine.*`

The form for declaring a state machine: the states, the events, the transition table, the
initial position, and the result or permit each accepted event hands out. It must let a
machine check that every state-event cell is answered, unreachable states are reported, and
duplicate targets are visible. It contains no concrete library state or event names.

The concrete operation task machines (register member, cancel membership, book operations,
loan-record operations, plugins and host flows) are declared in their owning layers below using
this form.

### `kernel/data_model.*`

The form for declaring a record: named fields, one type per field, and one spelling for
shared value kinds. It gives every declaration the same shape and lets the checker reject a
field without a type. It defines no concrete record fields and has no write entry point;
writes belong to the host.

### What must not appear in kernel

No `Book`, `Member`, `Loan`, `Borrowed`, `Returned`, `Overdue`, fine amount or any other
business noun. No business rule, I/O, clock, network or third-party type. If a form cannot
express a state machine or record, upgrade the form rather than hand-writing a second shape.

## Data — pure shared values

Data contains only fields and types: no methods, no judgement, no I/O and no clock reads.
A type is shared here only when more than one position needs its shape. Private types stay in
the component or plugin that declares them.

### `data/shared.*`

Shared value shapes used by the record types, declared once so every layer spells them the
same way: `BookId`, `CopyId`, `MemberId`, `LoanId`, `FineId`, `Text`, `Instant` and `Money`.
An `Instant` or `Money` value is supplied by the caller; data does not read a clock or perform
currency policy.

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
| `cancelled_at` | `Option<Instant>` | Recorded cancellation instant, if cancelled |

### `data/loan_record.*` — `LoanRecord`

| Field | Type | Meaning |
| --- | --- | --- |
| `loan_id` | `LoanId` | Loan identifier |
| `copy_id` | `CopyId` | Borrowed copy |
| `member_id` | `MemberId` | Borrowing member |
| `borrowed_at` | `Instant` | When the copy was borrowed |
| `due_at` | `Instant` | Recorded due instant for this loan |
| `returned_at` | `Option<Instant>` | When the copy was returned, if returned |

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

No lifecycle stage (`Borrowed`, `Returned`, `Overdue`) and no status field that tries to
replace a state machine: those states belong to a task declaration made with the kernel form.
No methods such as `is_overdue()` or `calculate_fine()`; those judgements belong to a later
layer. No clock read, network call, database access, email SDK type or mutable global.

## Components — private pure functions declared through task machines

A data record is only data: `Book`, `Copy`, `Member`, `LoanRecord` and `Fine` carry no
lifecycle state of their own. **Operations do have state.** Looking up a book, registering a
member or updating a loan record can be pending, waiting, succeeded or failed; those are
states of the operation, not fields on the data. That is why every exposed atomic operation
is declared by a task machine using the kernel form.

Inside each component the judgement is written as **private pure functions**; the task
machine is the only public door. A simple lookup still declares its own states and outcomes
(for example requested → succeeded / failed); a complex operation declares a richer machine
with named failure kinds (for example not found, conflict, unavailable, refused). The caller
receives typed permits/outcomes and must handle every outcome exhaustively. In Rust the
compiler's exhaustive `match` on the outcome enum forces the caller to cover every possible
result instead of guessing what a raw return value means.

The host flow decides what to do next from those outcomes: retry from a retryable failure,
stop on a terminal one, or advance on success. The component does not open a socket, read a
clock or call a database.

**Why use a task machine instead of exposing the private function directly?** A raw function
would return one value or error and hide whether the operation was pending, waiting, partial
or failed; the host would have to guess which errors are retryable, duplicate the operation's
state in its own flow, and remember what to do for every failure string. With a task machine,
the operation's state has one owner, the typed outcome enum makes Rust force an exhaustive
`match` at the caller (a new failure variant becomes a compile error everywhere), named
failure outcomes let the host choose retry/stop without parsing, and private pure functions
stay free to change behind the stable declaration. The machine is small for a simple lookup
and rich only where the operation has many failure kinds.

### `components/book_management.*`

Each of the following is its **own task machine**, with private parsing/lookup judgement
functions and typed outcomes. The host receives permits for storage I/O, sends the result
back as an event, and matches every outcome exhaustively.

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `LookupBook` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadBook(book_id)` | `Found(Book)`; `Failed(BookFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `LookupCopyLoanSituation` | `Idle` → `AwaitingStore` → `Found` / `Failed` | `ReadCopyLoans(copy_id)` | `Found(Vec<LoanRecord>)`; `Failed(BookFailure::NotFound \| StoreUnavailable \| PermissionDenied)` |
| `ChangeBookShelf` | `Idle` → `AwaitingStore` → `Changed` / `Failed` | `WriteBookChange(book_id, shelf_change)` | `Changed(Book)`; `Failed(BookFailure::NotFound \| Conflict \| StoreUnavailable \| PermissionDenied)` |
| `ChangeLoanSituation` | `Idle` → `AwaitingStore` → `Changed` / `Failed` | `WriteLoanSituation(copy_id, change)` | `Changed(LoanSituation)`; `Failed(BookFailure::LoanNotFound \| Conflict \| StoreUnavailable \| PermissionDenied)` |

The private functions decide what a book lookup or shelf/loan change means; the host only
sees the task machine and its typed result.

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

If fine rules grow too complex, they may be split into an independent fine-rule component;
that split is left open rather than decided here, but the fine-recording operation still has
its own task machine and typed outcomes.

#### Example transition table: `RegisterMember`

| state | event | next state | permit / outcome |
| --- | --- | --- | --- |
| `Idle` | `RegisterMember(input)` valid | `AwaitingStore` | permit `StoreMember(member)` — host writes to the database |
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

The host drives the task machine: it receives the `StoreMember` permit, performs storage I/O
through a plugin/host adapter, sends `MemberStored` or `StoreFailed` back as an event, and
matches the outcome exhaustively. A retryable failure such as `StoreUnavailable` lets the
host choose to retry; `AlreadyRegistered` or `PermissionDenied` tells it to stop. The host
never guesses what the operation returned and never calls the private validation function
directly.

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
carries state and typed outcomes. The host decides whether an outcome such as
`StoreUnavailable` is retried or terminal, and matches every variant exhaustively.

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

## Plugins — replaceable external adapters declared through task machines

A plugin is the replaceable implementation of one accidental concern. Every adapter operation
is declared by its own task machine in a shape the component understands, over **private**
pure functions; it does not name the host or another plugin. A component never names a plugin.
Each task machine carries its own typed failure outcomes so the host can decide retry or stop.

### `plugins/email_google.*`

| operation (task machine) | states | permit to host | typed outcomes and failure kinds |
| --- | --- | --- | --- |
| `CreateMail` / `ReadMail` / `UpdateMail` / `DeleteMail` | `Idle` → `AwaitingProvider` → `Succeeded` / `Failed` | `SendProviderRequest(op)` | success payload; `Failed(MailFailure::Unauthorized \| NotFound \| RateLimited \| ProviderUnavailable \| Rejected \| MalformedResponse)` |
| `ReceiveWebhook` | `Idle` → `AwaitingProvider` → `Received` / `Failed` | `ReadWebhook` / `AcknowledgeWebhook(event_id)` | `Received(events)`; `Failed(WebhookFailure::Unauthorized \| Malformed \| ProviderUnavailable \| Rejected)` |

Email and provider details stay private; another email provider is another plugin with the
same task-machine shapes and its own internal pure functions.

### `plugins/db_sqlite.*` and `plugins/db_postgres.*`

One database adapter per storage engine. Each CRUD operation is a separate task machine with
the same operation shape across engines; SQLite and PostgreSQL are separate plugins, so
switching the store changes no component or data shape.

| operation (task machine) | states | permit/outcome boundary |
| --- | --- | --- |
| `CreateRecord` / `ReadRecord` / `UpdateRecord` / `DeleteRecord` | `Idle` → `AwaitingStore` → `Succeeded` / `Failed` | SQL is private; typed outcomes `Succeeded(result)` or `Failed(StoreFailure::Unavailable \| NotFound \| Conflict \| ConstraintViolation \| PermissionDenied \| StorageFull)` |

### `plugins/identity_eddsa.*`

EdDSA-style identity verification adapter (for example Ed25519). Verification, comparison and
search are separate task machines with their own failure outcomes; other signature or
identity formats become their own adapter plugins with the same task-machine shape.

| operation (task machine) | states | typed outcomes and failure kinds |
| --- | --- | --- |
| `VerifySignature` | `Idle` → `AwaitingInput` → `Verified` / `Rejected` / `Failed` | `Verified { signer }`; `Rejected(VerifyFailure::BadSignature)`; `Failed(VerifyFailure::MalformedSignature \| MalformedPublicKey \| UnsupportedAlgorithm)` |
| `CompareKeys` | `Idle` → `AwaitingInput` → `Equal` / `Different` / `Failed` | `Equal` / `Different`; `Failed(InputFailure::MalformedKey \| UnsupportedAlgorithm)` |
| `SearchKey` | `Idle` → `Searching` → `Found` / `NotFound` / `Failed` | `Found(key)` / `NotFound`; `Failed(InputFailure::MalformedKey \| UnsupportedAlgorithm \| StorageUnavailable)` |

## Host — global flows, notification and runtime

The host is the largest actor. It owns global state and is the only writer of shared data. Its
components compose the tasks of the lower layers into global flows; the runtime wires them
together and supplies the real I/O, clock and storage adapters. Host flow components drive
lower task machines, receive typed permits/outcomes, match every outcome exhaustively, and
decide retry/stop/next-task from the outcome kind.

### `host/member_management.*`

Global member flow: drives the `member_management` component tasks and the identity
verification plugin tasks (and the fine-record flow), handling every typed outcome and
choosing retry/stop/next step.

### `host/book_management.*`

Global book flow: drives the `book_management` component task machines over the host's
storage and lookup ports, matching each outcome and choosing the next step.

### `host/loan_record_management.*`

Global loan-record flow: drives the `loan_record_management` task machines with the hosted
storage and member/book flows, handling every failure outcome explicitly.

### `host/notification.*`

Global notification flow: drives the email and other provider plugin task machines to notify
users and deliver webhooks, deciding retry or stop from typed outcomes.

### `host/runtime.*`

The main runtime: wires the five host components together into one running system.

## Boundaries that stay after the recording

- Every exposed component/plugin operation is declared by a task machine with its states,
  permits and typed outcomes; implementation pure functions stay private inside the feature.
- Components do not name plugins, the host, databases, mail providers or identity formats.
- Plugins hold replaceable provider specifics and are named only by host wiring.
- Data records stay state-free; operation states, progress and failure outcomes live in task
  machines.
- Host flow components drive task machines, match every outcome exhaustively, and choose
  retry/stop/next task from the named outcome; the host is the single writer of shared data.
