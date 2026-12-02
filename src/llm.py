"""Thin LLM client with two interchangeable backends.

* ``anthropic`` - the official Anthropic Python SDK (needs ``pip install anthropic``
  and an ``ANTHROPIC_API_KEY`` or an ``ant auth login`` profile).
* ``claude-cli`` - the Claude Code CLI in headless mode (``claude -p``). It is called
  with our own system prompt, no tools, no MCP servers and no project settings, so
  the model only sees the prompt we send.

Both return the raw text of the model's reply.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time

DEFAULT_MODEL = "claude-opus-5-5"


def _find_claude_binary() -> str:
    for candidate in (os.environ.get("CLAUDE_BIN"), shutil.which("claude"), os.environ.get("CLAUDE_CODE_EXECPATH")):
        if candidate and os.path.exists(candidate):
            return candidate
    raise RuntimeError(
        "Claude CLI not found. Install Claude Code, or set CLAUDE_BIN to the binary, "
        "or use --backend anthropic with an API key."
    )


def call_claude_cli(system: str, user: str, model: str) -> str:
    cmd = [
        _find_claude_binary(), "-p",
        "--model", model,
        "--system-prompt", system,
        "--tools", "",
        "--strict-mcp-config",
        "--setting-sources", "",
        "--no-session-persistence",
        "--output-format", "json",
    ]
    proc = subprocess.run(cmd, input=user, capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise RuntimeError(f"claude CLI failed ({proc.returncode}): {proc.stderr or proc.stdout}")
    envelope = json.loads(proc.stdout)
    if envelope.get("is_error"):
        raise RuntimeError(f"claude CLI returned an error: {envelope.get('result')}")
    return envelope["result"]


def call_anthropic(system: str, user: str, model: str) -> str:
    import anthropic  # imported lazily so the CLI backend needs no extra package

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=model,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Model declined the request (stop_reason=refusal).")
    return "".join(block.text for block in response.content if block.type == "text")


def default_backend() -> str:
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return "anthropic"
    return "claude-cli"


def complete(system: str, user: str, model: str = DEFAULT_MODEL, backend: str | None = None,
             retries: int = 3) -> str:
    backend = backend or default_backend()
    if backend == "anthropic":
        return call_anthropic(system, user, model)  # the SDK retries transient errors itself
    if backend != "claude-cli":
        raise ValueError(f"Unknown backend: {backend}")
    for attempt in range(1, retries + 1):
        try:
            return call_claude_cli(system, user, model)
        except (RuntimeError, subprocess.TimeoutExpired) as exc:
            if attempt == retries:
                raise
            print(f"  attempt {attempt} failed ({str(exc)[:120]}...), retrying")
            time.sleep(5 * attempt)
    raise AssertionError("unreachable")
