#!/usr/bin/env bash
set -uo pipefail

repo=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
install_sh=$repo/scripts/install.sh
cr_sh=$repo/scripts/cr.sh
failures=0
current=

fail() {
  echo "FAIL $current: $*"
  failures=$((failures + 1))
}

root=$(CDPATH='' cd -- "$(mktemp -d "${TMPDIR:-/tmp}/install-test.XXXXXX")" && pwd)
trap 'rm -rf "$root"' EXIT

new_tmp() {
  mktemp -d "$root/case.XXXXXX"
}

make_stub() {
  cat > "$1" <<'EOF'
#!/bin/sh
for a; do printf '[%s]\n' "$a"; done
EOF
  chmod +x "$1"
}

test_copy_install_links_bin_to_scripts_copy() {
  local t; t=$(new_tmp)
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" >/dev/null 2>&1 || fail "install failed"
  [[ -d $t/s/develop-workflow && ! -e $t/s/commit-convention/evals ]] || fail "skills not copied without evals"
  [[ -f $t/sc/cr.sh && ! -L $t/sc/cr.sh && -x $t/sc/cr.sh ]] || fail "cr.sh not copied as an executable file"
  [[ $(readlink "$t/b/cr.sh") == "$t/sc/cr.sh" ]] || fail "bin link does not point at the scripts copy"
}

test_link_mode_links_to_repository() {
  local t; t=$(new_tmp)
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" --link >/dev/null 2>&1 || fail "install failed"
  [[ $(readlink "$t/s/develop-workflow") == "$repo/skills/develop-workflow" ]] || fail "skill not linked"
  [[ $(readlink "$t/sc/cr.sh") == "$cr_sh" ]] || fail "cr.sh not linked"
}

test_dry_run_changes_nothing() {
  local t; t=$(new_tmp)
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" --dry-run >/dev/null 2>&1 || fail "dry run failed"
  [[ -z $(ls -A "$t") ]] || fail "dry run created files"
}

test_bin_regular_file_needs_force_before_any_change() {
  local t; t=$(new_tmp)
  mkdir -p "$t/b"; echo keep > "$t/b/cr.sh"
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" >/dev/null 2>&1 && fail "accepted a regular file in bin"
  [[ ! -e $t/s ]] || fail "changed skills before refusing"
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" --force >/dev/null 2>&1 || fail "--force failed"
  [[ -L $t/b/cr.sh ]] || fail "--force did not replace the file"
}

test_link_refuses_scripts_copy_before_any_change() {
  local t; t=$(new_tmp)
  mkdir -p "$t/sc"; echo keep > "$t/sc/cr.sh"
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" --link >/dev/null 2>&1 && fail "accepted a regular cr.sh in the scripts directory"
  [[ ! -e $t/s ]] || fail "linked skills before refusing"
}

test_link_refuses_skill_directory_before_any_change() {
  local t; t=$(new_tmp)
  mkdir -p "$t/s/commit-convention"
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" --link >/dev/null 2>&1 && fail "accepted a skill directory"
  [[ ! -e $t/s/code-comment-convention ]] || fail "linked a skill before refusing"
}

test_same_scripts_and_bin_directory_is_refused() {
  local t; t=$(new_tmp)
  "$install_sh" --dest "$t/s" --scripts-dir "$t/d" --bin-dir "$t/d" >/dev/null 2>&1 && fail "accepted the same directory"
  [[ ! -L $t/d/cr.sh ]] || fail "left a self-referencing link"
}

test_relative_directories_are_made_absolute() {
  local t; t=$(new_tmp)
  (cd "$t" && "$install_sh" --dest s --scripts-dir rel --bin-dir b >/dev/null 2>&1) || fail "install failed"
  [[ -d $t/s/develop-workflow ]] || fail "skills not installed relative to the working directory"
  CR_SKILL_DIR=$t/s/develop-workflow "$t/b/cr.sh" --help >/dev/null 2>&1 || fail "bin link does not resolve"
}

test_cdpath_does_not_redirect_install() {
  local t; t=$(new_tmp)
  mkdir -p "$t/decoy/scripts"
  (cd "$repo" && CDPATH=$t/decoy scripts/install.sh --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" commit-convention >/dev/null 2>&1) || fail "install failed under CDPATH"
  [[ -d $t/s/commit-convention ]] || fail "skill not installed under CDPATH"
}

test_path_warning() {
  local t out; t=$(new_tmp)
  out=$(PATH=/usr/bin:/bin "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" 2>&1)
  [[ $out == *"$t/b is not in PATH"* ]] || fail "no warning when bin is not in PATH"
  out=$(PATH=$t/b:/usr/bin:/bin "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" 2>&1)
  [[ $out != *"not in PATH"* ]] || fail "warned although bin is in PATH"
}

test_cr_builds_prompt_and_passes_arguments() {
  local t out; t=$(new_tmp)
  make_stub "$t/claude"
  out=$(CR_SKILL_DIR=$repo/skills/develop-workflow CR_CLAUDE=$t/claude "$cr_sh" engineer -p 'a b') || fail "cr.sh failed"
  [[ $out == *"You are the engineer of this project."* ]] || fail "prompt missing"
  [[ $out == *'settle pre-authorization with the user as SKILL.md, section "Pre-authorization at session start", says.'* ]] || fail "prompt does not ask for pre-authorization"
  [[ $out == *"[-p]"$'\n'"[a b]"* ]] || fail "arguments not passed through"
  [[ $out == *"[--allow-account-switch]"$'\n'* ]] || fail "--allow-account-switch not passed to claude"
  [[ $out == *"[--allow-dangerously-skip-permissions]"$'\n'* ]] || fail "--allow-dangerously-skip-permissions not passed to claude"
}

test_cr_rejects_unknown_role() {
  CR_SKILL_DIR=$repo/skills/develop-workflow "$cr_sh" ledger >/dev/null 2>&1 && fail "accepted ledger as a role"
}

test_cr_default_follows_claude_skills_dir() {
  local t out; t=$(new_tmp)
  make_stub "$t/claude"
  "$install_sh" --dest "$t/s" --scripts-dir "$t/sc" --bin-dir "$t/b" develop-workflow >/dev/null 2>&1
  out=$(env -u CR_SKILL_DIR HOME="$t/home" CLAUDE_SKILLS_DIR="$t/s" CR_CLAUDE="$t/claude" "$cr_sh" architect 2>&1) || fail "cr.sh ignored CLAUDE_SKILLS_DIR: $out"
  [[ $out == *"$t/s/develop-workflow/SKILL.md"* ]] || fail "prompt does not use CLAUDE_SKILLS_DIR"
}

test_cr_help_without_skill() {
  local out
  out=$(CR_SKILL_DIR=/nonexistent "$cr_sh" --help 2>/dev/null) || fail "--help failed without the skill"
  [[ $out == *"Usage: cr.sh"* ]] || fail "--help printed no usage without the skill"
}

test_cr_cdpath_does_not_redirect_skill_dir() {
  local t out; t=$(new_tmp)
  make_stub "$t/claude"
  mkdir -p "$t/work" "$t/decoy"
  cp -R "$repo/skills/develop-workflow" "$t/work/dw"
  cp -R "$repo/skills/develop-workflow" "$t/decoy/dw"
  out=$(cd "$t/work" && CDPATH=$t/decoy CR_SKILL_DIR=dw CR_CLAUDE=$t/claude "$cr_sh" architect) || fail "cr.sh failed"
  [[ $out == *"skill at $t/work/dw. Read"* ]] || fail "skill directory resolved through CDPATH"
}

tests=$(declare -F | awk '{print $3}' | grep '^test_')
for current in $tests; do
  "$current"
done
count=$(wc -w <<< "$tests" | tr -d ' ')
if ((failures)); then
  echo "$failures failure(s) in $count tests"
  exit 1
fi
echo "all $count tests passed"
