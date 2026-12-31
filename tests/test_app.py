"""Textual pilot tests for the app.

Issue 02 (docs/specs/list-folder-images/issues/02-image-list-pane.md):
the Image List pane shows the start Folder.

Issue 03 (docs/specs/list-folder-images/issues/03-select-folder-updates-image-list.md):
selecting a Folder updates the Image List; the tree hides hidden folders.

Issue 04 (docs/specs/list-folder-images/issues/04-background-loading.md):
the Image List loads in the background and never shows a superseded result.

Issue 05 (docs/specs/list-folder-images/issues/05-refresh-key.md):
`r` reloads the Image List for the Current Folder.

Spec 003, issue 02 (docs/specs/003-image-thumbnails/issues/02-thumbnail-column.md):
the Image List has a Thumbnail column.

Spec 003, issue 03 (docs/specs/003-image-thumbnails/issues/03-load-visible-rows.md):
Thumbnails load in the background, only for rows on screen.

Spec 003, issue 04 (docs/specs/003-image-thumbnails/issues/04-session-cache.md):
built Thumbnails are kept for the session and reused until the file changes.

(The list-folder-images spec now lives in docs/specs/002-list-folder-images/.)
"""

import asyncio
import os
import threading
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import ClassVar

import pytest
from PIL import Image
from textual.pilot import Pilot
from textual.widget import Widget
from textual.widgets import DataTable, DirectoryTree, Footer, Header
from textual.widgets._footer import FooterKey
from textual.widgets.tree import TreeNode
from textual_image.renderable.unicode import Image as UnicodeRenderable

from tepiak_cli import app as app_module
from tepiak_cli.app import TepiakCliApp
from tepiak_cli.file_helpers import UnreadableFolderError, format_file_size
from tepiak_cli.ui_components import image_list_component
from tepiak_cli.ui_components.file_browser_component import (
    FileBrowser,
    FoldersOnlyTree,
)
from tepiak_cli.ui_components.image_list_component import ImageList, ThumbnailState

Check = Callable[[TepiakCliApp, Pilot], Awaitable[None]]


async def wait_for_image_list(app: TepiakCliApp) -> None:
    """Wait for the Image List's workers to finish.

    Not app.workers.wait_for_complete() with no arguments: the DirectoryTree
    keeps a _loader worker running for the whole life of the app, so waiting
    for every worker never returns. An empty list means "every worker" to
    wait_for_complete, so return early when the load has already finished.
    """
    workers = [worker for worker in app.workers if worker.group == "image-list"]
    if workers:
        await app.workers.wait_for_complete(workers)


def run_app(
    start_path: Path,
    check: Check,
    wait: bool = True,
    renderable: type = UnicodeRenderable,
) -> TepiakCliApp:
    """Launch the app on start_path, let it settle, run check, then quit.

    With wait=True, the check starts after the first load of the Image List
    has finished. Pass wait=False when a test holds
    the first load back on purpose.

    Thumbnails are always drawn with the plain-Unicode renderable (or the one
    given), so tests behave the same whatever terminal pytest runs in.
    """

    async def run() -> TepiakCliApp:
        app = TepiakCliApp(start_path=start_path, thumbnail_renderable=renderable)
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            if wait:
                await wait_for_image_list(app)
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


def column_index(table: DataTable, label: str) -> int:
    labels = [str(column.label) for column in table.ordered_columns]
    return labels.index(label)


def table_rows(app: TepiakCliApp) -> list[tuple[str, ...]]:
    """(Name, Size) of every row, found by header label.

    The Thumbnail column is left out: its cells hold pictures, not text.
    Message rows ("Loading…" etc.) must put their text in the Name column
    to be seen here.
    """
    table = image_table(app)
    name, size = column_index(table, "Name"), column_index(table, "Size")
    rows = []
    for index in range(table.row_count):
        cells = table.get_row_at(index)
        rows.append((str(cells[name]), str(cells[size])))
    return rows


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
        labels = [str(column.label) for column in image_table(app).ordered_columns]
        assert labels == ["", "Name", "Size"]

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


# --- Issue 03: selecting a Folder updates the Image List -------------------


async def wait_until(pilot: Pilot, condition: Callable[[], bool]) -> None:
    """Pause until condition() is true; the tree loads in the background."""
    for _ in range(100):
        if condition():
            return
        await pilot.pause(0.02)
    raise AssertionError("condition never became true")


def tree_children(app: TepiakCliApp) -> dict[str, TreeNode]:
    tree = app.query_one(DirectoryTree)
    return {node.data.path.name: node for node in tree.root.children if node.data}


async def select_folder(
    app: TepiakCliApp, pilot: Pilot, name: str, wait: bool = True
) -> None:
    """Move the tree cursor onto the named child of the start Folder, press Enter.

    With wait=True, returns once the Image List has finished loading.
    """
    tree = app.query_one(DirectoryTree)
    await wait_until(pilot, lambda: name in tree_children(app))
    tree.focus()
    tree.move_cursor(tree_children(app)[name])
    await pilot.pause()
    await pilot.press("enter")
    await pilot.pause(0.1)
    if wait:
        await wait_for_image_list(app)
        await pilot.pause()


@pytest.fixture
def two_folders(tmp_path: Path) -> Path:
    """Start Folder with one Image and a subfolder "trip" with two Images."""
    make_file(tmp_path, "home.jpg")
    trip = tmp_path / "trip"
    trip.mkdir()
    make_file(trip, "b.png", size=2048)
    make_file(trip, "A.jpg", size=100)
    return tmp_path


def test_selecting_folder_shows_its_images(two_folders: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "trip")

        assert table_rows(app) == [("A.jpg", "100 B"), ("b.png", "2.0 KB")]

    run_app(two_folders, check)


def test_selecting_folder_updates_border_title(two_folders: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "trip")

        trip = two_folders.resolve() / "trip"
        assert image_list_title(app) == f"Images (2) — {trip}"

    run_app(two_folders, check)


def test_selecting_folder_keeps_folder_tree_title(two_folders: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "trip")

        tree = app.query_one(DirectoryTree)
        assert str(tree.border_title) == f"Folder: {two_folders.resolve()}"

    run_app(two_folders, check)


def test_selecting_empty_folder_shows_message(two_folders: Path) -> None:
    (two_folders / "empty").mkdir()

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "empty")

        cells = [cell for row in table_rows(app) for cell in row if cell]
        assert cells == ["No images in this folder"]
        assert image_list_title(app).startswith("Images (0)")

    run_app(two_folders, check)


def test_highlighting_folder_without_selecting_changes_nothing(
    two_folders: Path,
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        tree = app.query_one(DirectoryTree)
        await wait_until(pilot, lambda: "trip" in tree_children(app))
        rows_before = table_rows(app)
        title_before = image_list_title(app)

        tree.focus()
        await pilot.press("down")  # cursor moves onto "trip", no Enter
        await pilot.pause(0.1)

        assert tree.cursor_node is tree_children(app)["trip"]
        assert table_rows(app) == rows_before == [("home.jpg", "0 B")]
        assert image_list_title(app) == title_before

    run_app(two_folders, check)


def test_selecting_current_folder_again_reloads_it(two_folders: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "trip")
        make_file(two_folders / "trip", "c.gif")

        await select_folder(app, pilot, "trip")

        names = [row[0] for row in table_rows(app)]
        assert names == ["A.jpg", "b.png", "c.gif"]
        assert image_list_title(app).startswith("Images (3)")

    run_app(two_folders, check)


def test_selecting_symlinked_folder_shows_target_images(tmp_path: Path) -> None:
    start = tmp_path / "start"
    start.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    make_file(elsewhere, "far.jpg")
    (start / "linked").symlink_to(elsewhere, target_is_directory=True)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "linked")

        assert table_rows(app) == [("far.jpg", "0 B")]

    run_app(start, check)


def test_folder_tree_hides_hidden_folders(tmp_path: Path) -> None:
    (tmp_path / "visible").mkdir()
    (tmp_path / ".hidden").mkdir()

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: "visible" in tree_children(app))

        assert sorted(tree_children(app)) == ["visible"]

    run_app(tmp_path, check)


def test_filter_paths_keeps_only_visible_folders(tmp_path: Path) -> None:
    visible = tmp_path / "visible"
    visible.mkdir()
    hidden = tmp_path / ".hidden"
    hidden.mkdir()
    image = make_file(tmp_path, "a.jpg")
    hidden_target = tmp_path / ".secret"
    hidden_target.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(visible, target_is_directory=True)
    shortcut = tmp_path / "shortcut"  # visible link to a hidden folder
    shortcut.symlink_to(hidden_target, target_is_directory=True)
    broken = tmp_path / "broken"
    broken.symlink_to(tmp_path / "nowhere")

    # Use the app's own tree: a DirectoryTree created outside a running app
    # leaves its watch_path coroutine un-awaited, and Python warns about it.
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        tree = app.query_one(FoldersOnlyTree)
        kept = tree.filter_paths([visible, hidden, image, linked, shortcut, broken])

        assert sorted(path.name for path in kept) == ["linked", "shortcut", "visible"]

    run_app(tmp_path, check)


# --- Issue 04: background loading -----------------------------------------


class SlowListing:
    """Stands in for list_images in the app; chosen Folders wait for a gate.

    hold(folder) makes listing that Folder block, in the worker's thread,
    until release(folder). finished(folder) is set once a held listing has
    returned, so a test can wait for a superseded result to arrive.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.real = app_module.list_images
        self.gates: dict[Path, threading.Event] = {}
        self.done: dict[Path, threading.Event] = {}
        self.errors: dict[Path, Exception] = {}
        monkeypatch.setattr(app_module, "list_images", self)

    def hold(self, folder: Path) -> None:
        key = folder.resolve()
        self.gates[key] = threading.Event()
        self.done[key] = threading.Event()

    def release(self, folder: Path) -> None:
        self.gates[folder.resolve()].set()

    def finished(self, folder: Path) -> bool:
        return self.done[folder.resolve()].is_set()

    def fail(self, folder: Path, error: Exception) -> None:
        self.errors[folder.resolve()] = error

    def release_all(self) -> None:
        for gate in self.gates.values():
            gate.set()

    def __call__(self, folder: str | Path | None = None):
        key = Path(folder).resolve()
        if key in self.errors:
            raise self.errors[key]
        if key in self.gates:
            # The timeout keeps a broken test from hanging the whole run.
            self.gates[key].wait(timeout=5)
            try:
                return self.real(folder)
            finally:
                self.done[key].set()
        return self.real(folder)


@pytest.fixture
def slow(monkeypatch: pytest.MonkeyPatch):
    listing = SlowListing(monkeypatch)
    yield listing
    listing.release_all()


def table_cells(app: TepiakCliApp) -> list[str]:
    return [cell for row in table_rows(app) for cell in row if cell]


@pytest.fixture
def folders_a_and_b(tmp_path: Path) -> Path:
    """Start Folder with subfolders "a" (one Image) and "b" (two Images)."""
    make_file(tmp_path, "start.jpg")
    a = tmp_path / "a"
    a.mkdir()
    make_file(a, "from_a.jpg")
    b = tmp_path / "b"
    b.mkdir()
    make_file(b, "from_b1.jpg")
    make_file(b, "from_b2.png")
    return tmp_path


B_ROWS = [("from_b1.jpg", "0 B"), ("from_b2.png", "0 B")]


def test_loading_shown_while_start_folder_lists(
    photos: Path, slow: SlowListing
) -> None:
    slow.hold(photos)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])

        slow.release(photos)
        await wait_for_image_list(app)
        await pilot.pause()

        assert [row[0] for row in table_rows(app)] == ["A.jpg", "b.png", "c.gif"]

    run_app(photos, check, wait=False)


def test_loading_shown_while_selected_folder_lists(
    folders_a_and_b: Path, slow: SlowListing
) -> None:
    a = folders_a_and_b / "a"
    slow.hold(a)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a", wait=False)
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])

        slow.release(a)
        await wait_for_image_list(app)
        await pilot.pause()

        assert table_rows(app) == [("from_a.jpg", "0 B")]

    run_app(folders_a_and_b, check)


def test_app_stays_responsive_while_loading(photos: Path, slow: SlowListing) -> None:
    slow.hold(photos)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])
        tree = app.query_one(DirectoryTree)
        table = image_table(app)

        tree.focus()
        await pilot.pause()
        await pilot.press("tab")  # handled while the listing is still held

        assert app.focused is table
        assert not slow.finished(photos)

    run_app(photos, check, wait=False)


def test_selecting_b_while_a_loads_shows_b(
    folders_a_and_b: Path, slow: SlowListing
) -> None:
    a = folders_a_and_b / "a"
    slow.hold(a)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a", wait=False)
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])

        await select_folder(app, pilot, "b")
        assert table_rows(app) == B_ROWS

        # Let A's listing return now; its result must be thrown away.
        slow.release(a)
        await wait_until(pilot, lambda: slow.finished(a))
        await wait_for_image_list(app)
        await pilot.pause(0.1)

        assert table_rows(app) == B_ROWS
        b = folders_a_and_b.resolve() / "b"
        assert image_list_title(app) == f"Images (2) — {b}"

    run_app(folders_a_and_b, check)


def test_a_finishing_before_b_still_ends_showing_b(
    folders_a_and_b: Path, slow: SlowListing
) -> None:
    a = folders_a_and_b / "a"
    b = folders_a_and_b / "b"
    slow.hold(a)
    slow.hold(b)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a", wait=False)
        await select_folder(app, pilot, "b", wait=False)

        # A returns first, while B is still loading: A must not be shown.
        slow.release(a)
        await wait_until(pilot, lambda: slow.finished(a))
        await pilot.pause(0.1)
        assert table_cells(app) == ["Loading…"]

        slow.release(b)
        await wait_for_image_list(app)
        await pilot.pause()

        assert table_rows(app) == B_ROWS

    run_app(folders_a_and_b, check)


def test_error_in_worker_shows_message_and_app_keeps_running(
    folders_a_and_b: Path, slow: SlowListing
) -> None:
    slow.fail(folders_a_and_b / "a", UnreadableFolderError("gone"))

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a")

        assert table_cells(app) == ["Cannot read this folder"]
        assert_still_running(app)

        await select_folder(app, pilot, "b")
        assert table_rows(app) == B_ROWS

    app = run_app(folders_a_and_b, check)
    assert app.return_code == 0


# --- Issue 05: `r` reloads the Image List ----------------------------------


async def press_refresh(app: TepiakCliApp, pilot: Pilot) -> None:
    await pilot.press("r")
    await pilot.pause()
    await wait_for_image_list(app)
    await pilot.pause()


def image_names(app: TepiakCliApp) -> list[str]:
    return [row[0] for row in table_rows(app)]


def test_refresh_picks_up_added_image(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert image_list_title(app).startswith("Images (3)")
        make_file(photos, "d.webp")

        await press_refresh(app, pilot)

        assert image_names(app) == ["A.jpg", "b.png", "c.gif", "d.webp"]
        assert image_list_title(app) == f"Images (4) — {photos.resolve()}"

    run_app(photos, check)


def test_refresh_drops_deleted_image(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        (photos / "b.png").unlink()

        await press_refresh(app, pilot)

        assert image_names(app) == ["A.jpg", "c.gif"]
        assert image_list_title(app).startswith("Images (2)")

    run_app(photos, check)


def test_refresh_after_last_image_deleted_shows_message(tmp_path: Path) -> None:
    only = make_file(tmp_path, "only.jpg")

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        only.unlink()

        await press_refresh(app, pilot)

        assert table_cells(app) == ["No images in this folder"]
        assert image_list_title(app).startswith("Images (0)")

    run_app(tmp_path, check)


def test_refresh_reloads_selected_folder_not_start_folder(
    two_folders: Path,
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "trip")
        make_file(two_folders / "trip", "c.gif")
        make_file(two_folders, "also_home.jpg")  # must not show up

        await press_refresh(app, pilot)

        assert image_names(app) == ["A.jpg", "b.png", "c.gif"]
        trip = two_folders.resolve() / "trip"
        assert image_list_title(app) == f"Images (3) — {trip}"

    run_app(two_folders, check)


def test_refresh_ignores_highlighted_but_unselected_folder(
    two_folders: Path,
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        tree = app.query_one(DirectoryTree)
        await wait_until(pilot, lambda: "trip" in tree_children(app))
        tree.focus()
        await pilot.press("down")  # cursor onto "trip", not selected
        await pilot.pause()

        await press_refresh(app, pilot)

        assert image_names(app) == ["home.jpg"]

    run_app(two_folders, check)


@pytest.mark.parametrize("pane", ["folder tree", "image list"])
def test_refresh_works_whichever_pane_has_focus(photos: Path, pane: str) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        widget = (
            app.query_one(DirectoryTree) if pane == "folder tree" else image_table(app)
        )
        widget.focus()
        await pilot.pause()
        make_file(photos, "d.webp")

        await press_refresh(app, pilot)

        assert "d.webp" in image_names(app)

    run_app(photos, check)


def test_refresh_loads_in_background(photos: Path, slow: SlowListing) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        slow.hold(photos)

        await pilot.press("r")
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])

        slow.release(photos)
        await wait_for_image_list(app)
        await pilot.pause()

        assert image_names(app) == ["A.jpg", "b.png", "c.gif"]

    run_app(photos, check)


def test_refresh_is_shown_in_footer(photos: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        footer_keys = {
            key.key: key.description for key in app.query_one(Footer).query(FooterKey)
        }
        assert footer_keys.get("r") == "Refresh"

    run_app(photos, check)


# --- Spec 003, issue 02: Thumbnail column ------------------------------------


def make_picture(folder: Path, name: str, color: str = "red") -> Path:
    """A real, decodable image (make_file only writes placeholder bytes)."""
    path = folder / name
    Image.new("RGB", (400, 200), color).save(path)
    return path


@pytest.fixture
def pictures(tmp_path: Path) -> Path:
    """Start Folder with 3 real Images and one corrupt Image."""
    make_picture(tmp_path, "a.png", "red")
    make_picture(tmp_path, "b.jpg", "green")
    make_picture(tmp_path, "c.gif", "blue")
    (tmp_path / "corrupt.jpg").write_bytes(b"this is not an image")
    return tmp_path


def thumbnail_state(app: TepiakCliApp, name: str) -> ThumbnailState:
    return app.query_one(ImageList).thumbnail_state(name)


async def wait_for_thumbnails(app: TepiakCliApp, pilot: Pilot) -> None:
    """Wait until no row's Thumbnail is still loading."""
    names = [name for name, _size in table_rows(app)]
    await wait_until(
        pilot,
        lambda: all(
            thumbnail_state(app, name) is not ThumbnailState.LOADING for name in names
        ),
    )


class RecordingRenderable(UnicodeRenderable):
    """Plain-Unicode renderable that remembers each Thumbnail it was made for."""

    made: ClassVar[list[object]] = []

    def __init__(self, image, *args, **kwargs) -> None:
        RecordingRenderable.made.append(image)
        super().__init__(image, *args, **kwargs)


def test_thumbnail_column_comes_first_with_empty_header(pictures: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        table = image_table(app)
        assert [str(column.label) for column in table.ordered_columns] == [
            "",
            "Name",
            "Size",
        ]

    run_app(pictures, check)


def test_image_rows_are_five_lines_tall(pictures: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        heights = [row.height for row in image_table(app).ordered_rows]
        assert heights == [5, 5, 5, 5]

    run_app(pictures, check)


def test_good_images_end_drawn(pictures: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_for_thumbnails(app, pilot)
        for name in ["a.png", "b.jpg", "c.gif"]:
            assert thumbnail_state(app, name) is ThumbnailState.DRAWN, name

    run_app(pictures, check)


def test_thumbnails_use_the_renderable_given_to_the_app(pictures: Path) -> None:
    RecordingRenderable.made = []

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_for_thumbnails(app, pilot)
        assert len(RecordingRenderable.made) == 3  # a.png, b.jpg, c.gif

    run_app(pictures, check, renderable=RecordingRenderable)


def test_corrupt_image_ends_as_placeholder_and_keeps_its_row(pictures: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_for_thumbnails(app, pilot)
        assert thumbnail_state(app, "corrupt.jpg") is ThumbnailState.PLACEHOLDER
        assert ("corrupt.jpg", "20 B") in table_rows(app)
        assert_still_running(app)

    run_app(pictures, check)


def test_name_and_size_show_next_to_thumbnails(pictures: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_for_thumbnails(app, pilot)
        assert [name for name, _size in table_rows(app)] == [
            "a.png",
            "b.jpg",
            "c.gif",
            "corrupt.jpg",
        ]

    run_app(pictures, check)


def message_row(app: TepiakCliApp) -> tuple[str, str, int]:
    """(Thumbnail cell, Name cell, height) of the only row in the table."""
    table = image_table(app)
    assert table.row_count == 1
    cells = table.get_row_at(0)
    return (
        str(cells[0]),
        str(cells[column_index(table, "Name")]),
        (table.ordered_rows[0].height),
    )


def test_empty_folder_message_is_in_name_column_one_line_tall(
    tmp_path: Path,
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert message_row(app) == ("", "No images in this folder", 1)

    run_app(tmp_path, check)


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0, reason="needs POSIX perms, non-root"
)
def test_unreadable_folder_message_is_in_name_column_one_line_tall(
    tmp_path: Path,
) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o000)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        assert message_row(app) == ("", "Cannot read this folder", 1)

    try:
        run_app(locked, check)
    finally:
        locked.chmod(0o755)


def test_loading_message_is_in_name_column_one_line_tall(
    photos: Path, slow: SlowListing
) -> None:
    slow.hold(photos)

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: table_cells(app) == ["Loading…"])
        assert message_row(app) == ("", "Loading…", 1)
        slow.release(photos)
        await wait_for_image_list(app)

    run_app(photos, check, wait=False)


@pytest.fixture
def many_images(tmp_path: Path) -> Path:
    """20 Images: more 5-line rows than fit on screen."""
    for index in range(20):
        make_file(tmp_path, f"img_{index:02}.jpg")
    return tmp_path


async def focus_image_list(app: TepiakCliApp, pilot: Pilot) -> DataTable:
    table = image_table(app)
    table.focus()
    await pilot.pause()
    assert table.cursor_row == 0
    return table


def test_end_and_home_jump_to_last_and_first_row(many_images: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        table = await focus_image_list(app, pilot)

        await pilot.press("end")
        assert table.cursor_row == 19

        await pilot.press("home")
        assert table.cursor_row == 0

    run_app(many_images, check)


def test_page_down_and_page_up_move_by_a_screen(many_images: Path) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        table = await focus_image_list(app, pilot)

        await pilot.press("pagedown")
        after_page_down = table.cursor_row
        assert after_page_down > 1  # more than one row at a time

        await pilot.press("pageup")
        assert table.cursor_row < after_page_down

    run_app(many_images, check)


# --- Spec 003, issue 03: load only the rows on screen, in the background -----


class SlowThumbnails:
    """Stands in for build_thumbnail in the Image List; records and holds builds.

    started lists the resolved path of every build, in the order they began.
    hold(path) makes that Image's build wait, in its worker thread, until
    release(path); hold_all() does the same for every build. finished(path)
    is set once a held build has returned. Each Thumbnail returned is tagged
    with its source file in image.info["source"], so a test can tell which
    file a drawn Thumbnail came from.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.real = image_list_component.build_thumbnail
        self.started: list[Path] = []
        self.gates: dict[Path, threading.Event] = {}
        self.done: dict[Path, threading.Event] = {}
        self.everything = threading.Event()
        self.everything.set()
        monkeypatch.setattr(image_list_component, "build_thumbnail", self)

    def hold(self, path: Path) -> None:
        key = path.resolve()
        self.gates[key] = threading.Event()
        self.done[key] = threading.Event()

    def hold_all(self) -> None:
        self.everything.clear()

    def release(self, path: Path) -> None:
        self.gates[path.resolve()].set()

    def release_all(self) -> None:
        self.everything.set()
        for gate in self.gates.values():
            gate.set()

    def finished(self, path: Path) -> bool:
        return self.done[path.resolve()].is_set()

    def __call__(self, path: Path):
        key = Path(path).resolve()
        self.started.append(key)
        # The timeouts keep a broken test from hanging the whole run.
        self.everything.wait(timeout=5)
        if key in self.gates:
            self.gates[key].wait(timeout=5)
        try:
            thumb = self.real(path)
            if thumb is not None:
                thumb.info["source"] = key
            return thumb
        finally:
            if key in self.done:
                self.done[key].set()


@pytest.fixture
def slow_thumbs(monkeypatch: pytest.MonkeyPatch):
    thumbs = SlowThumbnails(monkeypatch)
    yield thumbs
    thumbs.release_all()


def format_size(path: Path) -> str:
    return format_file_size(path.stat().st_size)


def drawn_sources(start: int = 0) -> list[Path]:
    """Source files of the Thumbnails drawn so far (RecordingRenderable)."""
    return [image.info.get("source") for image in RecordingRenderable.made[start:]]


@pytest.fixture
def forty_pictures(tmp_path: Path) -> Path:
    """40 small real Images: far more 5-line rows than fit on screen."""
    for index in range(40):
        path = tmp_path / f"img_{index:02}.png"
        Image.new("RGB", (40, 20), "orange").save(path)
    return tmp_path


def test_name_and_size_show_while_thumbnails_load(
    pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    slow_thumbs.hold_all()

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: len(table_rows(app)) == 4)

        assert table_rows(app) == [
            ("a.png", format_size(pictures / "a.png")),
            ("b.jpg", format_size(pictures / "b.jpg")),
            ("c.gif", format_size(pictures / "c.gif")),
            ("corrupt.jpg", "20 B"),
        ]
        for name, _size in table_rows(app):
            assert thumbnail_state(app, name) is ThumbnailState.LOADING, name

        slow_thumbs.release_all()
        await wait_for_thumbnails(app, pilot)
        assert thumbnail_state(app, "a.png") is ThumbnailState.DRAWN

    run_app(pictures, check, wait=False)


def test_rows_off_screen_are_not_built_at_launch(
    forty_pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(
            pilot,
            lambda: thumbnail_state(app, "img_00.png") is ThumbnailState.DRAWN,
        )
        await pilot.pause(0.3)  # give any eager loading time to show itself

        last_ten = {forty_pictures.resolve() / f"img_{i:02}.png" for i in range(30, 40)}
        assert not last_ten & set(slow_thumbs.started)
        assert thumbnail_state(app, "img_39.png") is ThumbnailState.LOADING

    run_app(forty_pictures, check)


def test_scrolling_to_the_end_builds_the_newly_shown_rows(
    forty_pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        table = image_table(app)
        table.focus()
        await pilot.pause()

        await pilot.press("end")
        await wait_until(
            pilot,
            lambda: thumbnail_state(app, "img_39.png") is ThumbnailState.DRAWN,
        )

        assert len(set(slow_thumbs.started)) < 40  # the middle was skipped

    run_app(forty_pictures, check)


@pytest.fixture
def same_name_in_a_and_b(tmp_path: Path) -> Path:
    """Folders "a" and "b" each hold a different picture called photo.jpg."""
    for folder, color in [("a", "red"), ("b", "blue")]:
        (tmp_path / folder).mkdir()
        make_picture(tmp_path / folder, "photo.jpg", color)
        make_picture(tmp_path / folder, f"only_in_{folder}.png", color)
    return tmp_path


def test_selecting_b_while_a_thumbnail_loads_never_draws_a_into_b(
    same_name_in_a_and_b: Path, slow_thumbs: SlowThumbnails
) -> None:
    a_photo = same_name_in_a_and_b / "a" / "photo.jpg"
    b_photo = same_name_in_a_and_b / "b" / "photo.jpg"
    slow_thumbs.hold(a_photo)
    RecordingRenderable.made = []

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a")
        await wait_until(pilot, lambda: a_photo.resolve() in slow_thumbs.started)

        switched_at = len(RecordingRenderable.made)
        await select_folder(app, pilot, "b")
        await wait_until(
            pilot,
            lambda: thumbnail_state(app, "photo.jpg") is ThumbnailState.DRAWN,
        )

        slow_thumbs.release(a_photo)  # A's build now finishes, too late
        await wait_until(pilot, lambda: slow_thumbs.finished(a_photo))
        await pilot.pause(0.2)

        after_switch = drawn_sources(switched_at)
        assert a_photo.resolve() not in after_switch
        assert b_photo.resolve() in after_switch
        assert thumbnail_state(app, "photo.jpg") is ThumbnailState.DRAWN

    run_app(same_name_in_a_and_b, check, renderable=RecordingRenderable)


def test_refresh_while_thumbnails_load_ends_drawn(
    pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    slow_thumbs.hold(pictures / "a.png")

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        a_png = (pictures / "a.png").resolve()
        await wait_until(pilot, lambda: a_png in slow_thumbs.started)

        await press_refresh(app, pilot)
        slow_thumbs.release(pictures / "a.png")
        await wait_for_thumbnails(app, pilot)

        for name in ["a.png", "b.jpg", "c.gif"]:
            assert thumbnail_state(app, name) is ThumbnailState.DRAWN, name
        assert thumbnail_state(app, "corrupt.jpg") is ThumbnailState.PLACEHOLDER

    run_app(pictures, check, wait=False)


def test_cursor_moves_while_thumbnails_load(
    pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    slow_thumbs.hold_all()

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_until(pilot, lambda: len(table_rows(app)) == 4)
        table = image_table(app)
        table.focus()
        await pilot.pause()

        await pilot.press("down")

        assert table.cursor_row == 1
        assert thumbnail_state(app, "a.png") is ThumbnailState.LOADING
        slow_thumbs.release_all()

    run_app(pictures, check, wait=False)


def test_selecting_a_folder_works_while_thumbnails_load(
    same_name_in_a_and_b: Path, slow_thumbs: SlowThumbnails
) -> None:
    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a")
        slow_thumbs.hold_all()  # from here on, every build waits

        await select_folder(app, pilot, "b")

        assert [name for name, _size in table_rows(app)] == [
            "only_in_b.png",
            "photo.jpg",
        ]
        assert thumbnail_state(app, "photo.jpg") is ThumbnailState.LOADING
        slow_thumbs.release_all()

    run_app(same_name_in_a_and_b, check)


# --- Spec 003, issue 04: session cache ---


def builds_of(thumbs: SlowThumbnails, path: Path) -> int:
    return thumbs.started.count(path.resolve())


def test_going_back_to_a_folder_draws_from_the_cache_without_building(
    same_name_in_a_and_b: Path, slow_thumbs: SlowThumbnails
) -> None:
    folder_a = (same_name_in_a_and_b / "a").resolve()

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await select_folder(app, pilot, "a")
        await wait_for_thumbnails(app, pilot)
        await select_folder(app, pilot, "b")
        await wait_for_thumbnails(app, pilot)

        # From here on no build can finish: only the cache can draw a row.
        slow_thumbs.hold_all()
        back_at = len(slow_thumbs.started)
        await select_folder(app, pilot, "a")
        await pilot.pause(0.2)

        for name in ["photo.jpg", "only_in_a.png"]:
            assert thumbnail_state(app, name) is ThumbnailState.DRAWN, name
        rebuilt = [p for p in slow_thumbs.started[back_at:] if p.parent == folder_a]
        assert rebuilt == []

    run_app(same_name_in_a_and_b, check)


def test_refresh_after_a_file_is_replaced_rebuilds_only_its_thumbnail(
    pictures: Path, slow_thumbs: SlowThumbnails
) -> None:
    a_png = pictures / "a.png"

    async def check(app: TepiakCliApp, pilot: Pilot) -> None:
        await wait_for_thumbnails(app, pilot)
        assert builds_of(slow_thumbs, a_png) == 1

        modified_ns = a_png.stat().st_mtime_ns
        Image.new("RGB", (300, 300), "purple").save(a_png)  # new content and size
        later = modified_ns + 10_000_000_000
        os.utime(a_png, ns=(later, later))

        await press_refresh(app, pilot)
        await wait_for_thumbnails(app, pilot)

        assert builds_of(slow_thumbs, a_png) == 2
        assert thumbnail_state(app, "a.png") is ThumbnailState.DRAWN
        # Unchanged files come from the cache, "can't draw" results included.
        for name in ["b.jpg", "c.gif", "corrupt.jpg"]:
            assert builds_of(slow_thumbs, pictures / name) == 1, name
        assert thumbnail_state(app, "corrupt.jpg") is ThumbnailState.PLACEHOLDER

    run_app(pictures, check)
