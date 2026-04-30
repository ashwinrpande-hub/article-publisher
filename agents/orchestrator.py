"""
Article Publisher Orchestrator
One-command pipeline: research → draft → review prompt → publish.
"""

import os
import sys
import re
import json
import argparse
import datetime
import subprocess
from html import escape

BANNED_PHRASES = [
    "In today's rapidly evolving", "game-changing", "revolutionary",
    "In conclusion", "It goes without saying", "landscape", "synergy",
]


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text).strip('-')
    return text[:60]


def parse_frontmatter(content: str) -> dict:
    frontmatter = {}
    lines = content.splitlines()
    if len(lines) < 3 or lines[0].strip() != '---':
        return frontmatter

    for line in lines[1:]:
        if line.strip() == '---':
            break
        if ':' in line:
            key, value = line.split(':', 1)
            frontmatter[key.strip()] = value.strip()
    return frontmatter


def markdown_to_html(markdown_text: str) -> str:
    html_lines = []
    in_list = False
    in_code = False

    def format_text(text: str) -> str:
        escaped = escape(text)
        escaped = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', escaped)
        escaped = re.sub(r'`(.+?)`', r'<code>\1</code>', escaped)
        return escaped

    for line in markdown_text.splitlines():
        if line.startswith('```'):
            in_code = not in_code
            if in_code:
                html_lines.append('<pre><code>')
            else:
                html_lines.append('</code></pre>')
            continue

        if in_code:
            html_lines.append(escape(line))
            continue

        if line.startswith('### '):
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            html_lines.append(f'<h3>{format_text(line[4:].strip())}</h3>')
        elif line.startswith('## '):
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            html_lines.append(f'<h2>{format_text(line[3:].strip())}</h2>')
        elif line.startswith('# '):
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            html_lines.append(f'<h1>{format_text(line[2:].strip())}</h1>')
        elif line.startswith('- '):
            if not in_list:
                html_lines.append('<ul>')
                in_list = True
            html_lines.append(f'<li>{format_text(line[2:].strip())}</li>')
        elif not line.strip():
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            html_lines.append('<p></p>')
        else:
            if in_list:
                html_lines.append('</ul>')
                in_list = False
            html_lines.append(f'<p>{format_text(line.strip())}</p>')

    if in_list:
        html_lines.append('</ul>')

    return '\n'.join(html_lines)


def make_review_html(draft_path: str):
    dirname = os.path.dirname(draft_path)
    review_dir = os.path.join(dirname, 'review')
    os.makedirs(review_dir, exist_ok=True)
    review_path = os.path.join(review_dir, 'review.html')

    with open(draft_path, encoding='utf-8') as f:
        content = f.read()

    metadata = parse_frontmatter(content)
    title = metadata.get('topic', os.path.basename(dirname))
    date = metadata.get('date', '')
    sources = metadata.get('sources', '')
    status = metadata.get('status', '')

    research_path = os.path.join(dirname, 'research.md')
    research_link = ''
    if os.path.exists(research_path):
        research_link = f'<p><a href="../research.md">Open research brief</a></p>'

    body_html = markdown_to_html(content)
    html = f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Review: {escape(title)}</title>
  <style>
    body {{ font-family: Arial, sans-serif; line-height: 1.6; margin: 32px; color: #111; }}
    h1, h2, h3 {{ color: #1f3b6a; }}
    p {{ margin: 0 0 16px; }}
    ul {{ margin: 0 0 16px 20px; }}
    code {{ background: #f4f4f4; padding: 2px 4px; border-radius: 4px; }}
    .meta {{ background: #f0f4fb; padding: 16px; border-radius: 8px; margin-bottom: 24px; }}
    a {{ color: #0d6efd; text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <h1>Review: {escape(title)}</h1>
  <div class="meta">
    <p><strong>Date:</strong> {escape(date)}</p>
    <p><strong>Sources:</strong> {escape(sources)}</p>
    <p><strong>Status:</strong> {escape(status)}</p>
    <p><a href="../draft.md">Open draft markdown</a></p>
    {research_link}
  </div>
  {body_html}
</body>
</html>'''

    with open(review_path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"✓ Review HTML generated → {review_path}")
    return review_path


def review_draft(draft_path: str):
    """Run quality checks and print report. Does NOT modify the file."""
    if not os.path.exists(draft_path):
        print(f"ERROR: Draft not found: {draft_path}")
        return False

    with open(draft_path, encoding="utf-8") as f:
        content = f.read()

    words = len(content.split())
    hashtags = re.findall(r'(?:^|\s)#[A-Za-z][A-Za-z0-9]*', content)
    has_hook = len(content.strip().split('\n')[0]) > 10
    has_headers = bool(re.search(r'^## ', content, re.MULTILINE))
    has_cta = any(kw in content.lower() for kw in ["principal data architect", "head of data", "reach out", "dm me", "connect"])
    banned_found = [p for p in BANNED_PHRASES if p.lower() in content.lower()]

    print("\n" + "=" * 60)
    print("  DRAFT REVIEW REPORT")
    print("=" * 60)
    checks = [
        ("Word count in range (600–2500)", 600 <= words <= 2500, f"{words} words"),
        ("Has hook in first line", has_hook, ""),
        ("Has H2 section headers", has_headers, ""),
        (f"Hashtags ≤ 8 (found {len(hashtags)})", len(hashtags) <= 8, ""),
        ("Has CTA / role signal", has_cta, ""),
        ("No banned phrases", not banned_found, f"Found: {banned_found}" if banned_found else ""),
    ]
    all_pass = True
    for label, passed, note in checks:
        icon = "✓" if passed else "✗"
        line = f"  {icon} {label}"
        if note:
            line += f" — {note}"
        print(line)
        if not passed:
            all_pass = False

    print("=" * 60)
    print(f"\nDraft location: {draft_path}")
    print("Edit the file directly, then run:\n")
    print(f"  python agents/orchestrator.py --publish {draft_path}\n")
    make_review_html(draft_path)
    return all_pass


def run_pipeline(topic: str):
    slug = slugify(topic)
    date_str = datetime.date.today().isoformat()
    draft_dir = f"drafts/{slug}"
    research_path = f"{draft_dir}/research.md"
    draft_path = f"{draft_dir}/draft.md"

    print(f"\n{'='*70}")
    print(f"  ARTICLE PUBLISHER — Full Pipeline")
    print(f"  Topic  : {topic}")
    print(f"  Slug   : {slug}")
    print(f"  Date   : {date_str}")
    print(f"{'='*70}\n")

    # Create topic branch
    branch = f"topic/{slug}"
    result = subprocess.run(["git", "checkout", "-b", branch], capture_output=True, text=True)
    if result.returncode != 0:
        subprocess.run(["git", "checkout", branch], capture_output=True, text=True)
    print(f"✓ Branch: {branch}")

    os.makedirs(draft_dir, exist_ok=True)

    # Step 1: Research
    print(f"\n[1/3] Running NewsResearcher agent...")
    result = subprocess.run([
        sys.executable, "agents/news_researcher.py",
        "--topic", topic,
        "--output", research_path
    ])
    if result.returncode != 0:
        print("ERROR: Research agent failed")
        sys.exit(1)

    # Step 2: Draft
    print(f"\n[2/3] Running ContentWriter agent...")
    result = subprocess.run([
        sys.executable, "agents/content_writer.py",
        "--research", research_path,
        "--output", draft_path
    ])
    if result.returncode != 0:
        print("ERROR: Content writer agent failed")
        sys.exit(1)

    # Generate review HTML for the draft
    make_review_html(draft_path)

    # Commit draft to branch
    subprocess.run(["git", "add", draft_dir])
    subprocess.run(["git", "commit", "-m", f"draft: {slug} — research + first draft"])

    # Step 3: Review report
    print(f"\n[3/3] Quality review...")
    review_draft(draft_path)

    print("\n" + "=" * 70)
    print("  NEXT STEPS")
    print("=" * 70)
    print(f"  1. Review and edit: {draft_path}")
    print(f"  2. Dry-run preview: python agents/orchestrator.py --publish {draft_path} --dry-run")
    print(f"  3. Publish:         python agents/orchestrator.py --publish {draft_path}")
    print("=" * 70)


def run_publish(draft_path: str, dry_run: bool = False):
    # Extract slug from path
    slug = draft_path.replace("drafts/", "").replace("/draft.md", "")

    # Pre-publish gate
    print("\n[1/2] Pre-publish validation...")
    result = subprocess.run(["bash", ".claude/hooks/pre-publish.sh", draft_path], capture_output=True, text=True)
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if result.returncode != 0:
        print("Pre-publish check FAILED. Fix issues before publishing.")
        sys.exit(1)

    # Human confirmation
    if not dry_run:
        confirm = input(f"\nPost '{slug}' to LinkedIn? [y/N] ").strip().lower()
        if confirm != 'y':
            print("Cancelled.")
            sys.exit(0)

    # Publisher agent
    print(f"\n[2/2] Publishing...")
    cmd = [sys.executable, "agents/publisher.py", "--draft", draft_path, "--slug", slug]
    if dry_run:
        cmd.append("--dry-run")
    result = subprocess.run(cmd)

    if result.returncode == 0 and not dry_run:
        # Merge to main
        branch = f"topic/{slug}"
        subprocess.run(["git", "checkout", "main"])
        subprocess.run(["git", "merge", "--squash", branch])
        subprocess.run(["git", "commit", "-m", f"publish: {slug} — {datetime.date.today().isoformat()}"])
        subprocess.run(["git", "push", "origin", "main"])
        print(f"\n✓ Merged {branch} → main and pushed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Article Publisher Orchestrator")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--topic", help="Research + draft a new topic")
    group.add_argument("--publish", metavar="DRAFT_PATH", help="Publish a reviewed draft")
    group.add_argument("--review", metavar="DRAFT_PATH", help="Review a draft without publishing")
    parser.add_argument("--dry-run", action="store_true", help="Preview without posting to LinkedIn")
    args = parser.parse_args()

    if args.topic and not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set — required to research and draft new topics")
        sys.exit(1)

    if args.publish and not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set — required to publish via the Anthropic-powered publisher")
        sys.exit(1)

    if args.topic:
        run_pipeline(args.topic)
    elif args.publish:
        run_publish(args.publish, args.dry_run)
    elif args.review:
        review_draft(args.review)
