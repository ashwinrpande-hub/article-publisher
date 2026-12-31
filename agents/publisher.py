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

from claude_loop import AgentError, run_tool_loop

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
                "content": {"type": "string", "description": "Formatted post text (max 3000 chars)"}
            },
            "required": ["content"]
        }
    },
    {
        "name": "archive_published",
        "description": "Archive the draft to published/ with the confirmed LinkedIn URL appended. Works only after a successful post.",
        "input_schema": {
            "type": "object",
            "properties": {
                "draft_path": {"type": "string"},
                "slug": {"type": "string"}
            },
            "required": ["draft_path", "slug"]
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
3. Post to LinkedIn (post_to_linkedin). The human has already approved this post, so do not ask again.
4. Archive to published/ (archive_published)
5. Notify success (notify_success)

You get one post attempt. If it returns an error, stop and report the error. Do not archive or notify.

If --dry-run: complete steps 1-2 only and show the formatted preview. Do NOT call post_to_linkedin.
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


def archive(draft_path: str, slug: str, linkedin_url: str) -> str:
    date_str = datetime.date.today().isoformat()
    archive_path = f"published/{date_str}-{slug}.md"
    os.makedirs("published", exist_ok=True)
    with open(draft_path, encoding="utf-8") as f:
        content = f.read()
    with open(archive_path, "w", encoding="utf-8") as f:
        f.write(content)
        f.write(f"\n\n---\n**Published**: {date_str}\n**LinkedIn URL**: {linkedin_url}\n")
    print(f"\n✓ Archived → {archive_path}")
    return archive_path


def execute_tool(name: str, tool_input: dict, draft_path: str, slug: str, dry_run: bool, state: dict) -> str:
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

        if state["attempted"]:
            return json.dumps({"error": "A post was already attempted in this run. Do not post again."})

        token = os.getenv("LINKEDIN_ACCESS_TOKEN")
        author_urn = os.getenv("LINKEDIN_AUTHOR_URN")
        if not token or not author_urn:
            return json.dumps({"error": "LINKEDIN_ACCESS_TOKEN and LINKEDIN_AUTHOR_URN must be set"})
        state["attempted"] = True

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
            post_id = resp.headers.get("X-RestLi-Id")
            if resp.status_code == 201 and post_id:
                state["linkedin_url"] = f"https://www.linkedin.com/feed/update/{post_id}"
                return json.dumps({"linkedin_url": state["linkedin_url"], "post_id": post_id})
            state["error"] = f"LinkedIn API {resp.status_code}: {resp.text}"
            if resp.status_code == 201:
                state["error"] += " (accepted without a post ID; check LinkedIn before retrying)"
        except requests.RequestException as e:
            state["error"] = f"{e} (the post may have gone out; check LinkedIn before retrying)"
        return json.dumps({"error": state["error"]})

    elif name == "archive_published":
        if not state["linkedin_url"]:
            return json.dumps({"error": "Not archived: LinkedIn has not confirmed a post"})
        state["archive_path"] = archive(draft_path, slug, state["linkedin_url"])
        return json.dumps({"archived": True, "path": state["archive_path"]})

    elif name == "notify_success":
        if not state["linkedin_url"]:
            return json.dumps({"error": "LinkedIn has not confirmed a post"})
        print("\n" + "=" * 70)
        print("  PUBLISHED SUCCESSFULLY")
        print(f"  LinkedIn URL : {state['linkedin_url']}")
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
        "content": f"Publish this draft to LinkedIn{mode_note}.\n\nDraft path: {draft_path}\nSlug: {slug}\n{'DRY RUN MODE: Do not call post_to_linkedin.' if dry_run else 'The human has approved this post.'}"
    }]

    state = {"attempted": False, "linkedin_url": None, "archive_path": None, "error": None}
    summary, stopped = "", None
    try:
        summary = run_tool_loop(
            client, SYSTEM_PROMPT, TOOLS, messages,
            lambda name, tool_input: execute_tool(name, tool_input, draft_path, slug, dry_run, state),
            max_loops=15,
        )
    except (AgentError, anthropic.APIError) as e:
        stopped = e

    if summary:
        print(f"\n{summary}")

    # A confirmed post is always recorded, even if Claude stopped before archiving it.
    if state["linkedin_url"]:
        if not state["archive_path"]:
            archive(draft_path, slug, state["linkedin_url"])
        return
    if stopped or not dry_run:
        raise AgentError(f"Not published: {state['error'] or stopped or 'no post was made'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Publisher Agent")
    parser.add_argument("--draft", required=True, help="Path to reviewed draft.md")
    parser.add_argument("--slug", required=True, help="Topic slug")
    parser.add_argument("--dry-run", action="store_true", help="Preview only, no post")
    parser.add_argument("--yes", action="store_true", help="Skip the confirmation prompt; use only after a human approved the post")
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    if not args.dry_run:
        if not (os.getenv("LINKEDIN_ACCESS_TOKEN") and os.getenv("LINKEDIN_AUTHOR_URN")):
            print("ERROR: Set LINKEDIN_ACCESS_TOKEN and LINKEDIN_AUTHOR_URN, or use --dry-run to preview.")
            sys.exit(1)
        if not args.yes:
            try:
                answer = input(f"\nPost '{args.slug}' to LinkedIn? [y/N] ")
            except EOFError:
                answer = ""
            if answer.strip().lower() != "y":
                print("Cancelled. Nothing was posted.")
                sys.exit(1)

    try:
        run(args.draft, args.slug, args.dry_run)
    except AgentError as e:
        print(f"ERROR: {e}")
        sys.exit(1)
