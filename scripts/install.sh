#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: install.sh [options] [skill ...]

Installs the named skills, or every skill under skills/ when none is named.
Installing develop-workflow also installs the command cr.sh, the session
launcher that depends on it: the script goes into the scripts directory and the
bin directory gets a symlink to it.

Options:
  --dest DIR         install skills into DIR (default: $CLAUDE_SKILLS_DIR or ~/.claude/skills)
  --scripts-dir DIR  install cr.sh into DIR (default: ~/.claude/scripts)
  --bin-dir DIR      put the cr.sh symlink into DIR (default: ~/.local/bin)
  --link             symlink each skill and the installed cr.sh to this repository
                     instead of copying
  --force            replace an installed copy that is not a link: with --link, a
                     skill or cr.sh; always, the cr.sh in the bin directory
  --dry-run          print what would be done, change nothing
  -h, --help         show this help

A copy leaves out evals/ and replaces the installed copy, removing files the
repository no longer has.
EOF
}

repo=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
dest=${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}
scripts_dir=$HOME/.claude/scripts
bin_dir=$HOME/.local/bin
mode="copy"
force=0
dry_run=0
names=()

while (($#)); do
  case $1 in
    --dest) [[ $# -ge 2 ]] || { echo "install.sh: --dest needs a directory" >&2; exit 2; }; dest=$2; shift 2 ;;
    --scripts-dir) [[ $# -ge 2 ]] || { echo "install.sh: --scripts-dir needs a directory" >&2; exit 2; }; scripts_dir=$2; shift 2 ;;
    --bin-dir) [[ $# -ge 2 ]] || { echo "install.sh: --bin-dir needs a directory" >&2; exit 2; }; bin_dir=$2; shift 2 ;;
    --link) mode="link"; shift ;;
    --force) force=1; shift ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "install.sh: unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) names+=("$1"); shift ;;
  esac
done

absolute() {
  local path=$1
  [[ $path == /* ]] || path=$PWD/$path
  while [[ $path == */ && $path != / ]]; do path=${path%/}; done
  echo "$path"
}

physical() {
  if [[ -d $1 ]]; then
    (CDPATH='' cd -P -- "$1" && pwd)
  else
    echo "$1"
  fi
}

dest=$(absolute "$dest")
scripts_dir=$(absolute "$scripts_dir")
bin_dir=$(absolute "$bin_dir")

if ((${#names[@]} == 0)); then
  for dir in "$repo"/skills/*/; do
    [[ -f $dir/SKILL.md ]] && names+=("$(basename "$dir")")
  done
fi

install_cr=0
for name in "${names[@]}"; do
  if [[ ! -f $repo/skills/$name/SKILL.md ]]; then
    echo "install.sh: no skill named '$name' under $repo/skills" >&2
    exit 1
  fi
  [[ $name == develop-workflow ]] && install_cr=1
done

refuse_unless_forced() {
  if ((!force)); then
    echo "install.sh: $1 is not a link; pass --force to replace it" >&2
    exit 1
  fi
}

if [[ $mode == link ]]; then
  for name in "${names[@]}"; do
    [[ -e $dest/$name && ! -L $dest/$name ]] && refuse_unless_forced "$dest/$name"
  done
fi
if ((install_cr)); then
  if [[ $(physical "$scripts_dir") == "$(physical "$bin_dir")" ]]; then
    echo "install.sh: --scripts-dir and --bin-dir are the same directory ($scripts_dir); the link would point at itself" >&2
    exit 1
  fi
  if [[ $mode == link && -e $scripts_dir/cr.sh && ! -L $scripts_dir/cr.sh ]]; then
    refuse_unless_forced "$scripts_dir/cr.sh"
  fi
  [[ -e $bin_dir/cr.sh && ! -L $bin_dir/cr.sh ]] && refuse_unless_forced "$bin_dir/cr.sh"
fi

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
    [[ -e $target && ! -L $target ]] && run rm -rf "$target"
    run ln -sfn "$src" "$target"
    echo "$(verb linked "would link") $name -> $src"
  else
    [[ -L $target ]] && run rm "$target"
    run rsync -a --delete --exclude evals/ "$src/" "$target/"
    echo "$(verb copied "would copy") $name -> $target"
  fi
done

if ((install_cr)); then
  src=$repo/scripts/cr.sh
  installed=$scripts_dir/cr.sh
  command=$bin_dir/cr.sh
  run mkdir -p "$scripts_dir" "$bin_dir"
  if [[ $mode == link ]]; then
    [[ -e $installed && ! -L $installed ]] && run rm -f "$installed"
    run ln -sfn "$src" "$installed"
    echo "$(verb linked "would link") cr.sh -> $src"
  else
    [[ -L $installed ]] && run rm "$installed"
    run install -m 0755 "$src" "$installed"
    echo "$(verb copied "would copy") cr.sh -> $installed"
  fi
  [[ -e $command && ! -L $command ]] && run rm -f "$command"
  run ln -sfn "$installed" "$command"
  echo "$(verb linked "would link") $command -> $installed"

  in_path=0
  IFS=: read -ra path_entries <<< "$PATH"
  for entry in "${path_entries[@]}"; do
    [[ -n $entry && $(absolute "$entry") == "$bin_dir" ]] && in_path=1
  done
  if ((!in_path)); then
    echo "install.sh: warning: $bin_dir is not in PATH; add it to run cr.sh by name" >&2
  fi
fi
