#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install.sh [options] [skill ...]

Installs the named skills, or every skill under skills/ when none is named.

Options:
  --dest DIR   install into DIR (default: $CLAUDE_SKILLS_DIR or ~/.claude/skills)
  --link       symlink each skill to this repository instead of copying it
  --force      with --link, replace an installed copy that is a real directory
  --dry-run    print what would be done, change nothing
  -h, --help   show this help

A copy leaves out evals/ and replaces the installed copy, removing files the
repository no longer has.
EOF
}

repo=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
dest=${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}
mode="copy"
force=0
dry_run=0
names=()

while (($#)); do
  case $1 in
    --dest) [[ $# -ge 2 ]] || { echo "install.sh: --dest needs a directory" >&2; exit 2; }; dest=$2; shift 2 ;;
    --link) mode="link"; shift ;;
    --force) force=1; shift ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "install.sh: unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) names+=("$1"); shift ;;
  esac
done

if ((${#names[@]} == 0)); then
  for dir in "$repo"/skills/*/; do
    [[ -f $dir/SKILL.md ]] && names+=("$(basename "$dir")")
  done
fi

for name in "${names[@]}"; do
  if [[ ! -f $repo/skills/$name/SKILL.md ]]; then
    echo "install.sh: no skill named '$name' under $repo/skills" >&2
    exit 1
  fi
done

run() {
  if ((dry_run)); then
    printf '%q ' "$@"; echo
  else
    "$@"
  fi
}

verb() {
  if ((dry_run)); then echo "$2"; else echo "$1"; fi
}

run mkdir -p "$dest"
for name in "${names[@]}"; do
  src=$repo/skills/$name
  target=$dest/$name
  if [[ $mode == link ]]; then
    if [[ -d $target && ! -L $target ]]; then
      if ((!force)); then
        echo "install.sh: $target is a directory, not a link; pass --force to replace it" >&2
        exit 1
      fi
      run rm -rf "$target"
    fi
    run ln -sfn "$src" "$target"
    echo "$(verb linked "would link") $name -> $src"
  else
    [[ -L $target ]] && run rm "$target"
    run rsync -a --delete --exclude evals/ "$src/" "$target/"
    echo "$(verb copied "would copy") $name -> $target"
  fi
done
