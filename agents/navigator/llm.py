"""Model backend for CrewAI: the Claude Code CLI."""

import os
import subprocess

from crewai import BaseLLM


def render(messages):
    if isinstance(messages, str):
        return "", messages
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    turns = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages if m["role"] != "system")
    return system, turns


class ClaudeCLI(BaseLLM):
    """Calls `claude -p` with every tool disabled, so the model can only return text."""

    def __init__(self, model="haiku", calls=None):
        super().__init__(model=model)
        self.calls = calls if calls is not None else []

    def supports_function_calling(self):
        return False

    def complete(self, system, turns):
        result = subprocess.run(
            ["claude", "-p", "--safe-mode", "--tools", "", "--no-session-persistence", "--model", self.model,
             "--system-prompt", system or "Answer exactly as asked."],
            input=turns, capture_output=True, text=True, timeout=120, cwd="/")
        if result.returncode:
            raise RuntimeError(f"claude exited {result.returncode}: {result.stderr[-300:]}")
        return result.stdout.strip()

    def call(self, messages, tools=None, callbacks=None, available_functions=None,
             from_task=None, from_agent=None, response_model=None):
        system, turns = render(messages)
        text = self.complete(system, turns)
        # The ReAct loop runs tools itself, so drop anything the model invents after an action.
        if "\nObservation:" in text:
            text = text.split("\nObservation:")[0]
        self.calls.append({"characters_in": len(system) + len(turns), "characters_out": len(text)})
        return text


def build_llm(calls):
    return ClaudeCLI(model=os.environ.get("CLAUDE_MODEL", "haiku"), calls=calls)
