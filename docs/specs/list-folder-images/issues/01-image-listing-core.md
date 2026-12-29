# 01: Image rule, listing and size formatting

Status: ready-for-agent
Blocked by: none
Spec: `../spec.md` (D1, D2, D5, D6, D7, D8, D13, D14)

## What

Replace the "media" helpers in `src/tepiak_cli/file_helpers.py` with Image-named code that has no UI:

- A check for whether a path is an Image: non-hidden, extension (ignoring case) in `jpg jpeg png gif webp heic avif tif tiff bmp`, and it resolves to a regular file (symlinks followed; broken symlinks rejected).
- A function that lists the Images directly inside a Folder: non-recursive, sorted by name ignoring case, giving each Image's name, path and size in bytes. If the Folder can't be read or doesn't exist, it raises an error the UI can catch and show as `Can't read this folder`. It must not crash.
- A function that turns a byte count into readable 1024-based units with one decimal (`512 B`, `1.5 KB`, `2.0 MB`, `1.3 GB`).
- `send_to_trash_files` uses the Image check, so it refuses anything that isn't an Image.
- Rename `MediaFile`, `get_media_file_list`, `get_file_list`, `is_media_file`, `get_file_metadata,` remove `round_up, and the `__main__` demo .

## Acceptance criteria

- [ ] Unit tests in `tests/test_file_helpers.py` cover every bullet under "Unit tests" in the spec's test plan
- [ ] No identifier or string with "media" is left in `src/`
- [ ] `ruff` and `pytest` pass

## Comments
