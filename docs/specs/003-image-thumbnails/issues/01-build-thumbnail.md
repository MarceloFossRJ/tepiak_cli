# 01: Building a Thumbnail from an Image file

Status: ready-for-human
Blocked by: none
Spec: `../spec.md` (D2, D3, D4, D5, D13)

## What

Add `textual-image[textual]` and `pillow-heif` as dependencies. Add a function, in a new module under `src/tepiak_cli/`, that takes an Image's path and returns either a small Pillow image ready to draw, or a clear "can't draw" result:

- Register the `pillow-heif` opener so HEIC decodes. Confirm AVIF decodes with the installed Pillow.
- Use the first frame only; apply the EXIF orientation.
- Shrink it to fit the 10 × 5 cell box, keeping proportions (a small fixed pixel size is enough; textual-image does the final fit to cells).
- A corrupt file or a file with the wrong content gives "can't draw". No exception gets out.

No UI changes in this issue. `make_thumbnail` on branch `prototype/thumbnails` is a starting point.

## Acceptance criteria

Claude writes these tests first (`tests/test_thumbnails.py`). The human writes the code to make them pass.

- [ ] Each format (jpg, jpeg, png, gif, webp, heic, avif, tif, tiff, bmp) gives a Thumbnail no bigger than the box, with proportions kept
- [ ] An Image with EXIF orientation 6 comes out rotated
- [ ] An animated GIF gives its first frame
- [ ] `corrupt.jpg` (random bytes) and a PNG renamed `.jpg` with broken contents give "can't draw"
- [ ] `ruff` and `pytest` pass

## Comments
