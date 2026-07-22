# Settings Feedback And Save Layout Design

## Goal

Improve the system settings page so Emby and Telegram test results appear beside their own test buttons, and changed settings are harder to forget before leaving or scrolling.

## User Experience

- Emby and Telegram test feedback appears in the corresponding card header, directly to the left of the test button.
- Successful test feedback uses the existing positive message style; failed test feedback uses the existing error color.
- Global feedback remains only for save and copy actions, not for service test actions.
- When any setting value differs from the last loaded or saved version, a sticky save bar appears at the bottom of the settings page.
- Saving settings updates the baseline values and hides the sticky save bar.

## Implementation Notes

- Keep changes scoped to `frontend/src/views/Settings.vue` and `frontend/src/styles.css`.
- Track a snapshot of saved settings in the component and compute dirty state from current editable values.
- Use per-service test result state keyed by `emby` and `telegram`.
- Preserve the existing top save button while adding the sticky bottom save action.
