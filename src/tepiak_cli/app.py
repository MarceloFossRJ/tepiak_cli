import asyncio
import logging
from pathlib import Path
from typing import ClassVar

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import HorizontalScroll, Vertical
from textual.widgets import DirectoryTree, Footer, Header
from textual_image.renderable import Image as AutoRenderable

from tepiak_cli.file_helpers import (
    UnreadableFolderError,
    get_home_path,
    list_images,
)
from tepiak_cli.logging_config import setup_logging
from tepiak_cli.thumbnail_cache import ThumbnailCache
from tepiak_cli.ui_components.file_browser_component import FileBrowser
from tepiak_cli.ui_components.image_list_component import (
    ImageList,
    ImageTable,
    RowsMessage,
)

logger = logging.getLogger(__name__)


class TepiakCliApp(App[None]):
    def __init__(
        self, start_path: Path | None = None, thumbnail_renderable: type | None = None
    ) -> None:
        super().__init__()
        self.start_path: Path = (start_path or get_home_path()).resolve()
        self.thumbnail_renderable = thumbnail_renderable or AutoRenderable
        # One cache for the whole session, owned by the app.
        self.thumbnail_cache = ThumbnailCache()

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
    ]
    CSS_PATH = "tepiak.tcss"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with HorizontalScroll(id="app-main-container", can_focus=False):
            with Vertical(id="app-left-container"):
                yield FileBrowser(self.start_path)
            yield ImageList(can_focus=False, id="app-image-list-container")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(FileBrowser).focus()
        self.update_image_list_component(self.start_path)

    def action_refresh(self) -> None:
        self.update_image_list_component(
            folder=self.query_one(FileBrowser).selected_path
        )

    @on(DirectoryTree.DirectorySelected)
    def on_folder_select(self, event: DirectoryTree.DirectorySelected) -> None:
        """Populates the image files list with the  content of the selected folder"""
        self.update_image_list_component(event.path)

    @work(exclusive=True, group="image-list")
    async def update_image_list_component(self, folder: Path) -> None:
        data_table = self.query_one("#image-list-data-table", ImageTable)
        data_table.show_message(RowsMessage.START_LOADING)
        image_count = 0
        try:
            image_list = await asyncio.to_thread(list_images, folder)
            if not image_list:
                data_table.show_message(RowsMessage.NO_FILE)
            else:
                data_table.show_images(
                    image_list, self.thumbnail_renderable, self.thumbnail_cache
                )
                image_count = len(image_list)
        except UnreadableFolderError:
            data_table.show_message(RowsMessage.FOLDER_ERROR)
        self.query_one(ImageList).update_border(folder, image_count)


def main() -> None:
    setup_logging()
    app = TepiakCliApp()
    app.run()
