# Spec: Thumbnails in the Image List

Status: ready-for-human

Terms (**Image**, **Folder**, **Current Folder**, **Image List**, **Thumbnail**) are defined in `/GLOSSARY.md`.

## Problem

The Image List shows each Image's name and size, but not what is in it. To find a picture the user has to recognise it by its file name.

## Goal

Each row of the Image List starts with a Thumbnail of the Image, drawn in the terminal with [textual-image](https://github.com/lnqs/textual-image).

## Out of scope

- Previewing one Image large, or opening it in another app
- A grid / gallery layout, or a key to switch between layouts
- A key to turn Thumbnails off
- Letting the user change the Thumbnail size
- Pixel dimensions or other Image details
- A cache on disk (the cache lives only for the session)
- Animating GIFs or WebPs
- Making sure it works in terminals textual-image doesn't support (Warp, GNOME Terminal, Windows Console)

## Decisions

| #   | Decision |
| --- | -------- |
| D1  | The Image List stays a `DataTable`. A new first column holds the Thumbnail, before **Name** and **Size**. Each Thumbnail is a textual-image Rich renderable written into its cell. (The prototype showed this works, along with the cursor and scrolling.) |
| D2  | Each row is 5 lines tall. A Thumbnail fits a box 10 columns × 5 rows and keeps the Image's proportions. The user can't change this size. |
| D3  | Every format on the Image list gets a real Thumbnail: jpg, jpeg, png, gif, webp, heic, avif, tif, tiff, bmp. Pillow decodes them; `pillow-heif` is added for HEIC. |
| D4  | When a Thumbnail is built, it is rotated according to the EXIF orientation tag, and only the first frame of animated GIFs and WebPs is used. |
| D5  | If an Image can't be drawn (corrupt file, content that doesn't match the extension), its row stays and a placeholder goes in the Thumbnail cell. The definition of **Image** doesn't change: contents are still never checked to decide whether a file is an Image. |
| D6  | While a row's Thumbnail is loading, Name and Size show straight away and the Thumbnail cell is empty. The row's height never changes. |
| D7  | Thumbnails are built in the background, and only for rows on screen (or about to be shown by scrolling). |
| D8  | When the Current Folder changes, or `r` reloads it, Thumbnails still loading for the old list are thrown away and never drawn into the new one (same rule as D10 in `docs/specs/002-list-folder-images/spec.md`). |
| D9  | Built Thumbnails are kept in memory for the session. A cache entry is found by the Image's path, modification time and size, so pressing `r` after a file changes rebuilds its Thumbnail. Nothing is written to disk. |
| D10 | The drawing method is chosen by textual-image's auto detection: kitty graphics, then Sixel, then half-block characters, then plain Unicode as the last resort. Detection runs once, before the app starts, because the terminal can't be queried after that. |
| D11 | Keyboard behaviour is the same as before (Tab moves focus, arrow keys move the cursor), plus PageUp/PageDown and Home/End. Zebra stripes and the highlighted cursor row stay. |
| D12 | Supported terminals: kitty and Ghostty (kitty graphics) are tested. iTerm2 and WezTerm (Sixel) are best effort: they get a manual check before release, but don't block acceptance. |
| D13 | Work split: **Claude writes the tests, a human writes the code.** Every issue is `ready-for-human`; its tests are written first, from the acceptance criteria. |

## Acceptance criteria

1. At launch, each row of the Image List shows a Thumbnail, then Name, then Size. Rows are 5 lines tall.
2. Thumbnails keep the Image's proportions inside a 10 × 5 box.
3. A Thumbnail appears for each listed format, including HEIC and AVIF.
4. A photo with an EXIF rotation tag is shown upright. An animated GIF shows its first frame without moving.
5. A corrupt `.jpg` keeps its row and shows the placeholder. The app keeps running.
6. Name and Size show before the Thumbnail is ready. The empty cell is replaced by the Thumbnail when it's done, and the row height never changes.
7. Opening a Folder with hundreds of Images doesn't build Thumbnails for rows that are off screen until the user scrolls to them.
8. Selecting Folder B while Folder A's Thumbnails are loading never draws one of A's Thumbnails in B's list.
9. Going back to a Folder already seen this session shows its Thumbnails without building them again. After a file is replaced and `r` is pressed, that file's Thumbnail is rebuilt.
10. Tab, the arrow keys, PageUp/PageDown and Home/End work in the Image List.
11. Ghostty and kitty show real-picture Thumbnails. A terminal without graphics shows half-block Thumbnails.

## Test plan

Claude writes these tests before the code is written (D13).

- **Unit tests** (`tests/test_thumbnails.py`), with generated images in `tmp_path`:
  - every format on the list gives a Thumbnail no bigger than the box, with proportions kept
  - EXIF orientation is applied; only the first frame of an animated GIF is used
  - a corrupt file and a file with the wrong content give "can't draw" (not an exception)
  - cache: hit for the same path, modification time and size; miss after the file changes
- **Textual pilot tests** (`tests/test_app.py`), with the drawing method forced to plain Unicode and checking each row's Thumbnail state (*loading*, *drawn*, *placeholder*), not pixels:
  - rows have three columns and are 5 lines tall; Name and Size show while the Thumbnail is *loading*
  - a corrupt Image ends as *placeholder*
  - only rows on screen get *drawn*; scrolling draws more
  - selecting B while A loads: no row of B is ever drawn from one of A's Images
  - `r` after a file is replaced rebuilds its Thumbnail; going back to a Folder already seen uses the cache
  - PageUp/PageDown and Home/End move the cursor
- No snapshot tests for Thumbnails. Terminals draw graphics differently, so snapshots would be fragile.
- Manual check before release: iTerm2 and WezTerm (Sixel) (D12).

## Prototype

Branch `prototype/thumbnails` (commit `f15d9ca`, not to be merged): `src/tepiak_cli/prototype_thumbnails.py`. It settled:

- textual-image renderables work inside `DataTable` cells and keep the cursor and scrolling (D1)
- scrolling is clean in Ghostty with kitty graphics
- HEIC, AVIF, EXIF rotation and the placeholder all work
- the 10 × 5 box is the right size (D2)

Its `make_thumbnail` function is a starting point for issue 01.

## Issues

1. `issues/01-build-thumbnail.md`: building a Thumbnail from an Image file, and the placeholder
2. `issues/02-thumbnail-column.md`: Thumbnail column in the Image List (blocked by 01)
3. `issues/03-load-visible-rows.md`: load only the rows on screen, in the background; throw away stale results (blocked by 02)
4. `issues/04-session-cache.md`: session cache by path, modification time and size (blocked by 03)
