# 03: Load only the rows on screen, in the background

Status: ready-for-human
Blocked by: 02
Spec: `../spec.md` (D7, D8)

## What

- Thumbnails are built off the UI thread, only for rows on screen (plus a small margin above and below). Scrolling or moving the cursor queues the newly shown rows.
- When the Current Folder changes, or `r` reloads it, pending Thumbnail work for the old list is cancelled or its results are dropped. A Thumbnail is only written into a row of the list it was built for.
- The UI stays responsive while Thumbnails load (the cursor moves, Folders can be selected).

## Acceptance criteria

Claude writes these pilot tests first. The human writes the code to make them pass.

- [ ] Name and Size show while a row's Thumbnail is still *loading* (moved here from 02, where building runs in the foreground)
- [ ] In a Folder with more Images than fit on screen, rows off screen stay *loading*, with no build started, until scrolled to
- [ ] Scrolling to the end gets the newly shown rows *drawn*
- [ ] Selecting Folder B while A's Thumbnails are loading: no row in B's list is drawn from one of A's Images (use a slow build to make this happen reliably)
- [ ] `r` while Thumbnails are loading ends with the reloaded list drawn correctly
- [ ] `ruff` and `pytest` pass

## Comments
