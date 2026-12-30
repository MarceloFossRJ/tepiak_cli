# 02: Thumbnail column in the Image List

Status: ready-for-human
Blocked by: 01
Spec: `../spec.md` (D1, D2, D5, D6, D10, D11)

## What

- textual-image detects the drawing method once, before `App.run()` (import it at module level in the app, before the app starts). Tests need a way to force the plain-Unicode method.
- The Image List `DataTable` gets a first column for the Thumbnail, before **Name** and **Size**. Rows are added with `height=5`.
- Rows show Name and Size straight away with an empty Thumbnail cell; each Thumbnail is written into its cell (`update_cell`) when it's built. A "can't draw" result writes the placeholder.
- Each row's Thumbnail state (*loading*, *drawn*, *placeholder*) can be read, so tests don't need pixels.
- PageUp/PageDown and Home/End move the cursor (check what the `DataTable` already provides).
- The "Loading…", "No images in this folder" and "Cannot read this folder" rows still work with the extra column.

Building may run for every row in this issue; 03 limits it to rows on screen and moves it to the background.

## Acceptance criteria

Claude writes these pilot tests first (`tests/test_app.py`, plain-Unicode method forced). The human writes the code to make them pass.

- [ ] Rows have three columns (Thumbnail, Name, Size) and are 5 lines tall
- [ ] Name and Size show while a row is *loading*; good Images end as *drawn*
- [ ] A corrupt Image ends as *placeholder* and the app keeps running
- [ ] PageUp/PageDown and Home/End move the cursor; Tab and the arrow keys still work
- [ ] Existing Image List tests still pass (messages, border title, ordering)
- [ ] Manual: real-picture Thumbnails in Ghostty/kitty
- [ ] `ruff` and `pytest` pass

## Comments
