import logging
from enum import Enum
from pathlib import Path
from typing import ClassVar

from textual import work
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.widgets import DataTable
from textual.worker import get_current_worker

from tepiak_cli.file_helpers import ImageFile, format_file_size
from tepiak_cli.thumbnail_cache import ThumbnailCache
from tepiak_cli.thumbnails import build_thumbnail

logger = logging.getLogger(__name__)

ROW_HEIGHT = 5
THUMBNAIL_COLUMN = "image_thumb"


class ThumbnailState(Enum):
    LOADING = "loading"
    DRAWN = "drawing"
    PLACEHOLDER = "placeholder"


class RowsMessage(Enum):
    NO_FILE = "No images in this folder"
    FOLDER_ERROR = "Cannot read this folder"
    START_LOADING = "Loading…"
    READING_LIST = ""


class ImageTable(DataTable):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._thumbnail_states: dict[str, ThumbnailState] = {}
        self._renderable: type | None = None
        self._cache: ThumbnailCache | None = None
        self._order: list[ImageFile] = []  # Images in row order
        self._queued: set[str] = set()  # names already sent to a worker
        # Goes up every time the rows are replaced. A Thumbnail built for an
        # older list is dropped, even when the new list has the same name.
        self._generation = 0

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("home", "scroll_top", "First image", show=False),
        Binding("end", "scroll_bottom", "Last image", show=False),
    ]

    def set_thumbnail_state(self, name: str, state: ThumbnailState) -> None:
        self._thumbnail_states[name] = state

    def clear_thumbnail_states(self) -> None:
        self._thumbnail_states.clear()

    def thumbnail_state(self, name: str) -> ThumbnailState:
        return self._thumbnail_states[name]

    def _reset(self) -> None:
        self._generation += 1
        self.workers.cancel_group(self, "thumbnails")
        self._order = []
        self._queued = set()
        self.clear()
        self.clear_thumbnail_states()

    def show_message(self, text: RowsMessage) -> None:
        self._reset()
        if text == RowsMessage.NO_FILE:
            self.add_row("", RowsMessage.NO_FILE.value, "", height=1)
        elif text == RowsMessage.FOLDER_ERROR:
            self.add_row("", RowsMessage.FOLDER_ERROR.value, "", height=1)
        elif text == RowsMessage.START_LOADING:
            self.add_row("", RowsMessage.START_LOADING.value, "", height=1)

    def show_images(
        self,
        images: list[ImageFile],
        thumbnail_renderable: type,
        cache: ThumbnailCache,
    ) -> None:
        """Add every row at once.

        Rows already in the cache are drawn straight away. The others are built
        later, in the background, only once they are on screen.
        """
        self._reset()
        self._renderable = thumbnail_renderable
        self._cache = cache
        self._order = list(images)
        for f in images:
            self.add_row(
                "",
                f.name,
                format_file_size(f.size_bytes),
                height=ROW_HEIGHT,
                key=f.name,
            )
            self.set_thumbnail_state(f.name, ThumbnailState.LOADING)
            hit = cache.get(f)
            if hit is not None:
                self._queued.add(f.name)  # so load_visible never builds it
                self._fill(f.name, hit.thumbnail)
        # The table has no size until it has been laid out with its new rows.
        self.call_after_refresh(self.load_visible)

    def _visible_range(self) -> range:
        first = int(self.scroll_y) // ROW_HEIGHT
        on_screen = self.size.height // ROW_HEIGHT + 1  # +1 for a partly shown row
        margin = on_screen  # one extra screen above and below
        start = max(0, first - margin)
        stop = min(len(self._order), first + on_screen + margin)
        return range(start, stop)

    def load_visible(self) -> None:
        """Queue Thumbnails for the rows on screen (plus a margin) not queued yet."""
        if not self._order:
            return
        todo = []
        for i in self._visible_range():
            f = self._order[i]
            if f.name not in self._queued:
                self._queued.add(f.name)
                todo.append(f)
        if todo:
            self._build_thumbnails(self._generation, todo)

    @work(thread=True, group="thumbnails")
    def _build_thumbnails(self, generation: int, files: list[ImageFile]) -> None:
        worker = get_current_worker()
        for f in files:
            if worker.is_cancelled or generation != self._generation:
                return
            thumb = build_thumbnail(f.file_with_path)
            self.app.call_from_thread(self._apply_thumbnail, generation, f, thumb)

    def _apply_thumbnail(self, generation: int, image: ImageFile, thumb) -> None:
        # Cache it even if the list has moved on: it is still right for that
        # file, so going back to its Folder later costs nothing.
        if self._cache is not None:
            self._cache.put(image, thumb)
        if generation != self._generation:
            return  # built for a list that has since been replaced
        self._fill(image.name, thumb)

    def _fill(self, name: str, thumb) -> None:
        if thumb is not None and self._renderable is not None:
            cell = self._renderable(thumb, width=10, height=ROW_HEIGHT)
            state = ThumbnailState.DRAWN
        else:
            cell = "?"
            state = ThumbnailState.PLACEHOLDER
        self.update_cell(name, THUMBNAIL_COLUMN, cell)
        self.set_thumbnail_state(name, state)

    def on_mount(self) -> None:
        self.zebra_stripes = True
        self.add_column("", width=20, key=THUMBNAIL_COLUMN)
        self.add_column("Name", width=55, key="image_name")
        self.add_column("Size", width=10, key="image_size")
        self.cursor_type = "row"
        self.show_cursor = True
        self.cursor_foreground_priority = "renderable"
        # Arrow keys, PageUp/PageDown, Home/End and the mouse wheel all move
        # scroll_y, so this one hook loads rows as they come into view.
        self.watch(self, "scroll_y", lambda _old, _new: self.load_visible(), init=False)


class ImageList(VerticalScroll):
    def compose(self) -> ComposeResult:
        yield ImageTable(id="image-list-data-table")

    def thumbnail_state(self, name: str) -> ThumbnailState:
        return self.query_one(ImageTable).thumbnail_state(name)

    def update_border(self, folder: Path, count: int) -> None:
        home = Path.home()
        shown = (
            "~" / folder.relative_to(home) if folder.is_relative_to(home) else folder
        )
        self.query_one(
            "#image-list-data-table"
        ).border_title = f"Images ({count}) — {shown}"
