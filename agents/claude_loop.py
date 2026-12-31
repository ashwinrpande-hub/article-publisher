"""Shared Claude settings and tool loop for the research, writer and publisher agents."""

import anthropic

MODEL = "claude-sonnet-5-6"
EFFORT = "medium"
MAX_TOKENS = 32000  # thinking counts toward this limit, so leave room beyond the article itself

# Written into every file made from placeholder research. pre-publish.sh blocks on it.
MOCK_MARKER = "<!-- MOCK DATA: sample research, not real sources. Do not publish. -->"


class AgentError(RuntimeError):
    """The agent stopped before finishing its job."""


def run_tool_loop(client: anthropic.Anthropic, system: str, tools: list, messages: list,
                  execute, max_loops: int = 20) -> str:
    """Run Claude until it finishes, and return its closing text.

    Raises AgentError if it is cut off, refuses, or uses up max_loops.
    """
    for _ in range(max_loops):
        with client.messages.stream(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            output_config={"effort": EFFORT},
            system=system,
            tools=tools,
            messages=messages,
        ) as stream:
            response = stream.get_final_message()

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason == "end_turn":
            return "\n".join(b.text for b in response.content if b.type == "text")

        if response.stop_reason != "tool_use":
            raise AgentError(f"Claude stopped early (stop_reason: {response.stop_reason})")

        results = []
        for block in response.content:
            if block.type == "tool_use":
                print(f"[tool] {block.name}")
                results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": execute(block.name, block.input),
                })
        messages.append({"role": "user", "content": results})

    raise AgentError(f"Agent did not finish within {max_loops} steps")
