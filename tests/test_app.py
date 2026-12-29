"""Textual pilot tests for the app.

Issue 02 (docs/specs/list-folder-images/issues/02-image-list-pane.md):
the Image List pane shows the start Folder.
"""

import asyncio
import os
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest
from textual.pilot import Pilot
from textual.widget import Widget
from textual.widgets import DataTable, DirectoryTree, Footer, Header

from tepiak_cli.app import TepiakCliApp
from tepiak_cli.ui_components.file_browser_component import FileBrowser
from tepiak_cli.ui_components.image_list_component import ImageList

Check = Callable[[TepiakCliApp, Pilot], Awaitable[None]]


def run_app(start_path: Path, check: Check) -> TepiakCliApp:
    """Launch the app on start_path, let it settle, run check, then quit."""

    async def run() -> TepiakCliApp:
        app = TepiakCliApp(start_path=start_path)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await check(app, pilot)
            await pilot.press("q")
        return app

    return asyncio.run(run())


def make_file(folder: Path, name: str, size: int = 0) -> Path:
    path = folder / name
    path.write_bytes(b"x" * size)
    return path


def image_table(app: TepiakCliApp) -> DataTable:
    return app.query_one(ImageList).query_one(DataTable)


def table_rows(app: TepiakCliApp) -> list[tuple[str, ...]]:
    table = image_table(app)
    return [
        tuple(str(cell) for cell in table.get_row_at(index))
        for index in range(table.row_count)
    ]


def image_list_title(app: TepiakCliApp) -> str:
    """Border title of the Image List, wherever the bordered widget is."""
    image_list = app.query_one(ImageList)
    return str(image_list.border_title or image_table(app).border_title)


def is_inside(widget: Widget | None, container: Widget) -> bool:
    return widget is not None and (widget is container or container in widget.ancestors)


def assert_still_running(app: TepiakCliApp) -> None:
    assert app.is_running
    assert app.return_code is None


@pytest.fixture
def photos(tmp_path: Path) -> Path:
    """A start Folder with 3 Images, a non-Image and a subfolder."""
    make_file(tmp_path, "b.png", size=1536)
    make_file(tmp_path, "A.jpg", size=512)
    make_file(tmp_path, "c.gif", size=2 * 1024**2)
    make_file(tmp_path, "notes.txt")
    sub = tmp_path / "sub"
    sub.mkdir()
    make_file(sub, "nested.jpg")
    return tmp_path


# --- Existing smoke test ---------------------------------------------------


def test_app_starts_and_quits() -> None:
    async def run() -> TepiakCliApp:
        app = TepiakCliApp()
        async with app.run_test() as pilot:
            assert app.query_one(Header)
            assert app.query_one(Footer)
            await pilot.press("q")
        return app

    app = asyncio.run(run())
    assert app.return_code == 0


# --- Launch shows the start Folder -----------------------------------------


def test_launch_lists_start_folder_images_in_order(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert table_rows(app) == [
            ("A.jpg", "512 B"),
            ("b.png", "1.5 KB"),
            ("c.gif", "2.0 MB"),
        ]

    run_app(photos, check)


def test_image_list_has_name_and_size_columns(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        labels = [str(column.label) for column in image_table(app).columns.values()]
        assert labels == ["Name", "Size"]

    run_app(photos, check)


def test_folder_tree_and_image_list_start_from_same_folder(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert app.query_one(FileBrowser).start_path == photos.resolve()

    run_app(photos, check)


def test_border_title_shows_count_and_folder(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert image_list_title(app) == f"Images (3) — {photos.resolve()}"

    run_app(photos, check)


def test_border_title_writes_home_folder_as_tilde(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    pictures = home / "Pictures"
    pictures.mkdir()
    make_file(pictures, "a.jpg")

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert image_list_title(app) == "Images (1) — ~/Pictures"

    run_app(pictures, check)


def test_border_title_for_home_folder_itself_is_tilde(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path.resolve()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    make_file(home, "a.jpg")

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert image_list_title(app) == "Images (1) — ~"

    run_app(home, check)


# --- Empty and unreadable start Folders ------------------------------------


def test_empty_start_folder_shows_message(tmp_path: Path) -> None:
    make_file(tmp_path, "notes.txt")

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        cells = [cell for row in table_rows(app) for cell in row if cell]
        assert cells == ["No images in this folder"]
        assert image_list_title(app).startswith("Images (0)")
        assert_still_running(app)

    run_app(tmp_path, check)


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0, reason="needs POSIX perms, non-root"
)
def test_unreadable_start_folder_shows_message(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    make_file(locked, "a.jpg")
    locked.chmod(0o000)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        cells = [cell for row in table_rows(app) for cell in row if cell]
        assert cells == ["Cannot read this folder"]
        assert_still_running(app)

    try:
        app = run_app(locked, check)
    finally:
        locked.chmod(0o755)
    assert app.return_code == 0


# --- Focus and row cursor --------------------------------------------------


def test_tab_moves_focus_between_folder_tree_and_image_list(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        tree = app.query_one(DirectoryTree)
        image_list = app.query_one(ImageList)

        tree.focus()
        await pilot.pause()
        assert app.focused is tree

        await pilot.press("tab")
        assert is_inside(app.focused, image_list)

        await pilot.press("tab")
        assert app.focused is tree

    run_app(photos, check)


def test_arrow_keys_move_image_list_row_cursor(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        table = image_table(app)
        table.focus()
        await pilot.pause()

        assert table.show_cursor
        assert table.cursor_type == "row"
        assert table.cursor_row == 0

        await pilot.press("down")
        assert table.cursor_row == 1
        await pilot.press("down")
        assert table.cursor_row == 2
        await pilot.press("up")
        assert table.cursor_row == 1

    run_app(photos, check)
