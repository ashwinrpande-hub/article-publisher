# /project:draft

Run the ContentWriter agent against the latest research file in the current topic branch. Saves draft to `drafts/<slug>/draft.md`.

## Usage
```
/project:draft
/project:draft <slug>   # if not on topic branch already
```

## What This Does
1. Detects current branch slug (or uses argument)
2. Reads `drafts/<slug>/research.md`
3. Runs `python agents/content_writer.py --research drafts/<slug>/research.md --output drafts/<slug>/draft.md`
4. Commits draft to current branch
5. Opens draft path for review

## Shell Command
```bash
SLUG=$(git branch --show-current | sed 's|topic/||') && \
python agents/content_writer.py \
  --research drafts/$SLUG/research.md \
  --output drafts/$SLUG/draft.md && \
git add drafts/$SLUG/draft.md && \
git commit -m "draft: $SLUG article first draft"
```

## Next Step
Review `drafts/<slug>/draft.md`, edit as needed, then run `/project:publish`.
