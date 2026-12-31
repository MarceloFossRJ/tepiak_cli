"""Unit tests for issue 01: building a Thumbnail from an Image file.

Covers docs/specs/003-image-thumbnails/issues/01-build-thumbnail.md.
Test images are generated in tmp_path; nothing is mocked.
"""

from pathlib import Path

import pillow_heif
import pytest
from PIL import Image

from tepiak_cli.thumbnails import THUMBNAIL_MAX_SIZE, build_thumbnail

# extension -> Pillow format name used to write the test file
FORMATS = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
    "gif": "GIF",
    "webp": "WEBP",
    "heic": "HEIF",
    "avif": "AVIF",
    "tif": "TIFF",
    "tiff": "TIFF",
    "bmp": "BMP",
}

ORIENTATION_TAG = 0x0112
ROTATE_90_CW = 6


def make_image(
    path: Path,
    size: tuple[int, int] = (400, 200),
    color: str = "red",
    mode: str = "RGB",
    image_format: str | None = None,
) -> Path:
    image = Image.new(mode, size, color)
    if image_format == "HEIF":
        # Written through pillow_heif directly, without registering its opener,
        # so the HEIC tests prove build_thumbnail can read HEIC on its own.
        pillow_heif.from_pillow(image).save(path)
    else:
        image.save(path, format=image_format)
    return path


def fits_box(thumb: Image.Image) -> bool:
    max_w, max_h = THUMBNAIL_MAX_SIZE
    return thumb.width <= max_w and thumb.height <= max_h


# --- Every format on the Image list gives a Thumbnail ------------------------


@pytest.mark.parametrize("extension", FORMATS)
def test_every_image_format_gives_a_thumbnail(tmp_path: Path, extension: str):
    path = make_image(
        tmp_path / f"picture.{extension}", image_format=FORMATS[extension]
    )

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert fits_box(thumb)


@pytest.mark.parametrize("extension", ["JPG", "Png", "HEIC"])
def test_upper_case_extensions_give_a_thumbnail(tmp_path: Path, extension: str):
    path = make_image(
        tmp_path / f"PHOTO.{extension}", image_format=FORMATS[extension.lower()]
    )

    assert build_thumbnail(path) is not None


def test_thumbnail_is_rgb_for_images_with_alpha(tmp_path: Path):
    """checks that a picture with transparency comes back from build_thumbnail as a plain RGB image with no transparency."""
    path = make_image(tmp_path / "logo.png", mode="RGBA", color=(0, 0, 255, 128))

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert thumb.mode == "RGB"


def test_thumbnail_is_rgb_for_palette_images(tmp_path: Path):
    path = make_image(tmp_path / "icon.gif", mode="P", color=3)

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert thumb.mode == "RGB"


# --- Size: fits the box, keeps proportions, never enlarges ---------------------


def test_wide_image_is_shrunk_to_fit_and_keeps_proportions(tmp_path: Path):
    path = make_image(tmp_path / "wide.png", size=(4000, 1000))

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert fits_box(thumb)
    assert thumb.width == THUMBNAIL_MAX_SIZE[0]  # uses the full width of the box
    assert thumb.width / thumb.height == pytest.approx(4.0, rel=0.05)


def test_tall_image_is_shrunk_to_fit_and_keeps_proportions(tmp_path: Path):
    path = make_image(tmp_path / "tall.png", size=(1000, 3000))

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert fits_box(thumb)
    assert thumb.height == THUMBNAIL_MAX_SIZE[1]  # uses the full height of the box
    assert thumb.height / thumb.width == pytest.approx(3.0, rel=0.05)


def test_image_smaller_than_the_box_is_not_enlarged(tmp_path: Path):
    path = make_image(tmp_path / "tiny.png", size=(20, 10))

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert thumb.size == (20, 10)


# --- EXIF orientation and animation -----------------------------------------


def test_exif_orientation_is_applied(tmp_path: Path):
    path = tmp_path / "phone.jpg"
    exif = Image.Exif()
    exif[ORIENTATION_TAG] = ROTATE_90_CW
    Image.new("RGB", (400, 200), "red").save(path, exif=exif)

    thumb = build_thumbnail(path)

    assert thumb is not None
    assert thumb.height > thumb.width  # stored wide, shown tall


def test_animated_gif_gives_its_first_frame(tmp_path: Path):
    path = tmp_path / "anim.gif"
    frames = [Image.new("RGB", (100, 100), c) for c in ("red", "lime", "blue")]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=100, loop=0)

    thumb = build_thumbnail(path)

    assert thumb is not None
    r, g, b = thumb.getpixel((thumb.width // 2, thumb.height // 2))
    assert r > 200 and g < 50 and b < 50  # red, opaque, first frame


# --- Files that can't be drawn give None, never an exception -----------------


def test_random_bytes_give_none(tmp_path: Path):
    path = tmp_path / "corrupt.jpg"
    path.write_bytes(b"this is not an image at all")

    assert build_thumbnail(path) is None


def test_empty_file_gives_none(tmp_path: Path):
    path = tmp_path / "empty.png"
    path.write_bytes(b"")

    assert build_thumbnail(path) is None


def test_truncated_image_with_wrong_extension_gives_none(tmp_path: Path):
    good = make_image(tmp_path / "good.png", size=(400, 400))
    broken = tmp_path / "broken.jpg"
    broken.write_bytes(good.read_bytes()[:60])  # PNG header, then cut off

    assert build_thumbnail(broken) is None


def test_missing_file_gives_none(tmp_path: Path):
    assert build_thumbnail(tmp_path / "gone.png") is None
