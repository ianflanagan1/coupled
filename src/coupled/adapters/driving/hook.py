"""The coupled-hook command: a Claude Code hook, reading the hook's event as JSON on stdin.

Registered as PreToolUse on Write|Edit|MultiEdit, it's the gate: it denies the first call in a
session that changes a line a COUPLED marker covers, giving the group's sites and table as the
reason. Registered as PostToolUse on Read, it adds the groups in the file read to Claude's
context. Anything else passes silently. If it fails, it says so to the user and lets the call
go ahead, rather than blocking every edit.

It doesn't see edits or reads made through Bash.
"""

import json
import logging
import os
from pathlib import Path

import msgspec

from coupled.core.decoded import as_list, as_table
from coupled.core.hook import Change, Replace, Rewrite
from coupled.orchestrators.hook import Hook

_EDITS = ("Edit", "MultiEdit", "Write")

# With no handler configured, logging's last resort writes each error and its trace to stderr.
_logger = logging.getLogger(__name__)


def run(hook: Hook, event_text: str) -> int:
    try:
        output = _handle(hook, event_text)
    except Exception as error:  # The catch-all for the hook's one invocation.
        _logger.exception("The coupled hook failed")
        output = {
            "systemMessage": (
                "The coupled hook failed, so it didn't check this call for COUPLED "
                + f"groups: {error!r}"
            )
        }
    if output is not None:
        print(json.dumps(output))
    return 0


def _handle(hook: Hook, event_text: str) -> dict[str, object] | None:
    event = as_table(msgspec.json.decode(event_text, type=object))
    if event is None:
        return None
    tool_input = as_table(event.get("tool_input"))
    if tool_input is None or not tool_input.get("file_path"):
        return None
    path = os.path.normpath(Path(str(tool_input["file_path"])).absolute())
    session = str(event.get("session_id", ""))
    name, tool = event.get("hook_event_name"), event.get("tool_name")
    if name == "PreToolUse" and tool in _EDITS:
        reason = hook.gate(session, path, _changes(str(tool), tool_input))
        if reason is None:
            return None
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    if name == "PostToolUse" and tool == "Read":
        text = hook.context(session, path)
        if text is None:
            return None
        return {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}}
    return None


def _changes(tool: str, tool_input: dict[str, object]) -> list[Change]:
    if tool == "Write":
        return [Rewrite(str(tool_input.get("content", "")))]
    edits = as_list(tool_input.get("edits")) if tool == "MultiEdit" else [tool_input]
    if edits is None:
        return []
    tables = [table for table in map(as_table, edits) if table is not None]
    return [
        Replace(str(table.get("old_string", "")), bool(table.get("replace_all")))
        for table in tables
    ]
