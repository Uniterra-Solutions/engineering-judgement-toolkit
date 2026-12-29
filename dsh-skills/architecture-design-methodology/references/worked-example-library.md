# Worked example — library lending system: kernel and data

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

Placed side by side, the structural change recorded so far is:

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

| Concern | Classic architecture | Five-layer placement so far |
| --- | --- | --- |
| Lifecycle state | `status` strings on `copy`, `member` and `loan`; checks repeated in controller and service | Data records carry no status. Each component declares the task machine for its flow (for example a lookup that succeeded, is being retried, or failed) using the kernel form |
| Decision owner | Split between controller and service; the same state is inspected in several places | Kernel contains form only; data contains shape only; components own the lending requests and their task machines |
| Data | Model classes mix fields, status and helper methods; rows mirror database tables | `data/` contains pure records: fields and types only, with no methods, judgement or I/O |
| Time, money and identity | Service calls `now()`, computes fines inline and reads member rows | `Instant` and `Money` are values passed in; data never reads a clock or computes policy |
| Database, email and identity | Repository and email SDK called directly from service code | Each replaceable provider is a plugin adapter (SQLite/PostgreSQL, Google Mail, EdDSA); the host composes them and owns writes |
| Change impact | Replacing email or payment touches lending code; changing storage can change model shape | Kernel and data stay unchanged when an external provider or storage implementation changes |
| Test oracle | Lending tests need a database, a clock or an email mock | Kernel tests check rejection of malformed declarations; data tests check shapes and boundaries; behaviour tests come with later layers |

The contrast is the point of the transformation: the classic tree names technical layers
(web, service, repository, model, db), while the new tree names **who owns each declaration**
(kernel, data, components, plugins, host).

## Working interpretation

- **Object**: book, copy, member, loan record and fine.
- **Operation**: eligibility, due-date, overdue and fine calculations, and the borrow, return
  and renew decisions.
- **Task**: one loan's lifecycle from start to return or close.
- **Actor**: the library system as a whole, handling one task after another over shared state.

The five layers place those pieces by whose declaration is read by whom. This reference records
only the two lowest layers now.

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
├── components/
│   ├── book_management.*        # book lookup, copy status, shelf/loan changes
│   ├── member_management.*      # membership lookup/register/cancel, fine records
│   └── loan_record_management.* # loan-record CRUD
├── plugins/
│   ├── email_google.*           # Google Mail adapter: CRUD + webhook
│   ├── db_sqlite.*              # SQLite adapter: CRUD atomic operations
│   ├── db_postgres.*            # PostgreSQL adapter: CRUD atomic operations
│   └── identity_eddsa.*         # EdDSA-style identity adapter: verify/compare/search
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

The concrete loan lifecycle will be declared later by the layer that owns it, using this form.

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

## Components — atomic operations and task machines

A data record is only data: `Book`, `Copy`, `Member`, `LoanRecord` and `Fine` carry no
lifecycle state of their own. **State belongs to the flow.** A flow that looks up a book may
succeed, may be interrupted halfway by a dropped connection, and must then either retry or
return a named failure reason. That progress and outcome belong to a task machine declared
with the kernel form; it is not a `status` field on the book or on the loan record.

Each component exposes atomic operations over pure data and owns the task machines for the
flows around those operations. It does not open a socket, read a clock or call a database;
the later plugin and host layers supply those.

### `components/book_management.*`

- Atomic operations: look up a book, look up a copy's loan situation, change a book
  (place on shelf or take off shelf), change a loan situation.
- Its task machines own the progress and outcomes of these operations, including the
  halfway-failure question (retry or return a named failure reason).

### `components/member_management.*`

- Atomic operations: look up membership, register a member, cancel a membership, record
  fines.
- If fine rules grow too complex, they may be split into an independent fine-rule component;
  that split is left open rather than decided here.
- Its task machines own the progress and outcomes of membership and fine-record flows.

### `components/loan_record_management.*`

- Atomic operations: create, read, update and delete loan records (CRUD).
- Its task machines own the progress and outcomes of loan-record flows, including retry and
  failure reporting when a flow does not complete.

## Plugins — replaceable external adapters

A plugin is the replaceable implementation of one accidental concern. It exposes atomic
operations and its own task machines in a shape the component understands; it does not name
the host or another plugin. A component never names a plugin.

### `plugins/email_google.*`

Google Mail adapter with the usual create/read/update/delete operations plus a webhook for
incoming mail events. Another email provider is another plugin with the same shape.

### `plugins/db_sqlite.*` and `plugins/db_postgres.*`

One database adapter per storage engine. Each exposes CRUD atomic operations; SQLite and
PostgreSQL are separate plugins so switching the store does not change the component or data
shapes.

### `plugins/identity_eddsa.*`

EdDSA-style identity verification adapter (for example Ed25519) with basic verification,
comparison and search operations. Other signature or identity formats become their own adapter
plugins.

## Host — global flows, notification and runtime

The host is the largest actor. It owns global state and is the only writer of shared data. Its
components compose the tasks of the lower layers into global flows; the runtime wires them
together and supplies the real I/O, clock and storage adapters.

### `host/member_management.*`

Global member flow: composes the `member_management` component with the identity verification
plugin (and the fine-record flow) into one hosted flow.

### `host/book_management.*`

Global book flow: composes the `book_management` component and its tasks with the host's
storage and lookup wiring.

### `host/loan_record_management.*`

Global loan-record flow: composes the `loan_record_management` component and its tasks with
the hosted storage and member/book flows.

### `host/notification.*`

Global notification flow: notifies users and delivers webhooks through the email and other
provider plugins.

### `host/runtime.*`

The main runtime: wires the five host components together into one running system.

## Boundaries that stay after the recording

- Components declare abstract requests and task machines; they do not name plugins, the host,
  databases, mail providers or identity formats.
- Plugins hold replaceable provider specifics and are named only by host wiring.
- Data records stay state-free; task progress and outcomes live in task machines.
- The host is the single writer of shared data; providers and storage are reached through
  plugins.
