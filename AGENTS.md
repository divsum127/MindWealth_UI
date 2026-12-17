# MindWealth_UI Codex Instructions

This repository's standing agent rules live in `CLAUDE.md`.

Before planning or editing in this repo, read `CLAUDE.md` and treat it as the
authoritative project guidance unless the user gives a newer instruction in the
current task.

Key bootstrapping note: the Claude project skills have been mirrored into
`~/.codex/skills` for Codex skill discovery. When a user invokes a familiar
Claude slash-style workflow such as `/refer`, `/sync-memory`, `/human-reply`,
or a MindWealth deploy/test workflow, look for the matching Codex skill first.
