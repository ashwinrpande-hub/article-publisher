"""
Content Writer Agent
Reads a research brief and generates a LinkedIn article draft.
Uses Claude Sonnet + Anthropic Tool Use SDK.
"""

import os
import sys
import json
import argparse
import datetime
import anthropic

from claude_loop import MOCK_MARKER, AgentError, run_tool_loop

TOOLS = [
    {
        "name": "read_research",
        "description": "Read the research brief markdown file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to research.md"}
            },
            "required": ["path"]
        }
    },
    {
        "name": "read_style_rules",
        "description": "Load the article style rules from .claude/rules/article-style.md",
        "input_schema": {"type": "object", "properties": {}}
    },
    {
        "name": "count_words",
        "description": "Count words in a text string.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "check_banned_phrases",
        "description": "Scan text for style violations. Returns list of banned phrases found.",
        "input_schema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "save_draft",
        "description": "Save the completed article draft to a markdown file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Full article markdown"},
                "output_path": {"type": "string"}
            },
            "required": ["content", "output_path"]
        }
    }
]

BANNED_PHRASES = [
    "In today's rapidly evolving",
    "game-changing",
    "revolutionary",
    "In conclusion",
    "It goes without saying",
    "At the end of the day",
    "landscape",
    "synergy",
    "leverage",
    "best practices",
]

SYSTEM_PROMPT = """You are Ashwin Pande — a Principal Data Architect and LinkedIn thought leader writing from first-person practitioner experience.

Your writing style:
- First-person, authoritative, specific, opinionated
- Never generic or journalistic — always practitioner perspective
- Hook in first 3 lines: bold claim, surprising stat, or provocative question
- Structure: Hook → Context → Main body (H2 headers) → Key Takeaways (bullets) → CTA
- Technical sections have concrete examples, real numbers, named technologies
- End with: "I'm currently exploring Principal Data Architect / Head of Data Engineering roles. [topic invitation to discuss]"

Process:
1. Read the research brief (tool: read_research)
2. Read style rules (tool: read_style_rules)
3. Draft article from the recommended angle in the research
4. Check banned phrases (tool: check_banned_phrases) — rewrite any flagged sentences
5. Count words (tool: count_words) — target 1500–2500 for deep-dive, 600–900 for opinion
6. Add metadata header (see format below)
7. Save draft (tool: save_draft)

Draft file format:
---
topic: <topic>
date: <YYYY-MM-DD>
sources: <count>
word_count: <count>
status: DRAFT
linkedin_url: (pending)
---

<article content here>

#Hashtag1 #Hashtag2 ... (max 8, at end only)
"""


def execute_tool(name: str, tool_input: dict, output_path: str, is_mock: bool, state: dict) -> str:
    if name == "read_research":
        path = tool_input["path"]
        if not os.path.exists(path):
            return json.dumps({"error": f"File not found: {path}"})
        with open(path, encoding="utf-8") as f:
            return json.dumps({"content": f.read()})

    elif name == "read_style_rules":
        rules_path = ".claude/rules/article-style.md"
        if os.path.exists(rules_path):
            with open(rules_path, encoding="utf-8") as f:
                return json.dumps({"content": f.read()})
        return json.dumps({"content": "Write authoritative, first-person, practitioner articles. No fluff. Max 8 hashtags at end."})

    elif name == "count_words":
        count = len(tool_input["text"].split())
        return json.dumps({"word_count": count})

    elif name == "check_banned_phrases":
        text = tool_input["text"].lower()
        found = [p for p in BANNED_PHRASES if p.lower() in text]
        return json.dumps({"banned_found": found, "count": len(found)})

    elif name == "save_draft":
        path = output_path or tool_input.get("output_path", "drafts/draft.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(tool_input["content"])
            if is_mock:
                f.write(f"\n\n{MOCK_MARKER}\n")
        state["saved"] = True
        word_count = len(tool_input["content"].split())
        print(f"\n✓ Draft saved → {path} ({word_count} words)")
        return json.dumps({"saved": True, "path": path, "word_count": word_count})

    return json.dumps({"error": f"Unknown tool: {name}"})


def run(research_path: str, output_path: str, allow_mock: bool = False):
    if not os.path.exists(research_path):
        raise AgentError(f"Research brief not found: {research_path}")
    with open(research_path, encoding="utf-8") as f:
        is_mock = MOCK_MARKER in f.read()
    if is_mock and not allow_mock:
        raise AgentError("This research brief is placeholder data. Rerun the research with a search key, or pass --mock for a demo.")

    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    print("=" * 70)
    print("  Article Publisher — Content Writer Agent")
    print(f"  Research : {research_path}")
    print(f"  Output   : {output_path}")
    print("=" * 70)

    messages = [{
        "role": "user",
        "content": f"Write a LinkedIn article from this research brief.\n\nResearch path: {research_path}\nOutput path: {output_path}\nToday's date: {datetime.date.today().isoformat()}\n\nFollow the article style rules and save the completed draft."
    }]

    state = {"saved": False}
    summary = run_tool_loop(
        client, SYSTEM_PROMPT, TOOLS, messages,
        lambda name, tool_input: execute_tool(name, tool_input, output_path, is_mock, state),
    )
    print(f"\n{summary}")

    if not state["saved"]:
        raise AgentError("No draft was saved")
    print("\n✓ Content writer agent completed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Content Writer Agent")
    parser.add_argument("--research", required=True, help="Path to research.md")
    parser.add_argument("--output", required=True, help="Output path for draft.md")
    parser.add_argument("--mock", action="store_true", help="Allow a placeholder research brief; the draft cannot be published")
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    try:
        run(args.research, args.output, args.mock)
    except AgentError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
