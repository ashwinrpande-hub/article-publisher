# Article Publisher — AI-Powered LinkedIn Content Engine

## Project Overview
Autonomous multi-agent system that researches latest news, drafts LinkedIn articles, presents them for human review, and publishes on approval. Built on Claude Sonnet + Anthropic Tool Use SDK.

## Tech Stack
- **AI**: Claude claude-sonnet-5-6 via Anthropic SDK (tool use + multi-agent)
- **Search**: Brave Search API / Tavily API
- **Publishing**: LinkedIn API (OAuth2)
- **Storage**: Git branches per topic — `topic/<slug>`
- **Orchestration**: `agents/orchestrator.py`

## Workflow
```
/project:research <topic>   →  NewsResearcher agent: web search, summarise sources
/project:draft              →  ContentWriter agent: generate LinkedIn article from research
/project:review             →  Open draft in editor for human review + edits
/project:publish            →  Publisher agent: post to LinkedIn after approval
```

## Agent Architecture
```
orchestrator.py
  ├── NewsResearcher   — web search, source validation, research summary
  ├── ContentWriter    — LinkedIn article generation from research brief
  ├── Editor           — hook-triggered quality gate before review
  └── Publisher        — LinkedIn API post after human approval
```

## Directory Layout
```
agents/          Python agent implementations
drafts/          In-progress articles (branch: topic/<slug>)
published/       Merged, posted articles with LinkedIn URLs
topics/          Topic configs and scheduling
.claude/
  agents/        Sub-agent role definitions
  commands/      /project: slash commands
  rules/         Writing style and research quality rules
  skills/        LinkedIn formatting skill
  hooks/         Pre-publish validation script
```

## Commands
| Command | Description |
|---------|-------------|
| `python agents/orchestrator.py --topic "..."` | Full pipeline: research → draft → review prompt |
| `python agents/orchestrator.py --publish drafts/<file>.md` | Publish approved draft |
| `python agents/news_researcher.py --topic "..."` | Research only |
| `python agents/content_writer.py --research drafts/<slug>/research.md` | Draft only |

## Environment Variables
```bash
ANTHROPIC_API_KEY=sk-ant-...
BRAVE_API_KEY=...           # or TAVILY_API_KEY
LINKEDIN_ACCESS_TOKEN=...   # OAuth2 bearer token
LINKEDIN_AUTHOR_URN=...     # urn:li:person:<id>
```

## Coding Conventions
- All agents follow the Anthropic Tool Use loop pattern (stop_reason == "tool_use")
- Max 20 loop iterations per agent
- Placeholder research runs only with `--mock`, and its output is marked so it cannot be published
- A post is archived and merged only after LinkedIn returns a post ID
- Research saved as `drafts/<slug>/research.md` before drafting
- Draft saved as `drafts/<slug>/draft.md` — human edits here before publish
- Published articles archived to `published/<date>-<slug>.md` with LinkedIn URL

## Branch Strategy
- `main` — published articles only
- `topic/<slug>` — created per new topic, merged to main on publish
