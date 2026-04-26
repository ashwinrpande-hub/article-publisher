"""
Publisher Agent
Formats a reviewed draft for LinkedIn and posts via LinkedIn Share API.
Supports --dry-run for preview without posting.
"""

import os
import sys
import re
import json
import argparse
import datetime
import anthropic

TOOLS = [
    {
        "name": "read_draft",
        "description": "Read and parse a draft markdown file, stripping the metadata header.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"]
        }
    },
    {
        "name": "format_for_linkedin",
        "description": "Convert markdown to LinkedIn-compatible plain text. Returns formatted text and character count.",
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"]
        }
    },
    {
        "name": "post_to_linkedin",
        "description": "Post content to LinkedIn via Share API. Returns post URL on success.",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Formatted post text (max 3000 chars)"},
                "author_urn": {"type": "string", "description": "LinkedIn author URN e.g. urn:li:person:xxx"}
            },
            "required": ["content"]
        }
    },
    {
        "name": "archive_published",
        "description": "Archive the draft to published/ with the LinkedIn URL appended.",
        "input_schema": {
            "type": "object",
            "properties": {
                "draft_path": {"type": "string"},
                "linkedin_url": {"type": "string"},
                "slug": {"type": "string"}
            },
            "required": ["draft_path", "linkedin_url", "slug"]
        }
    },
    {
        "name": "notify_success",
        "description": "Print a success summary with LinkedIn URL and stats.",
        "input_schema": {
            "type": "object",
            "properties": {
                "linkedin_url": {"type": "string"},
                "word_count": {"type": "integer"},
                "char_count": {"type": "integer"}
            },
            "required": ["linkedin_url"]
        }
    }
]

SYSTEM_PROMPT = """You are a LinkedIn publishing agent. Your job:
1. Read the draft (read_draft)
2. Format it for LinkedIn (format_for_linkedin) — convert markdown, check character count ≤ 3000
3. Show the formatted preview to the human
4. Wait for confirmation before posting
5. Post to LinkedIn (post_to_linkedin)
6. Archive to published/ (archive_published)
7. Notify success (notify_success)

If --dry-run: complete steps 1-3 only, do NOT call post_to_linkedin.
If character count > 3000: truncate at last complete sentence before the limit, then add hashtags.
"""


def format_markdown_to_linkedin(text: str) -> str:
    # Strip metadata header
    text = re.sub(r'^---\n.*?\n---\n', '', text, flags=re.DOTALL)
    # Convert ## headers to ALL CAPS
    text = re.sub(r'^## (.+)$', lambda m: m.group(1).upper(), text, flags=re.MULTILINE)
    text = re.sub(r'^# (.+)$', lambda m: m.group(1).upper(), text, flags=re.MULTILINE)
    # Convert - bullets to •
    text = re.sub(r'^- ', '• ', text, flags=re.MULTILINE)
    # Remove bold/italic markers
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    text = re.sub(r'\*(.+?)\*', r'\1', text)
    # Remove markdown links, keep text
    text = re.sub(r'\[(.+?)\]\(.+?\)', r'\1', text)
    # Remove horizontal rules
    text = re.sub(r'^---+$', '', text, flags=re.MULTILINE)
    # Collapse multiple blank lines
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def execute_tool(name: str, tool_input: dict, draft_path: str, slug: str, dry_run: bool) -> str:
    if name == "read_draft":
        path = tool_input["path"]
        if not os.path.exists(path):
            return json.dumps({"error": f"Draft not found: {path}"})
        with open(path, encoding="utf-8") as f:
            content = f.read()
        word_count = len(content.split())
        return json.dumps({"content": content, "word_count": word_count, "path": path})

    elif name == "format_for_linkedin":
        formatted = format_markdown_to_linkedin(tool_input["text"])
        char_count = len(formatted)
        return json.dumps({
            "formatted": formatted,
            "char_count": char_count,
            "within_limit": char_count <= 3000,
            "preview": formatted[:500] + ("..." if len(formatted) > 500 else "")
        })

    elif name == "post_to_linkedin":
        if dry_run:
            return json.dumps({"dry_run": True, "message": "Dry run — no post made", "char_count": len(tool_input["content"])})

        token = os.getenv("LINKEDIN_ACCESS_TOKEN")
        author_urn = tool_input.get("author_urn") or os.getenv("LINKEDIN_AUTHOR_URN")

        if not token or not author_urn:
            # Simulate for demo
            mock_url = f"https://www.linkedin.com/pulse/article-{datetime.date.today().isoformat()}"
            print(f"\n[MOCK] LinkedIn post simulated (no LINKEDIN_ACCESS_TOKEN set)")
            return json.dumps({"linkedin_url": mock_url, "mode": "MOCK"})

        try:
            import requests
            payload = {
                "author": author_urn,
                "lifecycleState": "PUBLISHED",
                "specificContent": {
                    "com.linkedin.ugc.ShareContent": {
                        "shareCommentary": {"text": tool_input["content"]},
                        "shareMediaCategory": "NONE"
                    }
                },
                "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}
            }
            resp = requests.post(
                "https://api.linkedin.com/v2/ugcPosts",
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "X-Restli-Protocol-Version": "2.0.0"
                },
                json=payload,
                timeout=30
            )
            if resp.status_code == 201:
                post_id = resp.headers.get("X-RestLi-Id", "unknown")
                linkedin_url = f"https://www.linkedin.com/feed/update/{post_id}"
                return json.dumps({"linkedin_url": linkedin_url, "post_id": post_id})
            else:
                return json.dumps({"error": f"LinkedIn API {resp.status_code}: {resp.text}"})
        except Exception as e:
            return json.dumps({"error": str(e)})

    elif name == "archive_published":
        date_str = datetime.date.today().isoformat()
        archived_slug = tool_input.get("slug", slug)
        archive_path = f"published/{date_str}-{archived_slug}.md"
        os.makedirs("published", exist_ok=True)

        draft_path_arg = tool_input.get("draft_path", draft_path)
        with open(draft_path_arg, encoding="utf-8") as f:
            content = f.read()

        with open(archive_path, "w", encoding="utf-8") as f:
            f.write(content)
            f.write(f"\n\n---\n**Published**: {date_str}\n**LinkedIn URL**: {tool_input['linkedin_url']}\n")

        print(f"\n✓ Archived → {archive_path}")
        return json.dumps({"archived": True, "path": archive_path})

    elif name == "notify_success":
        print("\n" + "=" * 70)
        print("  PUBLISHED SUCCESSFULLY")
        print(f"  LinkedIn URL : {tool_input['linkedin_url']}")
        if tool_input.get("word_count"):
            print(f"  Words        : {tool_input['word_count']}")
        if tool_input.get("char_count"):
            print(f"  Characters   : {tool_input['char_count']}")
        print("=" * 70)
        return json.dumps({"notified": True})

    return json.dumps({"error": f"Unknown tool: {name}"})


def run(draft_path: str, slug: str, dry_run: bool = False):
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    print("=" * 70)
    print("  Article Publisher — Publisher Agent")
    print(f"  Draft    : {draft_path}")
    print(f"  Slug     : {slug}")
    print(f"  Dry Run  : {dry_run}")
    print("=" * 70)

    mode_note = " (DRY RUN — no post will be made)" if dry_run else ""
    messages = [{
        "role": "user",
        "content": f"Publish this draft to LinkedIn{mode_note}.\n\nDraft path: {draft_path}\nSlug: {slug}\n{'DRY RUN MODE: Do not call post_to_linkedin.' if dry_run else 'After formatting, show preview and await confirmation, then post.'}"
    }]

    loop_count = 0
    max_loops = 15

    while loop_count < max_loops:
        loop_count += 1
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"[tool] {block.name}")
                    result = execute_tool(block.name, block.input, draft_path, slug, dry_run)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            messages.append({"role": "user", "content": tool_results})

    for block in response.content:
        if hasattr(block, "text"):
            print(f"\n{block.text}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publisher Agent")
    parser.add_argument("--draft", required=True, help="Path to reviewed draft.md")
    parser.add_argument("--slug", required=True, help="Topic slug")
    parser.add_argument("--dry-run", action="store_true", help="Preview only, no post")
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    run(args.draft, args.slug, args.dry_run)
