# /project:publish

Publish the reviewed draft to LinkedIn. Runs pre-publish hook, posts via LinkedIn API, archives to `published/`, merges branch to main.

## Usage
```
/project:publish
/project:publish <slug>
/project:publish --dry-run    # preview only, no post
```

## What This Does
1. Runs pre-publish validation hook (word count, no placeholder text, sources present)
2. Asks for final confirmation: "Post this to LinkedIn? [y/N]"
3. On approval: calls `python agents/publisher.py --draft drafts/<slug>/draft.md`
4. Archives draft to `published/<date>-<slug>.md` with LinkedIn post URL appended
5. Commits published file to branch, merges branch to main
6. Pushes main to GitHub

## Shell Command
```bash
SLUG=$(git branch --show-current | sed 's|topic/||') && \
bash .claude/hooks/pre-publish.sh drafts/$SLUG/draft.md && \
python agents/publisher.py --draft drafts/$SLUG/draft.md --slug $SLUG --yes   # only after the user confirms
```

## Safety Gates
- pre-publish.sh MUST exit 0 — blocks on failure
- Human confirmation required before API call
- Dry-run mode always available with `--dry-run`
- LinkedIn API errors logged to `published/errors.log`
