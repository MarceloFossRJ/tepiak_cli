# 02: Image List pane showing the start Folder

Status: ready-for-agent
Blocked by: 01
Spec: `../spec.md` (D4, D8, D9, D12, D13)

## What

Replace the `Placeholder` in `TepiakCliApp.compose` with an Image List widget under `src/tepiak_cli/ui_components/`:

- It can take focus and has a row cursor; columns are **Name** and **Size** (readable units from 01).
- Border title: `Images (<count>) — <folder>`, with the home folder written as `~`.
- Empty Folder → `No images in this folder`. Unreadable Folder → `Cannot read this folder`. No dialogs.
- At launch it shows the start Folder (the same Folder the Folder Tree starts from).
- To make testing possible, the start Folder can be passed into the app/`FileBrowser` (it still defaults to the home folder; no command-line option).

Loading can run in the foreground for now; 04 moves it to the background.

## Acceptance criteria

- [ ] Pilot test: at launch, with a `tmp_path` start Folder, the Image List shows the expected Images in order, with the right border title
- [ ] Pilot tests: empty and unreadable start Folders show their messages
- [ ] Pilot test: Tab moves focus between the Folder Tree and the Image List; arrow keys move the row cursor
- [ ] Styles go in `tepiak.tcss` and match the Folder Tree's bordered look
- [ ] `ruff` and `pytest` pass

## Comments
