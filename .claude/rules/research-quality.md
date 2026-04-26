# Research Quality Rules

## Source Requirements
- Minimum 5 sources per article
- At least 2 must be primary sources (official docs, research papers, vendor announcements)
- No sources older than 90 days for "latest news" articles
- Prefer: official blogs, arXiv, peer-reviewed papers, GitHub release notes, vendor announcements
- Acceptable: reputable tech media (The Register, InfoQ, Hacker News top posts)
- Avoid: SEO content farms, listicle sites without bylines

## Research Output Format
Each research brief must include:
```markdown
## Topic
<one-line topic statement>

## Key Findings
- <finding 1> [Source: <url>]
- <finding 2> [Source: <url>]
...

## Sources
| Title | URL | Date | Type |
|-------|-----|------|------|

## Angle Recommendation
<recommended article angle — what makes this interesting/different>

## Data Points
<specific stats, numbers, benchmarks to include>

## Quotes / Key Claims
<direct quotes or paraphrasable claims with attribution>
```

## Validation Checks
- All URLs must be reachable (HTTP 200)
- Claims must be traceable to a named source
- Contradictory sources must be noted, not ignored
- If fewer than 3 valid sources found: stop, report gap, ask for new topic

## Competitive Awareness
- Note if the angle has been covered in the last 7 days by major publications
- If covered: find a different angle or add unique practitioner perspective
