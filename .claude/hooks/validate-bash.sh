#!/usr/bin/env bash
# Pre-tool-use hook: blocks dangerous bash patterns

INPUT=$(cat)
COMMAND=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('command',''))" 2>/dev/null)

if [ -z "$COMMAND" ]; then exit 0; fi

# Block destructive operations
BLOCKED_PATTERNS=(
  "rm -rf"
  "git push --force"
  "git reset --hard"
  "drop table"
  "DELETE FROM"
  "> /dev/null 2>&1 &"
)

for pattern in "${BLOCKED_PATTERNS[@]}"; do
  if echo "$COMMAND" | grep -qi "$pattern"; then
    echo "BLOCKED: Command contains disallowed pattern: '$pattern'" >&2
    exit 2
  fi
done

exit 0
