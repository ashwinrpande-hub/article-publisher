#!/usr/bin/env bash
# Post-write hook: validates draft files on save

INPUT=$(cat)
FILE=$(echo "$INPUT" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('tool_input',{}).get('file_path',''))" 2>/dev/null)

# Only validate draft files
if [[ "$FILE" != *"/drafts/"*"/draft.md" ]]; then exit 0; fi

echo "✓ Draft saved: $FILE"

# Word count check
WORDS=$(wc -w < "$FILE" 2>/dev/null || echo 0)
if [ "$WORDS" -lt 300 ]; then
  echo "⚠ Word count low ($WORDS words). Target: 1500-2500 for deep-dive." >&2
fi

# Banned phrase check
BANNED=("In today's rapidly evolving" "game-changing" "revolutionary" "In conclusion")
for phrase in "${BANNED[@]}"; do
  if grep -qi "$phrase" "$FILE" 2>/dev/null; then
    echo "⚠ Banned phrase detected: '$phrase' — review style rules." >&2
  fi
done

exit 0
