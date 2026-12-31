# Glossary

**Image**: A non-hidden file whose extension is on tepiak's fixed list of image formats: jpg, jpeg, png, gif, webp, heic, avif, tif, tiff, bmp, matched ignoring case. The file's contents are not checked. A symlink to such a file counts as an Image. tepiak browses Images only; audio and video files are not Images and are ignored.
_Avoid_: media file, photo, picture

**Folder**: A directory on disk, shown in the Folder Tree. Hidden directories (name starts with `.`) are not shown. A symlink to a directory is a Folder.
_Avoid_: directory, path (in user-facing language)

**Folder Tree**: The left pane, which shows Folders under the start Folder so the user can move between them.

**Current Folder**: The Folder the user last selected (Enter or click) in the Folder Tree. Moving the cursor onto a Folder without selecting it does not change the Current Folder. Until the user selects a Folder, the Current Folder is the start Folder.

**Image List**: The Images directly inside the Current Folder, not those in its subfolders. Each entry shows the Image's name and size, sorted by name with case ignored.

**Thumbnail**: A small picture of an Image's contents, shown at the start of its row in the Image List. An Image whose contents can't be drawn still has a row, with a placeholder where the Thumbnail would be.
_Avoid_: preview (reserved for showing one Image large), icon
