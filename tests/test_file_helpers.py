"""Unit tests for issue 01: Image rule, listing and size formatting.

Covers the "Unit tests" bullets of docs/specs/list-folder-images/spec.md.
"""

import os
from pathlib import Path

import pytest

from tepiak_cli import file_helpers
from tepiak_cli.file_helpers import (
    ImageFile,
    UnreadableFolderError,
    format_file_size,
    is_image_file,
    list_images,
    send_to_trash_files,
)

ALLOWED_EXTENSIONS = [
    "jpg",
    "jpeg",
    "png",
    "gif",
    "webp",
    "heic",
    "avif",
    "tif",
    "tiff",
    "bmp",
]
REJECTED_EXTENSIONS = ["mp4", "mov", "mp3", "txt", "psd", "svg", "cr2", "ico"]


def make_file(folder: Path, name: str, size: int = 0) -> Path:
    path = folder / name
    path.write_bytes(b"x" * size)
    return path


# --- Image rule ------------------------------------------------------------


@pytest.mark.parametrize("ext", ALLOWED_EXTENSIONS)
def test_allowed_extension_is_image(tmp_path: Path, ext: str) -> None:
    assert is_image_file(make_file(tmp_path, f"photo.{ext}"))


@pytest.mark.parametrize("name", ["PHOTO.JPG", "scan.TIF", "Pic.JpEg", "x.Png"])
def test_extension_matched_ignoring_case(tmp_path: Path, name: str) -> None:
    assert is_image_file(make_file(tmp_path, name))


@pytest.mark.parametrize("ext", REJECTED_EXTENSIONS)
def test_rejected_extension_is_not_image(tmp_path: Path, ext: str) -> None:
    assert not is_image_file(make_file(tmp_path, f"file.{ext}"))


@pytest.mark.parametrize("name", ["noextension", "jpg", "photo.jpg.txt"])
def test_name_without_allowed_final_extension_is_not_image(
    tmp_path: Path, name: str
) -> None:
    assert not is_image_file(make_file(tmp_path, name))


def test_contents_are_not_checked(tmp_path: Path) -> None:
    path = tmp_path / "fake.png"
    path.write_text("definitely not a png")
    assert is_image_file(path)


def test_hidden_file_is_not_image(tmp_path: Path) -> None:
    assert not is_image_file(make_file(tmp_path, ".x.jpg"))


def test_directory_with_image_extension_is_not_image(tmp_path: Path) -> None:
    folder = tmp_path / "album.jpg"
    folder.mkdir()
    assert not is_image_file(folder)


def test_missing_file_is_not_image(tmp_path: Path) -> None:
    assert not is_image_file(tmp_path / "gone.jpg")


def test_symlink_to_image_is_image(tmp_path: Path) -> None:
    target = make_file(tmp_path, "real.png")
    link = tmp_path / "link.png"
    link.symlink_to(target)
    assert is_image_file(link)


def test_broken_symlink_is_not_image(tmp_path: Path) -> None:
    link = tmp_path / "broken.png"
    link.symlink_to(tmp_path / "nowhere.png")
    assert not is_image_file(link)


# --- Listing ---------------------------------------------------------------


def test_list_images_returns_only_images(tmp_path: Path) -> None:
    make_file(tmp_path, "a.jpg")
    make_file(tmp_path, "b.png")
    for ext in REJECTED_EXTENSIONS:
        make_file(tmp_path, f"other.{ext}")

    assert [image.name for image in list_images(tmp_path)] == ["a.jpg", "b.png"]


def test_list_images_gives_name_path_and_size(tmp_path: Path) -> None:
    path = make_file(tmp_path, "photo.jpg", size=1500)

    [image] = list_images(tmp_path)

    assert isinstance(image, ImageFile)
    assert image.name == "photo.jpg"
    assert image.file_with_path == path
    assert image.size_bytes == 1500


def test_list_images_accepts_str_folder(tmp_path: Path) -> None:
    make_file(tmp_path, "photo.jpg")
    assert [image.name for image in list_images(str(tmp_path))] == ["photo.jpg"]



def test_list_images_skips_hidden_files(tmp_path: Path) -> None:
    make_file(tmp_path, ".x.jpg")
    make_file(tmp_path, "visible.jpg")

    assert [image.name for image in list_images(tmp_path)] == ["visible.jpg"]


def test_list_images_does_not_follow_subfolders(tmp_path: Path) -> None:
    sub = tmp_path / "sub"
    sub.mkdir()
    make_file(sub, "nested.jpg")
    make_file(tmp_path, "top.jpg")

    assert [image.name for image in list_images(tmp_path)] == ["top.jpg"]


def test_list_images_includes_symlink_to_image(tmp_path: Path) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    target = make_file(elsewhere, "real.png", size=42)
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "link.png").symlink_to(target)

    [image] = list_images(folder)

    assert image.name == "link.png"
    assert image.file_with_path == folder / "link.png"
    assert image.size_bytes == 42


def test_list_images_skips_broken_symlink(tmp_path: Path) -> None:
    (tmp_path / "broken.png").symlink_to(tmp_path / "nowhere.png")
    make_file(tmp_path, "ok.png")

    assert [image.name for image in list_images(tmp_path)] == ["ok.png"]


def test_list_images_sorted_by_name_ignoring_case(tmp_path: Path) -> None:
    for name in ["b.jpg", "C.jpg", "a.jpg", "B2.jpg", "A1.jpg"]:
        make_file(tmp_path, name)

    names = [image.name for image in list_images(tmp_path)]

    assert names == ["a.jpg", "A1.jpg", "b.jpg", "B2.jpg", "C.jpg"]


def test_list_images_empty_folder(tmp_path: Path) -> None:
    assert list_images(tmp_path) == []


def test_list_images_missing_folder_raises(tmp_path: Path) -> None:
    with pytest.raises(UnreadableFolderError):
        list_images(tmp_path / "missing")


def test_list_images_on_file_raises(tmp_path: Path) -> None:
    with pytest.raises(UnreadableFolderError):
        list_images(make_file(tmp_path, "photo.jpg"))


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0, reason="needs POSIX perms, non-root"
)
def test_list_images_unreadable_folder_raises(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    make_file(locked, "photo.jpg")
    locked.chmod(0o000)
    try:
        with pytest.raises(UnreadableFolderError):
            list_images(locked)
    finally:
        locked.chmod(0o755)


# --- Size formatting -------------------------------------------------------


@pytest.mark.parametrize(
    ("size_bytes", "expected"),
    [
        (0, "0 B"),
        (512, "512 B"),
        (1023, "1023 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024**2 - 1, "1024.0 KB"),
        (1024**2, "1.0 MB"),
        (2 * 1024**2, "2.0 MB"),
        (1024**3, "1.0 GB"),
        (int(1.3 * 1024**3), "1.3 GB"),
    ],
)
def test_format_file_size(size_bytes: int, expected: str) -> None:
    assert format_file_size(size_bytes) == expected


# --- Trash -----------------------------------------------------------------


@pytest.fixture
def trashed(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    calls: list[Path] = []
    monkeypatch.setattr(
        file_helpers, "send2trash", lambda path: calls.append(Path(path))
    )
    return calls


def test_send_to_trash_trashes_images(tmp_path: Path, trashed: list[Path]) -> None:
    image = make_file(tmp_path, "photo.jpg")

    assert send_to_trash_files([image]) == []
    assert trashed == [image]


def test_send_to_trash_refuses_non_images(tmp_path: Path, trashed: list[Path]) -> None:
    image = make_file(tmp_path, "photo.jpg")
    video = make_file(tmp_path, "clip.mp4")
    hidden = make_file(tmp_path, ".x.jpg")
    folder = tmp_path / "album.png"
    folder.mkdir()
    missing = tmp_path / "gone.jpg"

    not_trashed = send_to_trash_files([image, video, hidden, folder, missing])

    assert trashed == [image]
    assert not_trashed == [video, hidden, folder, missing]


def test_send_to_trash_reports_os_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    image = make_file(tmp_path, "photo.jpg")

    def fail(path: Path) -> None:
        raise OSError("trash unavailable")

    monkeypatch.setattr(file_helpers, "send2trash", fail)

    assert send_to_trash_files([image]) == [image]

