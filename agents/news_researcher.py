"""
News Researcher Agent
Searches the web for latest news on a topic and produces a structured research brief.
Uses Claude Sonnet + Anthropic Tool Use SDK.
"""

import os
import sys
import json
import argparse
import datetime
import anthropic

# ── Mock search results (fallback when no search API key) ─────────────────────
MOCK_RESULTS = {
    "ai data architecture": [
        {
            "title": "Snowflake Arctic Embed 2.0 Sets New Embedding Benchmark",
            "url": "https://www.snowflake.com/blog/arctic-embed-2",
            "date": "2026-04-20",
            "snippet": "Snowflake releases Arctic Embed 2.0, outperforming OpenAI text-embedding-3-large on MTEB with 1.5× faster inference and native Snowflake Cortex integration.",
            "source_type": "vendor_blog"
        },
        {
            "title": "DuckDB 1.2 Ships Persistent Secrets and Delta Lake Native Support",
            "url": "https://duckdb.org/2026/04/15/duckdb-1-2.html",
            "date": "2026-04-15",
            "snippet": "DuckDB 1.2 adds persistent secret management, native Delta Lake reads without Spark, and JSON auto-schema inference — making it a serious OLAP contender.",
            "source_type": "official_release"
        },
        {
            "title": "Apache Iceberg REST Catalog Becomes De Facto Standard",
            "url": "https://iceberg.apache.org/blog/rest-catalog-standard",
            "date": "2026-04-10",
            "snippet": "Databricks, Snowflake, AWS, and Google Cloud all committed to the Iceberg REST Catalog spec. Open table format wars settling into interoperability.",
            "source_type": "official_blog"
        },
        {
            "title": "Anthropic Claude 3.7 Tool Use: Agentic Data Pipelines in Production",
            "url": "https://www.anthropic.com/blog/claude-37-agents",
            "date": "2026-04-08",
            "snippet": "Teams report 60-80% reduction in pipeline incident response time using Claude's tool use for autonomous DQ monitoring and auto-remediation.",
            "source_type": "vendor_blog"
        },
        {
            "title": "Data Mesh at Scale: Lessons from 50 Enterprise Implementations",
            "url": "https://martinfowler.com/articles/data-mesh-scale-2026.html",
            "date": "2026-04-05",
            "snippet": "ThoughtWorks analysis of 50 data mesh implementations: 73% report faster time-to-insight, but only 40% achieved true domain ownership within 18 months.",
            "source_type": "research"
        },
        {
            "title": "Google BigQuery Announces Continuous Queries GA",
            "url": "https://cloud.google.com/blog/bigquery-continuous-queries-ga",
            "date": "2026-04-02",
            "snippet": "BigQuery Continuous Queries now GA — sub-second latency streaming SQL without a separate stream processing engine. Direct challenge to Flink on cloud.",
            "source_type": "official_announcement"
        },
    ]
}

# ── Tool Definitions ──────────────────────────────────────────────────────────
TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for recent articles, announcements, and research on a topic. Returns list of results with title, URL, date, snippet.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "max_results": {"type": "integer", "description": "Max results to return (default 10)", "default": 10}
            },
            "required": ["query"]
        }
    },
    {
        "name": "fetch_url",
        "description": "Fetch full text content of a URL for detailed reading.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "URL to fetch"}
            },
            "required": ["url"]
        }
    },
    {
        "name": "validate_source",
        "description": "Check if a URL is reachable (HTTP 200). Returns true/false.",
        "input_schema": {
            "type": "object",
            "properties": {
                "url": {"type": "string"}
            },
            "required": ["url"]
        }
    },
    {
        "name": "save_research",
        "description": "Save the completed research brief to a markdown file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "content": {"type": "string", "description": "Full markdown research brief"},
                "output_path": {"type": "string", "description": "File path to save to"}
            },
            "required": ["content", "output_path"]
        }
    }
]

SYSTEM_PROMPT = """You are a technology news researcher specializing in data engineering, AI, machine learning, databases, and data architecture.

Your job:
1. Generate 4-6 targeted search queries for the given topic from different angles
2. Execute searches and collect results
3. Identify the 5 most relevant, recent (last 90 days), credible sources
4. Extract key findings, statistics, quotes, expert opinions
5. Identify the most interesting angle that hasn't been overwritten by other publications
6. Save a structured research brief in this exact format:

## Topic
<one-line topic statement>

## Key Findings
- <finding 1> [Source: <title>, <url>]
- <finding 2> [Source: <title>, <url>]
(minimum 5 findings)

## Sources
| Title | URL | Date | Type |
|-------|-----|------|------|

## Angle Recommendation
<What makes this interesting? What angle hasn't been covered? Why now?>

## Data Points
<Specific stats, numbers, benchmarks — these go directly into the article>

## Quotes / Key Claims
<Direct quotes or paraphrasable claims with attribution>

## Draft Hook Suggestion
<A compelling 1-3 line opening for the article>

Rules:
- Minimum 5 validated sources before saving
- At least 2 must be primary sources (official docs, papers, vendor announcements)
- Flag if topic was widely covered in last 7 days
- If fewer than 3 sources found: report the gap and stop
"""

# ── Tool Execution ────────────────────────────────────────────────────────────
def execute_tool(name: str, tool_input: dict, topic: str, output_path: str) -> str:
    use_mock = not (os.getenv("BRAVE_API_KEY") or os.getenv("TAVILY_API_KEY"))

    if name == "web_search":
        query = tool_input["query"]
        if use_mock:
            # Return mock results for demo
            key = next((k for k in MOCK_RESULTS if k in topic.lower()), list(MOCK_RESULTS.keys())[0])
            results = MOCK_RESULTS[key][:tool_input.get("max_results", 10)]
            return json.dumps({"results": results, "mode": "MOCK", "query": query})

        # Real search via Brave or Tavily
        try:
            import requests
            if os.getenv("TAVILY_API_KEY"):
                resp = requests.post("https://api.tavily.com/search", json={
                    "api_key": os.getenv("TAVILY_API_KEY"),
                    "query": query,
                    "search_depth": "advanced",
                    "max_results": tool_input.get("max_results", 10)
                }, timeout=15)
                data = resp.json()
                return json.dumps({"results": data.get("results", [])})
            else:
                resp = requests.get("https://api.search.brave.com/res/v1/web/search",
                    headers={"Accept": "application/json", "X-Subscription-Token": os.getenv("BRAVE_API_KEY")},
                    params={"q": query, "count": tool_input.get("max_results", 10)},
                    timeout=15)
                data = resp.json()
                results = [{"title": r["title"], "url": r["url"], "snippet": r.get("description", "")}
                           for r in data.get("web", {}).get("results", [])]
                return json.dumps({"results": results})
        except Exception as e:
            return json.dumps({"error": str(e), "results": []})

    elif name == "fetch_url":
        if use_mock:
            return json.dumps({"content": f"[MOCK] Full article content for {tool_input['url']}", "mode": "MOCK"})
        try:
            import requests
            resp = requests.get(tool_input["url"], timeout=10, headers={"User-Agent": "ArticlePublisher/1.0"})
            return json.dumps({"content": resp.text[:5000], "status": resp.status_code})
        except Exception as e:
            return json.dumps({"error": str(e)})

    elif name == "validate_source":
        if use_mock:
            return json.dumps({"reachable": True, "status": 200, "mode": "MOCK"})
        try:
            import requests
            resp = requests.head(tool_input["url"], timeout=8, allow_redirects=True)
            return json.dumps({"reachable": resp.status_code == 200, "status": resp.status_code})
        except Exception as e:
            return json.dumps({"reachable": False, "error": str(e)})

    elif name == "save_research":
        path = output_path or tool_input.get("output_path", "drafts/research.md")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(tool_input["content"])
        print(f"\n✓ Research saved → {path}")
        return json.dumps({"saved": True, "path": path})

    return json.dumps({"error": f"Unknown tool: {name}"})


# ── Agent Loop ────────────────────────────────────────────────────────────────
def run(topic: str, output_path: str):
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    use_mock = not (os.getenv("BRAVE_API_KEY") or os.getenv("TAVILY_API_KEY"))
    mode = "MOCK (no search API key)" if use_mock else "LIVE"

    print("=" * 70)
    print("  Article Publisher — News Researcher Agent")
    print(f"  Topic  : {topic}")
    print(f"  Output : {output_path}")
    print(f"  Mode   : {mode}")
    print("=" * 70)

    messages = [{"role": "user", "content": f"Research the following topic for a LinkedIn article:\n\n**Topic**: {topic}\n\nToday's date: {datetime.date.today().isoformat()}\n\nSave the research brief to: {output_path}"}]

    loop_count = 0
    max_loops = 20

    while loop_count < max_loops:
        loop_count += 1
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=8192,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            print("\n✓ Research agent completed.")
            break

        if response.stop_reason == "tool_use":
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    print(f"[tool] {block.name}({json.dumps(block.input)[:80]}...)" if len(json.dumps(block.input)) > 80 else f"[tool] {block.name}({json.dumps(block.input)})")
                    result = execute_tool(block.name, block.input, topic, output_path)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result
                    })
            messages.append({"role": "user", "content": tool_results})

    # Print final text response
    for block in response.content:
        if hasattr(block, "text"):
            print(f"\n{block.text}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="News Researcher Agent")
    parser.add_argument("--topic", required=True, help="Topic to research")
    parser.add_argument("--output", required=True, help="Output path for research.md")
    args = parser.parse_args()

    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        sys.exit(1)

    run(args.topic, args.output)
