#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: cr.sh <role> [other claude arguments]

Starts or resumes a claude session in the current directory with the given role.
Roles come from the develop-workflow skill: the role files its "Take your role"
table names. The session's system prompt gets a short instruction to read the
skill and the role file, not their contents.

  cr.sh architect             new architect session
  cr.sh engineer --resume     pick an engineer session to resume

--continue resumes the directory's latest session whatever its role; when
several roles work in one directory, use --resume and pick the session.

claude always gets --allow-account-switch (a session started with another
account can be resumed; claude honors it only with --print) and
--allow-dangerously-skip-permissions (bypassing permission checks can be chosen
in the session; it is not on at the start).

CR_SKILL_DIR is the installed develop-workflow skill; when unset,
develop-workflow under $CLAUDE_SKILLS_DIR, or under ~/.claude/skills.
CR_CLAUDE names the command or path to start, without arguments; claude when unset.
EOF
}

skill_dir=${CR_SKILL_DIR:-${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/develop-workflow}
names=()
if [ -f "$skill_dir/SKILL.md" ]; then
  while IFS= read -r ref; do
    names+=("$(basename "$ref" .md)")
  done < <(sed -n '/^## Take your role/,/^## /p' "$skill_dir/SKILL.md" | grep -o 'references/[A-Za-z0-9_-]*\.md')
fi

help() {
  usage
  echo
  if [ ! -f "$skill_dir/SKILL.md" ]; then
    echo "develop-workflow skill not found ($skill_dir/SKILL.md); run scripts/install.sh, or set CR_SKILL_DIR"
  elif [ "${#names[@]}" -gt 0 ]; then
    echo "Roles ($skill_dir): ${names[*]-}"
  else
    echo "No roles found (the Take your role table in $skill_dir/SKILL.md)"
  fi
}

role=${1:-}
if [ "$role" = -h ] || [ "$role" = --help ]; then
  help
  exit 0
fi
if [ -z "$role" ]; then
  help >&2
  exit 1
fi
shift

if [ ! -f "$skill_dir/SKILL.md" ]; then
  echo "cr.sh: develop-workflow skill not found ($skill_dir/SKILL.md); run scripts/install.sh, or set CR_SKILL_DIR" >&2
  exit 1
fi
known=0
for name in ${names[@]+"${names[@]}"}; do
  [ "$name" = "$role" ] && known=1
done
if [ "$known" -ne 1 ] || [ ! -f "$skill_dir/references/$role.md" ]; then
  echo "cr.sh: no role $role in the develop-workflow skill (roles: ${names[*]-})" >&2
  exit 1
fi

skill_dir=$(CDPATH='' cd -- "$skill_dir" && pwd)
prompt="You are the $role of this project. Your working agreement is the develop-workflow skill at $skill_dir. Read $skill_dir/SKILL.md and $skill_dir/references/$role.md in full at the start of the session, when it resumes, and after context compaction. Read $skill_dir/references/ledger.md before writing the ledger. In your first reply of a new session, settle pre-authorization with the user as SKILL.md, section \"Pre-authorization at session start\", says."
exec "${CR_CLAUDE:-claude}" --allow-account-switch --allow-dangerously-skip-permissions --append-system-prompt "$prompt" "$@"
