# 02: Thumbnail column in the Image List

Status: in-progress
Blocked by: 01
Spec: `../spec.md` (D1, D2, D5, D6, D10, D11)

## What

- textual-image detects the drawing method once, before `App.run()` (import it at module level, before the app starts).
- `TepiakCliApp.__init__` takes `thumbnail_renderable: type | None = None`, a textual-image renderable class, and passes it to the `ImageList`. `None` means textual-image's auto detection (production). Tests pass the plain-Unicode class (`textual_image.renderable.unicode.Image`), the same way they pass `start_path`. No environment variable.
- The Image List `DataTable` gets a first column for the Thumbnail, with an **empty header**, before **Name** and **Size**. Image rows are added with `height=5`.
- Each Thumbnail is written into its cell (`update_cell`) when it's built. A "can't draw" result writes the placeholder.
- `ImageList.thumbnail_state(name: str) -> ThumbnailState` reports a row's state. `ThumbnailState` is an enum in `image_list_component.py` with `LOADING`, `DRAWN` and `PLACEHOLDER`. Tests read state only through this method, never from cell contents.
- The "Loading…", "No images in this folder" and "Cannot read this folder" rows put their text in the **Name** column, leave the Thumbnail cell empty, and are 1 line tall.
- PageUp/PageDown move the cursor (the `DataTable` already does this). **Home/End** jump to the first and last row; the `DataTable`'s own Home/End only scroll sideways in row mode, so the Image List overrides them.

Building may run in the foreground for every row in this issue; 03 moves it to the background and limits it to rows on screen. Because of that, the *loading* state can't be seen yet, so its test lives in 03.

## Acceptance criteria

Claude writes these pilot tests first (`tests/test_app.py`, plain-Unicode renderable passed to the app). The human writes the code to make them pass.

- [ ] Columns are Thumbnail (empty header), Name, Size; image rows are 5 lines tall
- [ ] Good Images end as *drawn*, using the renderable class passed to the app
- [ ] A corrupt Image ends as *placeholder* and the app keeps running
- [ ] Message rows show their text in the Name column, with an empty Thumbnail cell, 1 line tall
- [ ] PageUp/PageDown and Home/End move the cursor; Tab and the arrow keys still work
- [ ] Existing Image List tests still pass (messages, border title, ordering)
- [ ] Manual: real-picture Thumbnails in Ghostty/kitty
- [ ] `ruff` and `pytest` pass

## Comments
