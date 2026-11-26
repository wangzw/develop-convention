#!/usr/bin/env bash
set -eu
git init -q -b main .
git config user.name "Eval User"
git config user.email "eval@example.com"
cat > CLAUDE.md <<'MD'
# billing

## Commit Convention

Supplements the `commit-convention` skill.

### Scopes

- `invoice`: `invoice/`
- `all`: cross-cutting changes
- `repo`: repository-level configuration
MD
mkdir invoice
cat > invoice/total.py <<'PY'
def total(lines):
    return sum(line["price"] for line in lines)
PY
printf '/.workflow/\n' > .gitignore
git add -A
git commit -q -m "feat(invoice): add invoice total"
git checkout -q -b fix/7-quantity-in-total
cat > invoice/total.py <<'PY'
def total(lines):
    return sum(line["price"] * line["quantity"] for line in lines)
PY
mkdir -p .workflow/issues
cat > .workflow/issues/7.md <<'MD'
title: Invoice total ignores quantity
type: Bug
initiator: alice
handler: engineer
state: In progress
close reason:
target version: 1.3.0

## Completion criteria

The invoice total multiplies each line's price by its quantity.
MD
