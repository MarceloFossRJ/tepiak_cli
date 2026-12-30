import logging
from enum import Enum
from pathlib import Path
from typing import ClassVar

from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import VerticalScroll
from textual.widgets import DataTable

logger = logging.getLogger(__name__)


class ThumbnailState(Enum):
    LOADING = "loading"
    DRAWN = "drawing"
    PLACEHOLDER = "placeholder"


def thumbnail_state(app, name):
    return app.query_one(ImageList).thumbnail_state(name)


class ImageTable(DataTable):
    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("home", "scroll_top", "First image", show=False),
        Binding("end", "scroll_bottom", "Last image", show=False),
    ]


class ImageList(VerticalScroll):
    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self._thumbnail_states: dict[str, ThumbnailState] = {}

    def compose(self) -> ComposeResult:
        yield ImageTable(id="image-list-data-table")

    def on_mount(self) -> None:
        table = self.query_one("#image-list-data-table")
        table.zebra_stripes = True
        table.add_column("", width=20, key="image_thumb")
        table.add_column("Name", width=55, key="image_name")
        table.add_column("Size", width=10, key="image_size")
        table.cursor_type = "row"
        table.show_cursor = True
        table.cursor_foreground_priority = "renderable"

    def set_thumbnail_state(self, name: str, state: ThumbnailState) -> None:
        self._thumbnail_states[name] = state

    def clear_thumbnail_states(self) -> None:
        self._thumbnail_states.clear()

    def thumbnail_state(self, name: str) -> ThumbnailState:
        return self._thumbnail_states[name]

    def update_border(self, folder: Path, count: int) -> None:
        home = Path.home()
        shown = (
            "~" / folder.relative_to(home) if folder.is_relative_to(home) else folder
        )
        self.query_one(
            "#image-list-data-table"
        ).border_title = f"Images ({count}) — {shown}"
