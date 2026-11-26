#!/usr/bin/env bash
set -eu
git init -q -b main .
git config user.name "Eval User"
git config user.email "eval@example.com"
git remote add origin git@github.com:example/billing.git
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
git add -A
git commit -q -m "feat(invoice): add invoice total"
git checkout -q -b fix/42-quantity-in-total
cat > invoice/total.py <<'PY'
def total(lines):
    return sum(line["price"] * line["quantity"] for line in lines)
PY
