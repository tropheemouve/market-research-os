#!/usr/bin/env bash
# validate-skills.sh — structural checks for plugins/market-research-os/skills/*/SKILL.md (agentskills/marketingskills conventions,
# re-implemented). Exit 1 on any error.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILLS_DIR="${SKILLS_DIR:-$ROOT/plugins/market-research-os/skills}"
MAX_LINES="${MAX_LINES:-60}"
errors=0
count=0
err() { echo "ERROR $1: $2"; errors=$((errors + 1)); }

for dir in "$SKILLS_DIR"/*/; do
  [ -d "$dir" ] || continue
  name="$(basename "$dir")"
  f="$dir/SKILL.md"
  count=$((count + 1))
  [ -f "$f" ] || { err "$name" "SKILL.md missing"; continue; }
  [ "$(head -n 1 "$f")" = "---" ] || err "$name" "frontmatter must start on line 1"
  fm_end="$(awk 'NR>1 && /^---[[:space:]]*$/ {print NR; exit}' "$f")"
  [ -n "$fm_end" ] || { err "$name" "frontmatter not closed"; continue; }
  fm="$(sed -n "2,$((fm_end - 1))p" "$f")"
  fm_name="$(printf '%s\n' "$fm" | sed -n 's/^name:[[:space:]]*//p' | head -n 1 | tr -d '"'"'")"
  [ "$fm_name" = "$name" ] || err "$name" "frontmatter name '$fm_name' must equal folder name"
  printf '%s' "$name" | grep -Eq '^[a-z0-9]([a-z0-9-]{0,62}[a-z0-9])?$' || err "$name" "bad skill name format"
  printf '%s' "$name" | grep -q -- '--' && err "$name" "name must not contain --"
  desc="$(printf '%s\n' "$fm" | sed -n 's/^description:[[:space:]]*//p' | head -n 1)"
  [ -n "$desc" ] || err "$name" "description missing"
  dlen="$(printf '%s' "$desc" | wc -m | tr -d ' ')"
  [ "$dlen" -le 1024 ] || err "$name" "description longer than 1024 chars ($dlen)"
  printf '%s' "$desc" | grep -q "Use when" || err "$name" "description must contain 'Use when'"
  printf '%s\n' "$fm" | grep -Eq '^version:' && err "$name" "top-level version: is not allowed (use metadata.version)"
  printf '%s\n' "$fm" | grep -Eq '^[[:space:]]+version:' || err "$name" "metadata.version missing"
  printf '%s\n' "$fm" | grep -Eq '^[[:space:]]+stages:' || err "$name" "metadata.stages missing"
  lines="$(wc -l < "$f" | tr -d ' ')"
  [ "$lines" -le "$MAX_LINES" ] || err "$name" "SKILL.md has $lines lines (max $MAX_LINES)"
  grep -nE '\bTODO\b|\bTBD\b' "$f" >/dev/null && err "$name" "contains TODO/TBD"
  for rel in $(grep -oE 'references/[A-Za-z0-9._-]+\.md' "$f" | sort -u); do
    [ -f "$dir/$rel" ] || err "$name" "$rel is named in SKILL.md but does not exist"
  done
  if [ -d "$dir/references" ]; then
    for ref in "$dir"/references/*; do
      [ -f "$ref" ] || continue
      rel="references/$(basename "$ref")"
      grep -q "$rel" "$f" || err "$name" "$rel is not linked from SKILL.md"
      grep -nE '\bTODO\b|\bTBD\b' "$ref" >/dev/null && err "$name" "$rel contains TODO/TBD"
    done
  fi
done

if [ "$count" -eq 0 ]; then echo "ERROR no skills found in $SKILLS_DIR"; exit 1; fi
if [ "$errors" -gt 0 ]; then echo "✗ $count skills, $errors error(s)"; exit 1; fi
echo "✓ $count skills valid"
