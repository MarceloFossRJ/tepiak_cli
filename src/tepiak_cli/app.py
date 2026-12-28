import logging
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import HorizontalScroll, Vertical
from textual.widgets import Footer, Header, Placeholder

from tepiak_cli.logging_config import setup_logging
from tepiak_cli.ui_components.file_browser_component import FileBrowser

logger = logging.getLogger(__name__)


class TepiakCliApp(App[None]):
    BINDINGS: ClassVar[list[BindingType]] = [Binding("q", "quit", "Quit")]
    CSS_PATH = "tepiak.tcss"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with HorizontalScroll(id="app-main-container"):
            with Vertical(id="app-left-container"):
                yield FileBrowser()
            yield Placeholder()
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(FileBrowser).focus()


def main() -> None:
    setup_logging()
    app = TepiakCliApp()
    app.run()
