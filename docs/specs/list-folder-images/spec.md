# Spec: List the Images in the Current Folder

Status: ready-for-agent

Terms (**Image**, **Folder**, **Folder Tree**, **Current Folder**, **Image List**) are defined in `/GLOSSARY.md`.

## Problem

tepiak's left pane is a Folder Tree, but the right pane is a `Placeholder`. The user can move between Folders but can't see which Images are in them.

## Goal

When the user selects a Folder in the Folder Tree, the right pane shows the Image List for that Folder.

## Out of scope

- Previewing or opening an Image
- Picking several Images, trashing, or any other action on Images
- Image dimensions or other details that need an image library (e.g. Pillow)
- Watching the disk for changes
- Audio, video, camera RAW files, PSD, SVG, ICO
- Choosing the start Folder on the command line (it stays the home folder)

## Decisions

| #   | Decision |
| --- | -------- |
| D1  | tepiak browses **Images** only. The idea of a "media file" (image/audio/video) is dropped from the code. |
| D2  | An Image is a non-hidden file whose extension is on a fixed list: `jpg jpeg png gif webp heic avif tif tiff bmp`, matched ignoring case. The file's contents are not checked. `mimetypes` is not used, so the rule is the same on every Python version and OS. |
| D3  | The Current Folder changes only when a Folder is **selected** (Enter or click). Moving the tree cursor onto a Folder does nothing. |
| D4  | Until the user selects a Folder, the Current Folder is the start Folder, so its Images are listed at launch. |
| D5  | The Image List holds only the Images directly inside the Current Folder, not those in subfolders. |
| D6  | Hidden files are not Images. Hidden directories are not shown in the Folder Tree. |
| D7  | Symlinks are followed: a symlink to an image file is an Image, and a symlink to a directory is shown in the Folder Tree as a Folder. A broken symlink is skipped. |
| D8  | Each row shows **Name** and **Size**, sorted by name with case ignored. Size uses readable 1024-based units with one decimal: `512 B`, `1.5 KB`, `2.0 MB`, `1.3 GB`. |
| D9  | The Image List can take focus (Tab) and has a row cursor moved by arrow keys. Rows do nothing yet. |
| D10 | Listing runs in the background. While it runs, the pane shows `Loading…`. If another Folder is selected before it finishes, the old result is thrown away and never shown. |
| D11 | No live watching. Selecting the Current Folder again reloads it, and pressing `r` reloads it too. |
| D12 | Border title of the Image List: `Images (<count>) — <Current Folder>`, with the home folder written as `~`. The Folder Tree title stays `Folder: <start folder>`. |
| D13 | Empty Folder: the pane says `No images in this folder`. Unreadable Folder (permission denied, removed, etc.): the pane says `Can't read this folder`. Neither case shows a dialog or crashes the app. |
| D14 | `MediaFile`, `get_media_file_list`, `get_file_list`, `is_media_file` and the `__main__` demo are removed from `file_helpers.py` and replaced by code named for Images. `send_to_trash_files` accepts Images only. |

## Acceptance criteria

1. At launch, the right pane lists the Images directly inside the start Folder, with Name and Size columns, sorted by name ignoring case.
2. Selecting another Folder in the Folder Tree replaces the Image List with that Folder's Images, and the border title shows the new count and path.
3. Moving the tree cursor without selecting does not change the Image List.
4. Files whose extensions aren't on the list (`.mp4`, `.mp3`, `.txt`, `.psd`, `.svg`, `.cr2`), hidden files (`.x.jpg`), broken symlinks and subfolders' contents never appear.
5. `PHOTO.JPG`, `scan.tif` and a symlink to a `.png` do appear.
6. An empty Folder shows `No images in this folder`; an unreadable Folder shows `Can't read this folder`; the app keeps running in both cases.
7. Hidden directories are not in the Folder Tree; symlinked directories are.
8. Tab moves focus between the Folder Tree and the Image List; arrow keys move the row cursor in the Image List.
9. Pressing `r` reloads the Image List for the Current Folder, picking up files added or removed since it was last loaded.
10. Selecting Folder B while Folder A is still loading ends with B's Images shown, never A's.
11. No code or user-facing text refers to "media" or "media file".

## Test plan

- **Unit tests** (`tests/test_file_helpers.py`), using `tmp_path`:
  - extension rule: allowed formats, ignoring case, rejected formats
  - hidden files skipped; subfolders not followed; symlink to an image included; broken symlink skipped
  - sorting by name ignoring case
  - size formatting at the edges: `0 B`, `1023 B`, `1.0 KB`, `1.0 MB`, `1.0 GB`
  - unreadable or missing Folder raises a clear error for the UI to catch
  - `send_to_trash_files` refuses files that aren't Images (send2trash monkeypatched)
- **Textual pilot tests** (`tests/test_app.py`), with the start Folder pointed at a `tmp_path` fixture tree:
  - launch lists the start Folder's Images and the border title is right
  - selecting a Folder updates the Image List; highlighting alone does not
  - empty and unreadable Folders show their messages
  - `r` picks up a file added after loading
  - Tab focus and the arrow-key cursor
  - selecting B while A loads ends showing B

## Issues

1. `issues/01-image-listing-core.md`: the rule for what is an Image, listing, size formatting, removing the media code
2. `issues/02-image-list-pane.md`: Image List pane showing the start Folder (blocked by 01)
3. `issues/03-select-folder-updates-image-list.md`: selecting a Folder updates the Image List; tree hides hidden folders (blocked by 02)
4. `issues/04-background-loading.md`: background loading and throwing away stale results (blocked by 03)
5. `issues/05-refresh-key.md`: `r` reload (blocked by 03)
