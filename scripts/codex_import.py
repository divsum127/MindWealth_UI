#!/usr/bin/env python3
"""Import Codex chats into Claude Code so they can be resumed and indexed here.

Codex keeps one rollout file per chat under ~/.codex/sessions/YYYY/MM/DD/ and
~/.codex/archived_sessions/. Each one is converted into a Claude Code session
file in ~/.claude/projects/<slug>/, which makes it:

  * resumable — `claude --resume <id>` replays it as normal history, and
  * indexed — scripts/memory_sync.py picks it up like any other session, so it
    lands in docs/memory/MAP.md and the feature hubs.

What carries over is the conversation as it happened: every human prompt
(images included), every assistant reply, and every tool call paired with its
result — shell commands as Bash, MCP calls under their real mcp__server__tool
name, file edits with their diffs, web searches. Codex reasoning is encrypted
and does not carry over. Tool output is truncated to TOOL_OUTPUT_LIMIT chars so
a resumed chat does not open already past its context window; the original
rollout path is stamped on every converted session for the full text.

The session id is a uuid5 of the Codex thread id, so re-running overwrites the
same files rather than duplicating them. Only chats whose cwd is this repo are
imported.

Usage:
    python3 scripts/codex_import.py             # import all, then run memory_sync
    python3 scripts/codex_import.py --dry-run   # list what would be imported
    python3 scripts/codex_import.py --no-sync   # import only
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
CODEX_DIR = Path.home() / ".codex"
SESSION_DIR = Path.home() / ".claude" / "projects" / "-home-ubuntu-uiv2-git-MindWealth-UI"
SESSION_CWD = "/home/ubuntu/uiv2/git/MindWealth_UI"

NAMESPACE = uuid.UUID("6f1c8f5e-2b1a-4c4e-9d3a-c0de0c0de1a1")
ENTRYPOINT = "codex-import"
TOOL_OUTPUT_LIMIT = 4000


def rollout_files() -> list[Path]:
    files = list((CODEX_DIR / "sessions").rglob("*.jsonl"))
    files += list((CODEX_DIR / "archived_sessions").glob("*.jsonl"))
    return sorted(files)


def thread_names() -> dict[str, str]:
    names: dict[str, str] = {}
    index = CODEX_DIR / "session_index.jsonl"
    if index.exists():
        for line in index.read_text(encoding="utf-8").splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            names[rec["id"]] = rec.get("thread_name") or ""
    return names


def clip(text: str) -> str:
    if len(text) <= TOOL_OUTPUT_LIMIT:
        return text
    cut = len(text) - TOOL_OUTPUT_LIMIT
    return text[:TOOL_OUTPUT_LIMIT] + f"\n… [{cut} chars truncated in Codex import]"


def _image_block(url: str) -> dict | None:
    if not url.startswith("data:") or ";base64," not in url:
        return None
    head, data = url.split(";base64,", 1)
    return {"type": "image",
            "source": {"type": "base64", "media_type": head[5:] or "image/png", "data": data}}


def user_content(item: dict) -> list[dict]:
    blocks: list[dict] = []
    for part in item.get("content") or []:
        kind = part.get("type")
        if kind == "text" and part.get("text"):
            # Codex desktop escapes newlines in pasted markdown as "\<newline>".
            blocks.append({"type": "text", "text": part["text"].replace("\\\n", "\n")})
        elif kind == "image":
            block = _image_block(part.get("image_url") or "")
            blocks.append(block or {"type": "text", "text": "[image attached in Codex]"})
    return blocks


def _text_items(items: list) -> str:
    out = []
    for part in items or []:
        if isinstance(part, dict) and part.get("text"):
            out.append(part["text"])
    return "\n".join(out)


def tool_call(item: dict) -> tuple[str, dict, str, bool] | None:
    """(tool name, input, result text, is_error) for one Codex tool item."""
    kind = item["type"]
    failed = item.get("status") not in (None, "completed")

    if kind == "CommandExecution":
        cmd = item.get("command") or []
        command = cmd[-1] if isinstance(cmd, list) and cmd else str(cmd)
        out = item.get("stdout") or item.get("aggregated_output") or ""
        if item.get("stderr"):
            out += ("\n" if out else "") + item["stderr"]
        if item.get("exit_code") not in (None, 0):
            failed = True
            out += f"\n[exit code {item['exit_code']}]"
        return "Bash", {"command": command, "description": "Codex shell command"}, out or "(no output)", failed

    if kind == "McpToolCall":
        server = (item.get("server") or "mcp").replace("-", "_")
        result = item.get("result") or {}
        text = _text_items(result.get("content")) if isinstance(result, dict) else str(result)
        if item.get("error"):
            text += f"\n[error] {item['error']}"
            failed = True
        failed = failed or bool(isinstance(result, dict) and result.get("isError"))
        return f"mcp__{server}__{item.get('tool')}", item.get("arguments") or {}, text or "(no output)", failed

    if kind == "FileChange":
        changes = item.get("changes") or {}
        paths = list(changes)
        diff = "\n".join(f"--- {p} ({c.get('type')})\n{c.get('unified_diff') or c.get('content') or ''}"
                         for p, c in changes.items())
        params = {"file_path": paths[0] if paths else "", "files": paths, "patch": clip(diff)}
        return "CodexApplyPatch", params, "Patch applied." if not failed else "Patch failed.", failed

    if kind in ("WebSearch", "Extension"):
        action = item.get("action") or {}
        queries = action.get("queries") or [item.get("query") or action.get("query") or ""]
        hits = [f"- {r.get('title')} — {r.get('url')}" for r in item.get("results") or []
                if isinstance(r, dict) and r.get("url")]
        return "WebSearch", {"query": "; ".join(q for q in queries if q)}, "\n".join(hits) or "(results not stored)", False

    if kind == "DynamicToolCall":
        name = f"{item.get('namespace') or 'codex'}__{item.get('tool')}"
        return name, item.get("arguments") or {}, _text_items(item.get("content_items")) or "(no output)", failed

    if kind == "ImageView":
        path = (item.get("path") or "").replace("file://", "")
        return "Read", {"file_path": path}, "[image viewed in Codex; not carried over]", False

    return None


class Writer:
    """Appends Claude Code records with a single parentUuid chain."""

    def __init__(self, session_id: str, rollouts: list[Path], branch: str):
        self.session_id = session_id
        self.rollout = [str(r) for r in rollouts]
        self.branch = branch
        self.parent: str | None = None
        self.records: list[dict] = []
        self.prompts = 0
        self.n = 0

    def _base(self, ts: str) -> dict:
        self.n += 1
        rid = str(uuid.uuid5(NAMESPACE, f"{self.session_id}:{self.n}"))
        rec = {"parentUuid": self.parent, "isSidechain": False, "uuid": rid, "timestamp": ts,
               "userType": "external", "entrypoint": ENTRYPOINT, "cwd": SESSION_CWD,
               "sessionId": self.session_id, "version": "codex-import", "gitBranch": self.branch,
               "codexRollout": self.rollout}
        self.parent = rid
        return rec

    def human(self, ts: str, content: list[dict]) -> None:
        rec = self._base(ts)
        rec.update({"type": "user", "message": {"role": "user", "content": content},
                    "origin": {"kind": "human"}, "permissionMode": "bypassPermissions"})
        self.records.append(rec)
        self.prompts += 1

    def assistant(self, ts: str, content: list[dict]) -> str:
        rec = self._base(ts)
        rec.update({"type": "assistant", "message": {
            "id": f"msg_codex_{rec['uuid'].replace('-', '')[:24]}", "type": "message",
            "role": "assistant", "model": "codex-import", "content": content,
            "stop_reason": "tool_use" if content[-1]["type"] == "tool_use" else "end_turn",
            "stop_sequence": None, "usage": {"input_tokens": 0, "output_tokens": 0}}})
        self.records.append(rec)
        return rec["uuid"]

    def tool(self, ts: str, name: str, params: dict, result: str, is_error: bool) -> None:
        tool_id = "toolu_codex_" + uuid.uuid5(NAMESPACE, f"{self.session_id}:t{self.n}").hex[:20]
        source = self.assistant(ts, [{"type": "tool_use", "id": tool_id, "name": name, "input": params}])
        rec = self._base(ts)
        rec.update({"type": "user", "sourceToolAssistantUUID": source, "message": {
            "role": "user", "content": [{"type": "tool_result", "tool_use_id": tool_id,
                                         "content": clip(result), "is_error": is_error}]}})
        self.records.append(rec)


def read_rollout(rollout: Path) -> tuple[dict, list[tuple[str, dict]]]:
    meta: dict = {}
    events: list[tuple[str, dict]] = []
    with rollout.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            payload = rec.get("payload")
            if rec.get("type") == "session_meta" and not meta:
                meta = payload or {}
            elif isinstance(payload, dict) and payload.get("type") == "item_completed":
                events.append((rec.get("timestamp") or "", payload.get("item") or {}))
    return meta, events


def group_rollouts() -> dict[str, list[Path]]:
    """Codex id -> its rollout files. A resumed or archived thread can span several."""
    groups: dict[str, list[Path]] = {}
    for rollout in rollout_files():
        with rollout.open(encoding="utf-8", errors="replace") as fh:
            try:
                meta = json.loads(fh.readline()).get("payload") or {}
            except json.JSONDecodeError:
                continue
        codex_id = meta.get("id") or meta.get("session_id")
        if codex_id and meta.get("cwd") == SESSION_CWD:
            groups.setdefault(codex_id, []).append(rollout)
    return groups


def convert(codex_id: str, rollouts: list[Path], names: dict[str, str]) -> dict | None:
    branch = ""
    seen: set[str] = set()
    events: list[tuple[str, dict]] = []
    for rollout in rollouts:
        meta, evs = read_rollout(rollout)
        branch = ((meta.get("git") or {}).get("branch")) or branch
        for ts, item in evs:
            key = item.get("id") or f"{ts}:{json.dumps(item, sort_keys=True)[:200]}"
            if key not in seen:
                seen.add(key)
                events.append((ts, item))
    events.sort(key=lambda e: e[0])
    session_id = str(uuid.uuid5(NAMESPACE, codex_id))
    w = Writer(session_id, rollouts, branch or "chatbot-dev")
    for ts, item in events:
        kind = item.get("type")
        if kind == "UserMessage":
            content = user_content(item)
            if content:
                w.human(ts, content)
        elif kind == "AgentMessage":
            text = "\n".join(p.get("text", "") for p in item.get("content") or [] if p.get("text"))
            if text.strip() and w.prompts:
                w.assistant(ts, [{"type": "text", "text": text}])
        elif w.prompts:
            call = tool_call(item)
            if call:
                w.tool(ts, *call)

    if not w.prompts:
        return None

    title = names.get(codex_id) or ""
    first = next(b["text"] for r in w.records if r.get("origin")
                 for b in r["message"]["content"] if b["type"] == "text")
    w.records.append({"type": "custom-title", "customTitle": f"[Codex] {(title or first)[:70]}",
                      "sessionId": session_id})
    w.records.append({"type": "last-prompt", "lastPrompt": first[:200], "leafUuid": w.parent,
                      "sessionId": session_id})
    return {"codex_id": codex_id, "session_id": session_id, "title": title or first[:70],
            "prompts": w.prompts, "records": w.records, "rollouts": rollouts,
            "start": events[0][0] if events else ""}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-sync", action="store_true")
    args = ap.parse_args()

    names = thread_names()
    done = []
    for codex_id, rollouts in group_rollouts().items():
        conv = convert(codex_id, rollouts, names)
        if not conv:
            continue
        done.append(conv)
        if not args.dry_run:
            out = SESSION_DIR / f"{conv['session_id']}.jsonl"
            with out.open("w", encoding="utf-8") as fh:
                for rec in conv["records"]:
                    fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    for c in sorted(done, key=lambda c: c["start"]):
        print(f"{c['start'][:10]}  {c['session_id'][:8]}  {c['prompts']:>3} prompts  {c['title'][:60]}")
    print(f"\n{len(done)} Codex chats {'would be ' if args.dry_run else ''}imported into {SESSION_DIR}")

    if not args.dry_run and not args.no_sync:
        subprocess.run([sys.executable, str(BASE_DIR / "scripts" / "memory_sync.py")], check=False)


if __name__ == "__main__":
    main()
