import logging
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import DataTable

logger = logging.getLogger(__name__)


class ImageList(VerticalScroll):
    def compose(self) -> ComposeResult:
        yield DataTable(id="image_list_data_table")

    def on_mount(self) -> None:
        table = self.query_one("#image_list_data_table")
        table.zebra_stripes = True
        table.add_column("Name", width=55, key="image_name")
        table.add_column("Size", width=20, key="image_size")
        table.cursor_type = "row"
        table.show_cursor = True

    def update_border(self, folder: Path, count: int) -> None:
        home = Path.home()
        shown = (
            "~" / folder.relative_to(home) if folder.is_relative_to(home) else folder
        )
        self.query_one(
            "#image_list_data_table"
        ).border_title = f"Images ({count}) — {shown}"
