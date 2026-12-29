# 04: Background loading and throwing away stale results

Status: ready-for-agent
Blocked by: 03
Spec: `../spec.md` (D10)

## What

- Read the Folder off the UI thread (a Textual worker), so large Folders don't freeze the app.
- While loading, the Image List shows `Loading…`.
- Starting a new load cancels or supersedes the one in progress (e.g. an `exclusive` worker), and a superseded result is never shown.
- Errors raised in the worker still end in `Can't read this folder`, never an unhandled worker error.

## Acceptance criteria

- [ ] Pilot test: selecting Folder B while Folder A is still loading ends with B's Images shown (slow down A's listing in the test, e.g. with monkeypatch)
- [ ] Pilot test: `Loading…` appears while a slow listing runs
- [ ] Earlier pilot tests still pass (they wait for workers to finish)
- [ ] `ruff` and `pytest` pass

## Comments
