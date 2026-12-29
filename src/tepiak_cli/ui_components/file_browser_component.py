import logging
from collections.abc import Iterable
from pathlib import Path

from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import DirectoryTree

logger = logging.getLogger(__name__)


class FoldersOnlyTree(DirectoryTree):
    def filter_paths(self, paths: Iterable[Path]) -> Iterable[Path]:
        return [p for p in paths if p.is_dir()]


class FileBrowser(VerticalScroll):
    def __init__(self, start_path: Path | None = None) -> None:
        super().__init__()
        self.start_path: Path = (start_path or Path.home()).resolve()
        self.selected_path: Path = (start_path or Path.home()).resolve()
        self.can_focus: bool = False

    def get_selected_path(self) -> Path:
        return self.selected_path

    def compose(self) -> ComposeResult:
        yield FoldersOnlyTree(self.start_path, id="file-browser-component-tree")

    def _update_title(self) -> None:
        self.query_one(
            "#file-browser-component-tree", DirectoryTree
        ).border_title = f"Folder: {self.start_path}"

    def on_mount(self) -> None:
        self._update_title()

    def on_directory_tree_directory_selected(
        self, event: DirectoryTree.DirectorySelected
    ) -> None:
        self.selected_path = event.path
        self._update_title()
