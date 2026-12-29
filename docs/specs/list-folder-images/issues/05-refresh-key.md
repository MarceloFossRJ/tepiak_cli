# 05: `r` reloads the Image List

Status: ready-for-agent
Blocked by: 03
Spec: `../spec.md` (D11)

## What

Add an app binding `r` ("Refresh", shown in the Footer) that reloads the Image List for the Current Folder. It works whichever pane has focus. It goes through the same loading path as selecting a Folder, so once 04 lands it also runs in the background.

## Acceptance criteria

- [ ] Pilot test: after the Image List loads, add an Image to the Current Folder, press `r`, and the new Image appears and the count goes up
- [ ] Pilot test: delete an Image, press `r`, and it disappears
- [ ] `r` shows up in the Footer
- [ ] `ruff` and `pytest` pass

## Comments
