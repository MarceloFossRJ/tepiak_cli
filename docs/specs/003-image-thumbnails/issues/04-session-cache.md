# 04: Session cache for Thumbnails

Status: ready-for-human
Blocked by: 03
Spec: `../spec.md` (D9)

## What

- Built Thumbnails (and "can't draw" results) are kept in memory for the session, found by the Image's path, modification time and size.
- A row whose Thumbnail is in the cache is drawn straight away, with no background build.
- Nothing is written to disk. No size limit for now; note in a comment if memory use turns out to be a problem.

## Acceptance criteria

Claude writes these tests first (unit tests for the cache, pilot tests for the app). The human writes the code to make them pass.

- [ ] Unit: same path, modification time and size is a hit; changing the file (new modification time or size) is a miss
- [ ] Pilot: going back to a Folder already seen this session draws its Thumbnails without calling the builder again
- [ ] Pilot: after a file is replaced and `r` is pressed, its Thumbnail is rebuilt
- [ ] `ruff` and `pytest` pass

## Comments
