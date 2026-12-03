# Code comments: what authors write and reviewers check

Read this when your brief has you write or change source code, or review such a change. It is enough to write
compliant comments on its own. When your brief names a project comment guide, that guide wins where the two differ.
The same lasting-facts rule holds for everything else you write in the project (commit messages, documents, file
names): see `durable-writing.md`.

The reader opens one file in an IDE, knows the language, and knows little about this project. They should get the
point in seconds. **Length is a cost**: every sentence must carry information the reader would otherwise lose.

## What a comment is for

A comment says what the code cannot show:

- the item's role and purpose, and where it fits in the architecture (its main collaborators);
- design constraints and invariants that hold at that point;
- why this design was chosen, and which alternative was rejected and why;
- the one or two behaviours a reader would not expect (for example: `NaN` equals `NaN`; record fields compare in
  any order).

The code decides what an item does and how; the spec decides why it exists. A comment never restates names, types,
parameter lists or obvious control flow, and never walks through a body or a `switch` case by case.

A comment describes actual behaviour. It never claims compliance the code does not show. If code and spec disagree,
the comment states what the code does and your report records the mismatch as a finding.

## Only lasting facts

A comment stays true as long as the code does not change. So it never contains:

- how or when the work was done: task, brief, ruling, finding or ticket ids (including the ids in your brief, such
  as `T2.1` or `R-04`), sprints, phases, stages, review rounds, plan or report names, dates, people or agents;
- change history: "now", "previously", "no longer", "fixed", "added", "new", "updated to", "since";
- status that goes stale by itself: test counts, "not yet implemented", whether a capability is established.

Allowed: spec section numbers (`§A.7`) and names the spec itself defines (invariants, requirements, capability rows),
when that name is the point of the sentence. A known limitation is a lasting fact while it holds: describe the
behaviour ("returns `pending` when …"), without a ticket id.

Write full sentences in plain present tense: no capitals for emphasis, no arrows or shorthand chains, no stacked
parentheses. Use the project's term for each concept; the identifier in the code wins over any prose synonym.

## Shapes and budgets

Shown in TypeScript/TSDoc syntax; use the language's own doc-comment form.

| Item | Comment | Hard limit |
|---|---|---|
| File header (first comment, before imports) | one-line summary; a link to the owning spec section, when the project has specs; 2–4 sentences on what lives here and what new code belongs here; 1–3 sentences on its role in the system and its collaborators | about 25 lines of prose |
| Exported function or class | 1–3 sentences of purpose, 1 on how it fits; `Strategy:` 1–3 sentences only for a loop, more than 5 branches or more than 15 lines; a required `@example` | 3–10 lines usual, 20 maximum including the example |
| Exported type, interface, constant | purpose and meaning; member comments only where name and type do not say it | 1–3 lines, 8 maximum |
| Non-exported helper | 1–2 sentences, or nothing when name and signature say it all | 8 lines |
| `//` line comment | remove; keep only a non-obvious invariant at that exact line or a workaround for an external bug, as one line of at most about 110 characters on its own line above the statement | one line |

When the file's first statement is a declaration, that declaration has its own doc comment so the header is not
taken for it.

`@param`, `@returns` and `@throws` appear only when they add what the signature does not show: units, invariants,
ownership or mutation, error conditions. An `@example` calls the item with its real signature and real collaborators
from this codebase and never invents an API; it may use any name the codebase exports, imported in the file or not
(the same-file rule below is for `{@link}` only). When setup would exceed 5 lines, show the call and name the inputs.

Over budget, cut in this order: lists of result variants or error codes the type already names, the walk through the
body, the second and third surprise. Keep the purpose, the one design reason and the costliest surprise.

Never touch comments that act as code: directives (`// @ts-expect-error`, `// eslint-disable…`), triple-slash
references, shebangs, licence headers. Existing `@deprecated` and `@internal` tags stay on their declaration.

## Links

- `{@link Symbol}` only for a symbol declared or imported in the same file. Anything else: backticks and the file once,
  as `` `betaWhnf` (`unify/core/beta.ts`) ``.
- A spec link is a relative Markdown link from the source file's directory, link text the file name without `.md`,
  then the section in plain text; the target must exist. At most about two doc links per comment; declarations cite
  only the section when the header already links the spec.

## Comments that tests read

Some tests scan source text with regular expressions and do not skip comments. A comment, and above all an example,
must not contain text such a scan counts as a write or a call site: show a call on its own
(`const flag = definiteRoot(run)`), not the object literal or member definition around it, and never write a call of
a forbidden API (`readFileSync(`, `require(`, `fetch(`) in a comment. When a file has tests of the same name, keep the names of parts the file must not depend on out of its
comments, or describe them in words.

## A compliant example

```ts
/**
 * Returns a live logic-variable id that no earlier call in this process has returned. Uniqueness is the only
 * obligation (I-A11): `termEq` compares logic variables by id.
 *
 * The counter is module state rather than an id source injected by the Engine, which would add a parameter to
 * every factory and decoder for no correctness gain. An id taken by a caller that then throws is not reused.
 *
 * @example
 * ```ts
 * const id = freshVarId()
 * ```
 */
export function freshVarId(): number {
```

Purpose and its invariant, the one design reason with the rejected alternative, one surprise, a real call.

## Checking

When your change alters behaviour, search for comments anywhere in the source that state the old behaviour, and
correct those inside your scope; list the others as findings.

Before you report, run the comment checker your brief names on every source file you changed and quote its output
in your report's Verification; when the brief says no checker is configured, say so there instead. An ERROR in what you wrote is fixed before you report;
an ERROR that was there before your change is listed as a finding. Each WARN is fixed or named in the report with
the reason it stands. A change meant to touch comments only is also proved code-identical, with the project's verifier when the brief names one, otherwise with a diff that shows only comment lines.

A checker that only warns on ids cannot tell a brief's id (`R-04`) from a spec-defined one (`R-A9`), so a passing
checker does not prove the comments clean: read every id it warns about, and every id in the changed comments when no
checker runs.

A reviewer reads the comments of the changed declarations, and any comment that states behaviour the change alters,
against the code. Blocking: a checker ERROR in what the change wrote, a comment that contradicts the code, and
process or history wording (the list under "Only lasting facts"). Other style points are non-blocking notes.
