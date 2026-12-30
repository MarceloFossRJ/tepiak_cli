# 03: Selecting a Folder updates the Image List

Status: ready-for-human
Blocked by: 02
Spec: `../spec.md` (D3, D6, D7, D11, D12)

## What

- When a Folder is **selected** in the Folder Tree (Enter or click, Textual's directory-selected event), it becomes the Current Folder and the Image List reloads for it. Highlighting a Folder does nothing.
- Selecting the Current Folder again reloads it.
- `FoldersOnlyTree.filter_paths` also hides directories whose name starts with `.`. Symlinked directories stay visible.

## Acceptance criteria

- [ ] Pilot test: selecting a subfolder shows its Images and updates the border title
- [ ] Pilot test: moving the tree cursor onto a Folder without selecting leaves the Image List unchanged
- [ ] Pilot test or unit test: hidden directories are filtered out of the tree; a symlinked directory is kept
- [ ] `ruff` and `pytest` pass

## Comments
