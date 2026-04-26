# /project:review

Open the current draft for human review. Runs a quality check and presents the article with suggested edits.

## Usage
```
/project:review
/project:review <slug>
```

## What This Does
1. Reads `drafts/<slug>/draft.md`
2. Checks against `.claude/rules/article-style.md` and `research-quality.md`
3. Reports: word count, hashtag count, structure check, source count
4. Lists suggested improvements (does NOT auto-apply — human decides)
5. Waits for human to edit the draft file directly

## Shell Command
```bash
SLUG=$(git branch --show-current | sed 's|topic/||') && \
python agents/orchestrator.py --review drafts/$SLUG/draft.md
```

## Review Checklist Output
The review agent reports:
- [ ] Word count in range (600–2500)
- [ ] Hook is in first 3 lines
- [ ] Has H2 section headers
- [ ] Hashtags ≤ 8, at end only
- [ ] No banned phrases ("In today's rapidly evolving...")
- [ ] All sources cited inline
- [ ] CTA present at end

## Next Step
After editing, run `/project:publish` to post to LinkedIn.
