# Debug log (newest on top)

## 16.12.2026 · Kartal · Player cannot move after New Game from the main menu
- **When I:** chose New Game -> Operator in the main menu (PIE) and Ch1 loaded.
- **I expected:** the player to move and jump with the keyboard and mouse.
- **But:** the player stood still; a SpaceBar key sent to the viewport did nothing (z stayed 1290.15, velocity 0).
- **Output Log:** nothing (no warning or error).
- **My prompt:** build the main menu, title screens and menus professionally, on the game's theme.
- **The fix:** `FInputModeUIOnly` (set by the menu controller) turns on IgnoreInput and NoCapture on the game viewport, and those stay after the level changes because the gameplay controller never sets an input mode. `AAegisMenuPlayerController::EndPlay` now sets `FInputModeGameOnly` and hides the cursor.
- **Did it work?** Yes: after the rebuild the same SpaceBar key made the player jump (z 1290 -> 1387, velocity 267).

## 16.12.2026 · Kartal · Editor MCP dead after a restart (port 8000 taken)
- **When I:** killed the editor (SIGTERM) while PIE was running, built, and started it again.
- **I expected:** the new editor to answer MCP calls at 127.0.0.1:8000.
- **But:** every MCP call hung (no answer, no error); the editor itself was fine.
- **Output Log:** old editor crash in `UAssetEditorSubsystem::FindEditorsForAssetAndSubObjects` <- `UEditorEngine::EndPlayMap` during shutdown; `lsof -iTCP:8000` showed `CrashReportClient` (of the old editor) listening on port 8000.
- **My prompt:** "test et sorunsuz calissin yeter".
- **The fix:** close the crash reporter (`kill <pid>`), restart the editor. Always stop PIE before closing the editor.
- **Did it work?** Yes: the new editor listened on 8000 and the PIE tests ran.

## 16.12.2026 · Kartal · Pause key handled only by polling
- **When I:** opened the pause menu with P and pressed P / Esc again.
- **I expected:** the menu to close.
- **But:** it stayed open: the menu had Slate focus, so `WasInputKeyJustPressed` on the player controller never saw the key (and Esc stops PIE in the editor).
- **The fix:** an `IInputProcessor` registered by `UAegisInGameUISubsystem` sees every key before focus routing; menus also take focus back when they lose it.
- **Did it work?** Yes: Esc and P open and close the menu in PIE, and the player can jump after Resume.
