"""Placeholder research must not reach a publishable draft, and only confirmed posts count as published."""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "agents"))

import claude_loop  # noqa: E402
import content_writer  # noqa: E402
import news_researcher  # noqa: E402
import orchestrator  # noqa: E402
import publisher  # noqa: E402
from claude_loop import MOCK_MARKER, AgentError  # noqa: E402

DRAFT = "word " * 400 + "\n\n#DataEngineering #AI\n"


def tool(name, **tool_input):
    return NS(stop_reason="tool_use", content=[NS(type="tool_use", id="t", name=name, input=tool_input)])


DONE = NS(stop_reason="end_turn", content=[NS(type="text", text="done")])


@pytest.fixture
def claude(monkeypatch, tmp_path):
    """Run in an empty folder, with Claude replaced by a scripted list of responses."""
    for key in ("BRAVE_API_KEY", "TAVILY_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    monkeypatch.setenv("LINKEDIN_ACCESS_TOKEN", "test")
    monkeypatch.setenv("LINKEDIN_AUTHOR_URN", "urn:li:person:test")
    monkeypatch.chdir(tmp_path)
    script = []

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def get_final_message(self):
            return script.pop(0)

    client = NS(messages=NS(stream=lambda **_: Stream()))
    monkeypatch.setattr(claude_loop.anthropic, "Anthropic", lambda **_: client)
    return script


def linkedin(monkeypatch, status=201, headers=None, error=None):
    calls = []

    def post(*_, **__):
        calls.append(1)
        if error:
            raise error
        return NS(status_code=status, headers=headers or {}, text="body")

    monkeypatch.setattr(requests, "post", post)
    return calls


def published():
    return list(Path("published").glob("*.md")) if Path("published").exists() else []


def gate(draft):
    return subprocess.run(["bash", str(ROOT / ".claude/hooks/pre-publish.sh"), str(draft)],
                          capture_output=True, text=True)


# ── Placeholder research ─────────────────────────────────────────────────────

def test_research_without_search_key_stops(tmp_path):
    env = {k: v for k, v in os.environ.items() if k not in ("BRAVE_API_KEY", "TAVILY_API_KEY")}
    result = subprocess.run(
        [sys.executable, str(ROOT / "agents/news_researcher.py"), "--topic", "x", "--output", str(tmp_path / "r.md")],
        env={**env, "ANTHROPIC_API_KEY": "test"}, capture_output=True, text=True)
    assert result.returncode == 1
    assert "No search key" in result.stdout
    assert not (tmp_path / "r.md").exists()


def test_mock_content_is_marked_and_blocked_from_publishing(claude):
    claude += [tool("save_research", content="brief", output_path="x"), DONE]
    news_researcher.run("topic", "d/research.md", use_mock=True)
    assert MOCK_MARKER in Path("d/research.md").read_text()

    with pytest.raises(AgentError, match="placeholder"):
        content_writer.run("d/research.md", "d/draft.md")

    claude += [tool("save_draft", content=DRAFT, output_path="x"), DONE]
    content_writer.run("d/research.md", "d/draft.md", allow_mock=True)
    result = gate("d/draft.md")
    assert result.returncode == 1
    assert "placeholder research" in result.stderr


def test_real_draft_passes_the_gate(claude):
    Path("draft.md").write_text(DRAFT)
    assert gate("draft.md").returncode == 0


def test_live_research_is_not_saved_without_search_results(claude, monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test")
    monkeypatch.setattr(requests, "post", lambda *_, **__: NS(raise_for_status=lambda: None, json=lambda: {"results": []}))
    claude += [tool("web_search", query="q"), tool("save_research", content="made up", output_path="x"), DONE]
    with pytest.raises(AgentError, match="No research brief"):
        news_researcher.run("topic", "d/research.md")
    assert not Path("d/research.md").exists()


# ── Publishing ───────────────────────────────────────────────────────────────

def test_confirmed_post_is_archived_with_its_real_url(claude, monkeypatch):
    Path("draft.md").write_text(DRAFT)
    linkedin(monkeypatch, headers={"X-RestLi-Id": "urn:li:share:1"})
    claude += [tool("post_to_linkedin", content="hi"), tool("archive_published", draft_path="draft.md", slug="s"), DONE]
    publisher.run("draft.md", "s")
    assert "feed/update/urn:li:share:1" in published()[0].read_text()


def test_confirmed_post_is_archived_even_if_claude_stops(claude, monkeypatch):
    Path("draft.md").write_text(DRAFT)
    linkedin(monkeypatch, headers={"X-RestLi-Id": "urn:li:share:1"})
    claude += [tool("post_to_linkedin", content="hi"), NS(stop_reason="max_tokens", content=[])]
    publisher.run("draft.md", "s")
    assert len(published()) == 1


@pytest.mark.parametrize("response", [
    {"status": 401},
    {"status": 201},  # no post ID
    {"error": requests.Timeout("timed out")},
])
def test_unconfirmed_post_is_never_archived_or_retried(claude, monkeypatch, response):
    Path("draft.md").write_text(DRAFT)
    calls = linkedin(monkeypatch, **response)
    claude += [tool("post_to_linkedin", content="hi"), tool("post_to_linkedin", content="hi"),
               tool("archive_published", draft_path="draft.md", slug="s"), DONE]
    with pytest.raises(AgentError, match="Not published"):
        publisher.run("draft.md", "s")
    assert len(calls) == 1
    assert not published()


def test_dry_run_never_posts(claude, monkeypatch):
    Path("draft.md").write_text(DRAFT)
    calls = linkedin(monkeypatch)
    claude += [tool("post_to_linkedin", content="hi"), DONE]
    publisher.run("draft.md", "s", dry_run=True)
    assert not calls and not published()


# ── Merging ──────────────────────────────────────────────────────────────────

@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository on topic/s with a remote, the real gate, and a stand-in publisher."""
    work = tmp_path / "work"
    git = lambda *a, cwd=work: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
    git("init", "--bare", "-b", "main", str(tmp_path / "remote.git"), cwd=tmp_path)
    git("init", "-b", "main", str(work), cwd=tmp_path)
    for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
        git("config", key, value)
    (work / ".claude/hooks").mkdir(parents=True)
    (work / ".claude/hooks/pre-publish.sh").write_text((ROOT / ".claude/hooks/pre-publish.sh").read_text())
    (work / "agents").mkdir()
    (work / "agents/publisher.py").write_text(
        "import os, sys\n"
        "if os.getenv('FAIL_POST'): sys.exit(1)\n"
        "os.makedirs('published', exist_ok=True); open('published/s.md', 'w').write('live')\n")
    git("add", "."); git("commit", "-m", "init"); git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("push", "origin", "main"); git("checkout", "-b", "topic/s")
    (work / "drafts/s").mkdir(parents=True)
    (work / "drafts/s/draft.md").write_text(DRAFT)
    git("add", "."); git("commit", "-m", "draft")
    monkeypatch.chdir(work)
    monkeypatch.setattr("builtins.input", lambda _: "y")
    return git


def test_published_article_reaches_main(repo):
    orchestrator.run_publish("drafts/s/draft.md")
    assert "published/s.md" in repo("ls-tree", "-r", "--name-only", "origin/main")


def test_failed_post_is_not_merged(repo, monkeypatch):
    monkeypatch.setenv("FAIL_POST", "1")
    before = repo("rev-parse", "main")
    with pytest.raises(SystemExit):
        orchestrator.run_publish("drafts/s/draft.md")
    assert repo("rev-parse", "main") == before
    assert repo("branch", "--show-current").strip() == "topic/s"
