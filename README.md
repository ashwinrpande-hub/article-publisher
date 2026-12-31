# Article Publisher

AI-powered LinkedIn content engine. One command researches latest news, drafts an article, asks for your review, then publishes — using Claude Sonnet + Anthropic Tool Use SDK.

## Architecture

```
orchestrator.py
  ├── NewsResearcher   — web search → structured research brief
  ├── ContentWriter    — research brief → LinkedIn article draft
  ├── Editor           — quality gate (word count, style, banned phrases)
  └── Publisher        — LinkedIn API post after human approval
```

Follows the Claude Code project structure: `CLAUDE.md`, `.claude/` with agents, commands, rules, skills, and hooks.

## Quick Start

```bash
pip install -r requirements.txt
cp .env.template .env
# edit .env with your API keys

# Full pipeline: research → draft → review prompt
python agents/orchestrator.py --topic "AI capabilities in data architecture 2026"

# Review an existing draft
python agents/orchestrator.py --review drafts/ai-data-architecture-2026/draft.md

# Dry-run (preview formatted post, no LinkedIn call)
python agents/orchestrator.py --publish drafts/ai-data-architecture-2026/draft.md --dry-run

# Publish (runs pre-publish gate → human confirmation → LinkedIn API)
python agents/orchestrator.py --publish drafts/ai-data-architecture-2026/draft.md
```

## Slash Commands (Claude Code)

```
/project:research <topic>   →  Research + create topic branch
/project:draft              →  Generate article from research
/project:review             →  Quality check current draft
/project:publish            →  Publish after review
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `ANTHROPIC_API_KEY` | Yes | Claude API key |
| `TAVILY_API_KEY` | Recommended | Web search (or use BRAVE_API_KEY) |
| `BRAVE_API_KEY` | Alternative | Brave Search API |
| `LINKEDIN_ACCESS_TOKEN` | For publish | LinkedIn OAuth2 bearer token |
| `LINKEDIN_AUTHOR_URN` | For publish | `urn:li:person:<id>` |

**Demo mode**: Add `--mock` to run the pipeline on built-in placeholder results. Those drafts are marked and cannot be published. Without `--mock`, research needs a search key. Publishing needs the LinkedIn keys; use `--dry-run` to preview without them.

## Branch Strategy

| Branch | Purpose |
|--------|---------|
| `main` | Published articles only |
| `topic/<slug>` | Created per topic, merged to main on publish |

## Topic Queue

See `topics/config.yaml` for the pre-loaded queue of 10 data/AI topics ready to research and publish.

## Claude Code Project Structure

```
.claude/
  settings.json      — permissions, hooks config
  agents/            — sub-agent role definitions
  commands/          — /project: slash commands
  rules/             — article style + research quality rules
  skills/linkedin/   — LinkedIn formatting skill
  hooks/             — pre-publish gate, bash validator, post-write checker
```

## LinkedIn OAuth Setup

1. Create a LinkedIn app at https://www.linkedin.com/developers/
2. Request `w_member_social` permission
3. Generate OAuth2 access token (3-legged flow)
4. Find your URN: `GET https://api.linkedin.com/v2/me` → use `id` field as `urn:li:person:<id>`

---

*Built with Claude claude-sonnet-5-6 + Anthropic Tool Use SDK*
*© Ashwinkumar Pande*
