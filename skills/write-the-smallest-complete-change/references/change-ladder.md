# The smallest complete change ladder

Take the first rung that **fully** solves the task. "Fully" means the requirement is met, the change surface is
updated, and nothing the user asked for or the code must preserve was silently dropped.

## Before the ladder: the change surface

Read the code the change actually touches before choosing a rung. List:

- **callers** of every function, method or export you will change;
- **tests** that exercise the affected behavior, and the assertions they make;
- **fixtures** and sample data that encode the old shape or value;
- **config**, schemas, manifests, environment examples and generated files;
- **exports** and public entry points that expose the changed behavior.

That list is the scope of the change. It is not an invitation to add features beyond the request, and it is not
optional: a rung below that breaks a listed item is not a complete answer.

Also check what the change could break for users — data it would destroy or expose, callers that stop working —
and include those items in the change surface.

## The six rungs

### 1. Does this feature need to exist?

If the request does not require a feature, option, flexibility or extra path, do not build it. Skip it and name
what was skipped in one sentence so the user knows it was a decision, not an oversight. A vague request gets the
smallest version that does the core job, with the omitted parts stated.

### 2. Already in this codebase?

If the project already has a helper, component, service or pattern for the job, use it the way the surrounding
code does. Do not reimplement it locally, copy-paste a near-duplicate, or add a parallel helper with a different
shape. Match the existing usage and conventions.

### 3. Standard library or platform feature?

Use the language's standard library or the platform's native feature rather than writing the mechanism yourself.
If the project already has its own component or pattern for that concern, the project's existing usage wins
(rung 2): a house component beats a native widget when the codebase standardizes on it.

### 4. Already-installed dependency?

Use a dependency the project already installs instead of writing the same thing by hand. Never add a new
dependency for a few lines of code; a new dependency carries version, security and supply-chain cost far beyond
the lines it replaces.

### 5. Can it be one readable line?

If the whole change is one line a reader understands at a glance, keep it one line. A one-liner that needs
decoding is not short: prefer the clearer form even if it takes two lines.

### 6. Otherwise, the smallest workable code

Write the minimum code that fully works. Once you know everything the change must touch, the shortest working
diff wins. Keep values in the form the platform already gives you rather than converting or wrapping them for
appearance.

## Applying the change discipline

- **Preserve structure and conventions.** Keep the codebase's existing layers, interfaces, naming and file
  layout. Do not restructure an area as a side effect of a small change.
- **Deletion beats addition.** Prefer removing code, a branch, a parameter or a helper over adding a parallel
  path.
- **No unrequested abstractions, wrappers, options, configuration, boilerplate or "for later" code.** If nobody
  asked for extensibility, do not build extension points.
- **Comments say only the why the code cannot show, in one line.** Do not narrate what the code already says.

## Worked shapes

| Situation | First satisfying rung and response |
| --- | --- |
| User asks for a "flexible export system" for one current format | Rung 1: implement the one format, state in one sentence that pluggable formats were skipped |
| Project has a `retry_with_backoff` helper and the new client needs retries | Rung 2: call the existing helper the same way its other callers do |
| Need to parse a standard date string | Rung 3: use the standard library parser; do not hand-roll splitting |
| Project already installs a validation library and needs one schema check | Rung 4: use the installed library; do not add a second or hand-roll the rule |
| Need to clamp a value to a range | Rung 5: keep the readable one-liner |
| Bug appears in a helper called from three entry points | Not a rung choice: grep all callers, fix the root cause once in the helper, and keep its error handling and validation |
| A new pure feature also needs a task machine | Rung 6: put its pure values, pure functions and task machine in one feature file that callers use directly; do not add a separate wrapper/task-machine file |
