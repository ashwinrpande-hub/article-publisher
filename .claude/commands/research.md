# /project:research

Run the NewsResearcher agent for a given topic. Creates a new git branch `topic/<slug>` and saves research to `drafts/<slug>/research.md`.

## Usage
```
/project:research <topic description>
```

## What This Does
1. Slugifies the topic into a branch name
2. Creates and checks out `topic/<slug>`
3. Runs `python agents/news_researcher.py --topic "<topic>"`
4. Saves output to `drafts/<slug>/research.md`
5. Reports source count and recommended angle

## Shell Command
```bash
SLUG=$(echo "$ARGUMENTS" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9]/-/g' | sed 's/--*/-/g' | sed 's/^-\|-$//g') && \
git checkout -b topic/$SLUG 2>/dev/null || git checkout topic/$SLUG && \
mkdir -p drafts/$SLUG && \
python agents/news_researcher.py --topic "$ARGUMENTS" --output drafts/$SLUG/research.md
```

## Next Step
After research completes, run `/project:draft` to generate the article.
