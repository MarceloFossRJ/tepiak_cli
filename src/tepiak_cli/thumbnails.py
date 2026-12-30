import logging
from pathlib import Path

from PIL import Image as PILImage
from PIL import ImageOps
from pillow_heif import register_heif_opener

from tepiak_cli.file_helpers import is_image_file

logger = logging.getLogger(__name__)
register_heif_opener()

THUMBNAIL_MAX_SIZE: tuple[int, int] = (300, 200)


def build_thumbnail(file: Path) -> PILImage.Image | None:
    if not file.is_file():
        logger.error("Path %s is not a file", file)
        return None

    if not is_image_file(file):
        logger.error("The file %s is not an image file", file)
        return None

    try:
        with PILImage.open(file) as img:
            if getattr(img, "is_animated", False):
                img.seek(0)
            img = ImageOps.exif_transpose(img)
            if img.mode in ("P", "LA") or (
                img.mode == "P" and "transparency" in img.info
            ):
                # img = img.convert("RGBA")
                rgba = img.convert("RGBA")
                background = PILImage.new(
                    "RGB", rgba.size, (0, 0, 0)
                )  # or (255, 255, 255) for white
                background.paste(rgba, mask=rgba.getchannel("A"))
                img = background
            elif img.mode != "RGB":
                img = img.convert("RGB")
            else:
                img = img.copy()

            img.thumbnail(THUMBNAIL_MAX_SIZE, PILImage.Resampling.LANCZOS)
            return img
    except OSError as exc:
        logger.error("Failed to open image %s: %s", file, exc)
        return None


if __name__ == "__main__":
    pass
