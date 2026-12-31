# 04: Session cache for Thumbnails

Status: in-progress
Blocked by: 03
Spec: `../spec.md` (D9)

## What

- Built Thumbnails (and "can't draw" results) are kept in memory for the session, found by the Image's path, modification time and size.
- A row whose Thumbnail is in the cache is drawn straight away, with no background build.
- Nothing is written to disk. No size limit for now; note in a comment if memory use turns out to be a problem.

Interface agreed with the tests:

- `ImageFile` gains `modified_ns` (`st_mtime_ns`), read in the same `stat` as the size, when the Folder is listed. The cache never reads the disk itself, so a lookup on the UI thread is cheap.
- New module `tepiak_cli/thumbnail_cache.py`:
  - `ThumbnailCache.get(image: ImageFile) -> CachedThumbnail | None`: `None` means not cached.
  - `ThumbnailCache.put(image: ImageFile, thumbnail: PIL.Image | None)`: a later `put` for the same file replaces the earlier one.
  - `CachedThumbnail` is a frozen dataclass with one field, `thumbnail: PIL.Image | None`, so a cached "can't draw" result (`None`) is not mistaken for a miss.
  - The key is `(file_with_path, modified_ns, size_bytes)`. A change that keeps both the time and the size is not noticed (accepted in D9).
- The app creates one `ThumbnailCache` in `TepiakCliApp.__init__` and hands it to the Image List. No module-level global: pytest runs every test in one process, and a global would leak between tests. No new constructor parameter.
- Cached rows are filled in when the rows are added (`show_images`), not by a worker. Only rows that miss are queued for a build.

## Acceptance criteria

Claude writes these tests first (unit tests for the cache, pilot tests for the app). The human writes the code to make them pass.

- [ ] Unit: same path, modification time and size is a hit; changing the file (new modification time or size) is a miss
- [ ] Unit: an empty cache misses; the same name in another Folder misses; a cached "can't draw" result hits with `thumbnail is None`; a second `put` replaces the first; `ImageFile.modified_ns` matches the file
- [ ] Pilot: going back to a Folder already seen this session draws its Thumbnails without calling the builder again
- [ ] Pilot: after a file is replaced and `r` is pressed, its Thumbnail is rebuilt
- [ ] `ruff` and `pytest` pass

## Comments
