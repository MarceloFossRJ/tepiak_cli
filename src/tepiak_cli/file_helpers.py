import logging
import mimetypes
import os
from pathlib import Path

from send2trash import send2trash

logger = logging.getLogger(__name__)

mimetypes.init()


# simple detection if it a file is a image one
def is_image_file(file_name: str) -> bool:
    if os.path.isfile(file_name):
        _file, file_extension = os.path.splitext(file_name)
        ext = [
            ".jpg",
            ".jpeg",
            ".bmp",
            ".png",
            ".gif",
            ".heic",
            ".tif",
            ".tiff",
            ".webp",
            ".avif",
        ]
        if file_extension == "" or Path(file_name).stem[0] == ".":
            return False
        return file_extension.lower() in ext
    else:
        return False


# Get current dir
def get_home_path(folder: str | None = None):
    if folder == "" or folder is None:
        folder = Path.home()

    folder = Path(folder)
    if folder.is_dir():
        return folder
    else:
        raise NotADirectoryError(f"{folder} is not a directory")


# Generate a flie list object with a hash as unique id
def list_images(folder: str | None = None) -> list[ImageFile]:
    try:
        basepath = get_home_path(folder)
        images = [
            ImageFile(item.name, basepath)
            for item in basepath.iterdir()
            if item.is_file() and is_image_file(item)
        ]
    except OSError:
        raise UnreadableFolderError(f"Can't read {folder}")
    return sorted(images, key=lambda image: image.name.casefold())


def format_file_size(size_bytes: int) -> str:
    units = [("B", 1), ("KB", 1024), ("MB", 1024**2), ("GB", 1024**3), ("TB", 1024**4)]
    for unit in reversed(units):
        if size_bytes >= unit[1]:
            magnitude = unit[0]
            if magnitude == "B":
                return f"{size_bytes} B"
            else:
                divider = unit[1]
                filesize = (size_bytes) / divider
                return f"{filesize:.1f} {magnitude}"
    return f"{size_bytes} B"


def file_size_magnitude(file: Path) -> (int, str):
    file_size_bytes = file.stat().st_size
    units = [("B", 1), ("KB", 1024), ("MB", 1024**2), ("GB", 1024**3), ("TB", 1024**4)]
    for unit in reversed(units):
        if file_size_bytes >= unit[1]:
            magnitude = unit[0]
            divider = unit[1]
            filesize = (file_size_bytes) / divider
            return filesize, magnitude
    return file_size_bytes


def send_to_trash_files(files: list[Path]) -> list[Path]:
    """Move image files to the Trash; return the ones that were not trashed."""
    not_trashed = []
    for file in files:
        if not file.is_file() or not is_image_file(file):
            not_trashed.append(file)
            continue
        try:
            send2trash(file)
        except OSError:
            logger.exception("Could not move %s to Trash", file)
            not_trashed.append(file)
    return not_trashed


# get file metadata
def get_file_metadata(file: Path) -> dict[str, int]:
    file_metadata = {}
    stat = file.stat()
    file_metadata["size_bytes"] = stat.st_size
    file_metadata["modified_ns"] = stat.st_mtime_ns
    return file_metadata


class ImageFile:
    def __init__(self, file_name: str, folder: Path):
        self.name = file_name
        self.folder = folder
        self.file_with_path = Path(os.path.join(folder, file_name))
        file_metadata = get_file_metadata(self.file_with_path)
        self.size_bytes = file_metadata["size_bytes"]
        self.modified_ns = file_metadata["modified_ns"]


class UnreadableFolderError(OSError):
    """The Folder is missing, not a directory, or can't be read."""


if __name__ == "__main__":
    pass
