#!/usr/bin/env bash
# Pre-publish gate: must pass before LinkedIn API is called
set -e

DRAFT="$1"
if [ -z "$DRAFT" ]; then echo "Usage: pre-publish.sh <draft.md>"; exit 1; fi
if [ ! -f "$DRAFT" ]; then echo "ERROR: Draft not found: $DRAFT"; exit 1; fi

ERRORS=0

# Word count
WORDS=$(wc -w < "$DRAFT")
if [ "$WORDS" -lt 300 ]; then
  echo "FAIL: Too short ($WORDS words, min 300)" >&2
  ERRORS=$((ERRORS+1))
fi
if [ "$WORDS" -gt 3000 ]; then
  echo "FAIL: Too long for LinkedIn ($WORDS words, max ~2800)" >&2
  ERRORS=$((ERRORS+1))
fi

# No placeholder text
if grep -qiE "\[INSERT|TODO|PLACEHOLDER|YOUR NAME HERE|<date>" "$DRAFT"; then
  echo "FAIL: Placeholder text found in draft" >&2
  ERRORS=$((ERRORS+1))
fi

# No placeholder research
if grep -q "MOCK DATA" "$DRAFT" "$(dirname "$DRAFT")/research.md" 2>/dev/null; then
  echo "FAIL: Draft is based on placeholder research, not real sources" >&2
  ERRORS=$((ERRORS+1))
fi

# Must have hashtags
if ! grep -qE "^#[A-Za-z]" "$DRAFT"; then
  echo "FAIL: No hashtags found (add at end of draft)" >&2
  ERRORS=$((ERRORS+1))
fi

# Hashtag count (max 8)
HASHTAG_COUNT=$(grep -oE "#[A-Za-z][A-Za-z0-9]*" "$DRAFT" | wc -l)
if [ "$HASHTAG_COUNT" -gt 8 ]; then
  echo "FAIL: Too many hashtags ($HASHTAG_COUNT, max 8)" >&2
  ERRORS=$((ERRORS+1))
fi

# Banned phrases
BANNED=("In today's rapidly evolving" "game-changing" "revolutionary")
for phrase in "${BANNED[@]}"; do
  if grep -qi "$phrase" "$DRAFT"; then
    echo "FAIL: Banned phrase: '$phrase'" >&2
    ERRORS=$((ERRORS+1))
  fi
done

if [ "$ERRORS" -gt 0 ]; then
  echo ""
  echo "Pre-publish check FAILED with $ERRORS error(s). Fix before publishing."
  exit 1
fi

echo "✓ Pre-publish check PASSED ($WORDS words, $HASHTAG_COUNT hashtags)"
exit 0
