"""Unit tests for issue 04: the session cache for Thumbnails.

Covers docs/specs/003-image-thumbnails/issues/04-session-cache.md (D9).
A cache entry is found by the Image's path, modification time and size, all
taken from the ImageFile, which reads them when the Folder is listed. A test
"changes" a file the way a new listing would see it: it writes the file and
sets its time, then builds a fresh ImageFile.
"""

import os
from pathlib import Path

from PIL import Image

from tepiak_cli.file_helpers import ImageFile
from tepiak_cli.thumbnail_cache import CachedThumbnail, ThumbnailCache

SECOND_NS = 1_000_000_000


def make_image_file(folder: Path, name: str = "photo.jpg", size: int = 100) -> Path:
    path = folder / name
    path.write_bytes(b"x" * size)
    return path


def listed(path: Path) -> ImageFile:
    """The ImageFile a listing of the path's Folder would produce right now."""
    return ImageFile(path.name, path.parent)


def set_modified_ns(path: Path, modified_ns: int) -> None:
    os.utime(path, ns=(modified_ns, modified_ns))


def a_thumbnail(color: str = "red") -> Image.Image:
    return Image.new("RGB", (30, 20), color)


def test_image_file_records_modification_time(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)
    set_modified_ns(path, 1_700_000_000 * SECOND_NS)

    assert listed(path).modified_ns == 1_700_000_000 * SECOND_NS


def test_empty_cache_misses(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)

    assert ThumbnailCache().get(listed(path)) is None


def test_same_path_time_and_size_hits(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)
    cache = ThumbnailCache()
    thumbnail = a_thumbnail()
    cache.put(listed(path), thumbnail)

    # A fresh ImageFile for the unchanged file, as a second listing gives.
    found = cache.get(listed(path))

    assert isinstance(found, CachedThumbnail)
    assert found.thumbnail is thumbnail


def test_new_modification_time_misses(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)
    cache = ThumbnailCache()
    before = listed(path)
    cache.put(before, a_thumbnail())

    set_modified_ns(path, before.modified_ns + 10 * SECOND_NS)

    assert cache.get(listed(path)) is None


def test_new_size_misses(tmp_path: Path) -> None:
    path = make_image_file(tmp_path, size=100)
    cache = ThumbnailCache()
    before = listed(path)
    cache.put(before, a_thumbnail())

    path.write_bytes(b"x" * 200)
    set_modified_ns(path, before.modified_ns)  # only the size differs

    after = listed(path)
    assert after.modified_ns == before.modified_ns
    assert cache.get(after) is None


def test_same_name_in_another_folder_misses(tmp_path: Path) -> None:
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    in_a = make_image_file(tmp_path / "a")
    in_b = make_image_file(tmp_path / "b")
    set_modified_ns(in_a, 1_700_000_000 * SECOND_NS)
    set_modified_ns(in_b, 1_700_000_000 * SECOND_NS)  # same name, time and size
    cache = ThumbnailCache()
    cache.put(listed(in_a), a_thumbnail())

    assert cache.get(listed(in_b)) is None


def test_cant_draw_result_is_cached(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)
    cache = ThumbnailCache()
    cache.put(listed(path), None)

    found = cache.get(listed(path))

    assert found is not None, "a cached 'can't draw' result must not look like a miss"
    assert found.thumbnail is None


def test_second_put_replaces_the_first(tmp_path: Path) -> None:
    path = make_image_file(tmp_path)
    cache = ThumbnailCache()
    newer = a_thumbnail("blue")
    cache.put(listed(path), a_thumbnail("red"))
    cache.put(listed(path), newer)

    found = cache.get(listed(path))

    assert found is not None
    assert found.thumbnail is newer
