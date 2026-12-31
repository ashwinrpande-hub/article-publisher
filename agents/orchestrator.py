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

BANNED_PHRASES = [
    "In today's rapidly evolving", "game-changing", "revolutionary",
    "In conclusion", "It goes without saying", "landscape", "synergy",
]


def slugify(text: str) -> str:
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text).strip('-')
    return text[:60]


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
    return all_pass


def run_pipeline(topic: str, mock: bool = False):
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
    ] + (["--mock"] if mock else []))
    if result.returncode != 0:
        print("ERROR: Research agent failed")
        sys.exit(1)

    # Step 2: Draft
    print(f"\n[2/3] Running ContentWriter agent...")
    result = subprocess.run([
        sys.executable, "agents/content_writer.py",
        "--research", research_path,
        "--output", draft_path
    ] + (["--mock"] if mock else []))
    if result.returncode != 0:
        print("ERROR: Content writer agent failed")
        sys.exit(1)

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
    cmd.append("--dry-run" if dry_run else "--yes")  # a human confirmed above
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print("\nNothing was archived or merged.")
        sys.exit(1)

    if not dry_run:
        branch = f"topic/{slug}"
        message = f"publish: {slug} — {datetime.date.today().isoformat()}"
        for step in (
            ["git", "add", f"drafts/{slug}", "published"],
            ["git", "commit", "-m", message],
            ["git", "checkout", "main"],
            ["git", "merge", "--squash", branch],
            ["git", "commit", "-m", message],
            ["git", "push", "origin", "main"],
        ):
            if subprocess.run(step).returncode != 0:
                print(f"\nThe article is live on LinkedIn, but this step failed: {' '.join(step)}")
                print("Finish the merge by hand. Do not publish again.")
                sys.exit(1)
        print(f"\n✓ Merged {branch} → main and pushed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Article Publisher Orchestrator")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--topic", help="Research + draft a new topic")
    group.add_argument("--publish", metavar="DRAFT_PATH", help="Publish a reviewed draft")
    group.add_argument("--review", metavar="DRAFT_PATH", help="Review a draft without publishing")
    parser.add_argument("--dry-run", action="store_true", help="Preview without posting to LinkedIn")
    parser.add_argument("--mock", action="store_true", help="Demo with placeholder research; the draft cannot be published")
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    if args.topic:
        run_pipeline(args.topic, args.mock)
    elif args.publish:
        run_publish(args.publish, args.dry_run)
    elif args.review:
        review_draft(args.review)
