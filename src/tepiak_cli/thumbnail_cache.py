"""Session cache for Thumbnails (spec 003, D9).

Built Thumbnails, and "can't draw" results, are kept in memory for as long as
the app runs. An entry is found by the Image's path, modification time and
size, all read when the Folder was listed, so a lookup never touches the disk.
A change to a file that keeps both its modification time and its size is not
noticed; D9 accepts that.
"""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from tepiak_cli.file_helpers import ImageFile

type CacheKey = tuple[Path, int, int]


@dataclass(frozen=True)
class CachedThumbnail:
    """A cache hit. thumbnail is None when the Image can't be drawn."""

    thumbnail: Image.Image | None


class ThumbnailCache:
    # No size limit for now: memory grows with every Image seen this session.
    # Add a limit (for example least-recently-used) if that becomes a problem.

    def __init__(self) -> None:
        self._entries: dict[CacheKey, CachedThumbnail] = {}

    @staticmethod
    def _key(image: ImageFile) -> CacheKey:
        return (image.file_with_path, image.modified_ns, image.size_bytes)

    def get(self, image: ImageFile) -> CachedThumbnail | None:
        """The cached result for this Image, or None if it isn't cached."""
        return self._entries.get(self._key(image))

    def put(self, image: ImageFile, thumbnail: Image.Image | None) -> None:
        """Store a built Thumbnail, or None for "can't draw"; replaces any earlier one."""
        self._entries[self._key(image)] = CachedThumbnail(thumbnail)
