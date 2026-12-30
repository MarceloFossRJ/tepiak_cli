import asyncio
import logging
from pathlib import Path
from typing import ClassVar

from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import HorizontalScroll, Vertical
from textual.widgets import DataTable, DirectoryTree, Footer, Header

from tepiak_cli.file_helpers import (
    UnreadableFolderError,
    format_file_size,
    get_home_path,
    list_images,
)
from tepiak_cli.logging_config import setup_logging
from tepiak_cli.ui_components.file_browser_component import FileBrowser
from tepiak_cli.ui_components.image_list_component import ImageList

logger = logging.getLogger(__name__)


class TepiakCliApp(App[None]):
    def __init__(self, start_path: Path | None = None) -> None:
        super().__init__()
        self.start_path: Path = (start_path or get_home_path()).resolve()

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
            yield ImageList(can_focus=False)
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
        data_table = self.query_one("#image_list_data_table", DataTable)
        data_table.clear()
        data_table.add_row("Loading…", "")
        try:
            image_list = await asyncio.to_thread(list_images, folder)
            data_table.clear()
            if not image_list:
                rows = [("No images in this folder", "")]
            else:
                rows = [(f.name, format_file_size(f.size_bytes)) for f in image_list]
        except UnreadableFolderError:
            data_table.clear()
            data_table.add_row("Cannot read this folder", "")
            return
        data_table.add_rows(rows)
        self.query_one(ImageList).update_border(folder, len(image_list))


def main() -> None:
    setup_logging()
    app = TepiakCliApp()
    app.run()
