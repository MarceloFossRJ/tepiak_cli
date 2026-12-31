# 03: Load only the rows on screen, in the background

Status: in-progress
Blocked by: 02
Spec: `../spec.md` (D7, D8)

## What

- Thumbnails are built off the UI thread, only for rows on screen (plus a small margin above and below). Scrolling or moving the cursor queues the newly shown rows.
- When the Current Folder changes, or `r` reloads it, pending Thumbnail work for the old list is cancelled or its results are dropped. A Thumbnail is only written into a row of the list it was built for.
- The UI stays responsive while Thumbnails load (the cursor moves, Folders can be selected).
- Building moves into `ImageList`: `image_list_component.py` imports `build_thumbnail` at module level and calls it by that name, so tests can replace it there (`SlowThumbnails` in `tests/test_app.py`, built like `SlowListing`).
- "On screen plus a margin" is pinned loosely by the tests (app at 120 × 40, 40 Images): the first row is built at launch, none of the last 10 are, End gets the last row built, and fewer than 40 are built in total. The margin size is the implementer's choice.

## Acceptance criteria

Claude writes these pilot tests first. The human writes the code to make them pass.

- [ ] Name and Size show while a row's Thumbnail is still *loading* (moved here from 02, where building runs in the foreground)
- [ ] In a Folder with more Images than fit on screen, rows off screen stay *loading*, with no build started, until scrolled to
- [ ] Scrolling to the end gets the newly shown rows *drawn*
- [ ] Selecting Folder B while A's Thumbnails are loading: no row in B's list is drawn from one of A's Images, including when both Folders hold a file with the same name (use a slow build to make this happen reliably)
- [ ] `r` while Thumbnails are loading ends with the reloaded list drawn correctly
- [ ] While builds are held: the cursor moves, and selecting another Folder lists its Images
- [ ] `ruff` and `pytest` pass

## Comments
