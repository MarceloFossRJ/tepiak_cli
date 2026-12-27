import logging
from typing import ClassVar

from textual.app import App, ComposeResult
from textual.binding import Binding, BindingType
from textual.widgets import (
    Footer,
    Header,
)

from tepiak_cli.logging_config import setup_logging

logger = logging.getLogger(__name__)


class TepiakCliApp(App[None]):
    BINDINGS: ClassVar[list[BindingType]] = [Binding("q", "quit", "Quit")]
    CSS_PATH = "tepiak.tcss"

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        yield Footer()


def main() -> None:
    setup_logging()
    app = TepiakCliApp()
    app.run()
