---
name: code-comment-convention
description: What a code comment may say and what it must not. No comment is the default; documentation-generator comments are required but short; a complex algorithm the documentation does not cover is explained; nothing restates the documentation (it is cited only where the documentation requires a link or identifier), records how the code came to be, or narrates the code. Applies to every language and to cleanups of existing comments.
when_to_use: When writing or changing code, when reviewing a diff, and when the user asks to clean up comments in existing code.
---

# Code Comment Convention

**No comment is the default. When unsure whether a comment is needed, do not write it.**

## The deletion test

For any comment, ask: if it were deleted, would a competent reader who has the code and the project's documentation change this code wrongly, or be stuck? If not, it does not belong. A comment that passes only by restating the documentation, the history or the code fails.

Answering the test needs evidence: before deleting a statement, find it in the documentation or see that the code makes it obvious. A statement you cannot find is not deleted; it stays as a contract or a trap, cut to its core.

## Required comments

1. **What a documentation generator reads** (godoc, TypeDoc, Sphinx and the like), in the generator's format and placement (Go: directly above the declaration, starting with its name; TypeScript: a `/** */` block with TypeDoc tags):
   - the package or file header: what it provides, one or two sentences;
   - every exported type, field, interface, function, method, constant and variable: its contract, meaning what it is, the values it accepts, what it returns, its errors and side effects, and concurrency or ownership where they apply. Defaults, timeouts and limits a caller meets, how failures map to errors or status codes, and what happens on a panic are part of the contract.

   Complete means every applicable point of the contract is there, not that it is long: usually one to three sentences. A contract comment carries no rationale, no design story and no comparison with alternatives.
2. **A complex algorithm the documentation does not cover**: the idea, the key steps and why they are correct, and the cost when it matters, where it is implemented.
3. **Every test function**: one sentence saying what it tests, the behaviour or case, not the steps or the assertions.

## Allowed, sparingly

- **A trap**: a fact without which someone would change the code wrongly, such as an order that must not change, a workaround for a library defect, or where a constant comes from. One sentence; if it needs more, it is probably design and belongs in the documentation. A trap stays even when the documentation also states it: someone changing this code must see it here.
- **A `TODO`** with its tracking issue on the repository's hosting platform: `TODO(#123): ...`. A local issue file's number (an issue kept as a file rather than on a platform) is not durable and is never cited; without a hosted issue, write no `TODO`.

## Never

- **Content the documentation carries**, except a trap as above: design, rules, limits, responsibilities, requirements, rationale. Removing the citation (`the design says`, a requirement id, a document path) and keeping the sentence is not a fix: the content itself goes. References to documents follow the documentation's own rules: where it requires code to carry a link or an identifier (a slug, a requirement id), add exactly that, in the form it prescribes, and nothing of the content; where it requires none, add none.
- **History**: previous behaviour, what it replaced, what used to be hand-written, review findings, tasks, dates, names, "temporary", "today", "still".
- **Narration**: what the next lines do, a restated name or type, a test's steps or assertions.
- **Commented-out code.**

A comment longer than three lines, other than an algorithm explanation, is almost always one of these; recheck it.

## Examples

```go
// Bad: the rule is the design's; dropping "the design's" would not fix it.
// realmOf returns the endpoint the route was mounted on. Off the mounted route
// it is empty and the challenge is written with an empty realm, which is the
// design's rule for this face.
// Good: delete it. The name and the code say what it returns.
```

```go
// Bad: a limit the documentation states, with its citation removed.
// SAML's ACS takes a 512 KiB body limit; the bound is applied here, so an
// oversized POST is refused rather than read.
// Good: no comment; the constant is named and the documentation states the limit.
```

```go
// Bad: a test's steps narrated.
// TestUnknownTenant builds a rig, registers two tenants, sends a GET for a third,
// reads the recorder, checks the status is 404 and checks the audit log is empty.
// Good: one sentence on what is tested.
// TestUnknownTenant checks that reading a tenant that does not exist is a 404
// and leaves no audit record.
```

```go
// Good: a contract, short and complete.
// Lookup returns the tenant with the given ID. It returns ErrNotFound when no
// such tenant exists. Safe for concurrent use.
```

```go
// Good: a trap in one sentence.
// Close the reader before Commit: Commit waits for it.
```

```go
// Bad (over-deletion): this trap was deleted although changing the code needs it.
// Scan, Row and Rows bypass the Find callbacks, so they need the tenant filter too.
// Good: keep it, even if the documentation also says it.
```

## When changing code

- A comment on a line you change follows this skill in the same change; a stale comment is a defect.
- Comments in code you do not touch wait for a dedicated cleanup.
- A review returns a comment that breaks this skill like any other defect, as a minor item: it does not block merging on its own.

## Cleaning up existing code

When the user asks for a cleanup of a scope:

1. Count comment lines in the scope before starting.
2. Read the documentation that covers the scope first; whoever cleans a part reads the documentation for that part. Then apply the deletion test to every comment, with its evidence. Deleting is the default; a comment stays only if it is required or passes the test. Do not reword a comment to keep it.
3. Shorten what stays to its required or allowed core.
4. Change comments only, never code; move nothing into the documentation. If a deleted statement seems missing from the documentation, list it in the report instead.
5. Report the comment-line count before and after. A cleanup of comment-heavy code that removes little has not applied the test; one that leaves exported identifiers, tests or traps without their comment went too far. Either way, redo it.

The cleanup lands as its own change.

## Language

Comments follow the project's language rule for code; English when it has none.
