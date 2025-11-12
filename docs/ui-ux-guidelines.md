# UI/UX Guidelines: Smart Phone Group Control (Android-first)

Last updated: 2025-11-11
Owner: 001-device-control-desktop

## Design Principles

- Consistency (NON-NEGOTIABLE): Follow uniform patterns for layout, navigation, and interaction.
- Clarity: Prioritize readability and unambiguous status/feedback at all times.
- Feedback and Recoverability: Every user action provides immediate visual feedback and a clear way to undo/cancel when safe.
- Accessibility: Meet WCAG 2.1 AA. Keyboard-first operation is fully supported.
- Performance: Maintain <500ms screen update latency; UI stays responsive under 20+ devices.
- Safety: Destructive actions require confirmation and are undoable if possible.

## Information Architecture (IA)

Main Window Regions (REVISED per new layout):
- Top Bar / Menu Bar: App title, global actions (Scan, Connect USB/WiFi, Start/Stop All), menus (Devices, Scripts, View, Help, Settings).
- Left Panel: Device Manager (Available/Connected), Filters (platform, status, tags), Groups list.
- Center: Device Wall (grid of device tiles, virtualized for performance) — DISPLAY ONLY (no inline controls).
- Bottom Log Panel: Persistent execution & system logs (similar to VSCode panel) with tabs: Output | Script Runs | Errors | Performance; resizable drag handle; can toggle visibility.
- Floating / Modal Dialogs: Script Manager Dialog, Device Actions Dialog, Group Editor Dialog, Settings Dialog.
- Bottom Status Bar: Connection state, CPU/Mem, FPS, ADB status, network status, in-app notifications.

Navigation:
- Primary via panels and tabs (Device Manager, Scripts, Logs).
- Secondary via context menus and right-side action drawers.

## Key Views & Layouts

### 1) Device Wall (Grid)
- Virtualized grid; adaptive columns based on window width and user setting.
- Device Tile minimum size: 240x135 (16:9) or match device aspect.
- Zoom controls: 50%-200%; snap to fit rows/columns.
- Selection model: single-click select, Shift for range, Cmd/Ctrl for multi-select.
- Batch selection enables actions via Device Actions Dialog (no inline toolbar).

Tile Anatomy (REVISED):
- Header: Device name, platform icon, group badge (no overflow menu).
- Body: Live screen preview (low-latency stream); NO hover action controls.
- Footer: Status chips (Connected/Connecting/Error), FPS, latency, battery, WiFi strength.

States:
- Loading (skeleton), Connected, Connecting, Disconnected, Error (retry affordance via dialog).

### 2) Device Manager (Left Panel)
- Tabs: Available | Connected | Groups.
- Search + filters (platform, status, tags).
- Actions per row: Connect/Disconnect, Add to Group, Rename, Details.

### 3) Group Editor
- Create/Edit groups, color selection, drag-and-drop devices.
- Batch command execution entrypoint.

### 4) Script Manager Dialog (Modal)
- Invocation: Menu Scripts > Open Script Manager or shortcut (Cmd/Ctrl+Shift+S).
- Modes: Create | Edit | Record | Run.
- Layout (Tabbed or vertical sections): Script List | Builder (tap/swipe/type/wait/assert) | Variables | Preview | Console | Validation.
- Validation: real-time schema check for JSON-based scripts.
- Execution controls: Run on Selected Devices / Run on Group / Dry Run / Stop; progress bar with per-device sub-progress.

### 5) Bottom Log Panel
- Tabs: Output | Script Runs | Errors | Performance.
- Filters per tab (device, script, time range, severity where applicable).
- Details: expandable entries with screenshots and timings in Script Runs & Errors.
- Performance tab: FPS, latency charts, memory usage summary.
- Export: CSV/JSON; context menu on entries.
- Toggle: View > Toggle Log Panel; persists height across sessions.

## Interaction Patterns (REVISED)

- Command Execution: Initiated via Device Actions Dialog (Selected Devices / Group / All). Dialog shows ETA, progress per device, cancel button.
- Device Actions Dialog: Provides controls (tap, swipe, screenshot, record start/stop, script run) after selection. Multi-select aggregated.
- Drag and Drop: Devices ↔ Groups; reorder tiles (visual ordering only); reorder script steps inside Script Manager Dialog.
- Context Menus: Reduced usage; primary actions centralized in dialogs. Minimal right-click (e.g., copy device ID, open logs filtered).
- Keyboard Shortcuts:
  - Global: Cmd/Ctrl+F (search), Cmd/Ctrl+P (Command Palette), Cmd/Ctrl+, (Settings)
  - Device Wall: +/- (zoom), G (create group), Enter (open Device Actions Dialog), Space (toggle live/pause)
  - Scripts (when dialog focused): R (run), S (save), Esc (close dialog), Shift+R (record), Cmd/Ctrl+Shift+S (open Script Manager Dialog)
- Error Handling: Inline messages inside dialogs or log panel; quick "View in Logs" button.

## Visual Design

Design Tokens (examples):
- Color
  - --color-bg: #0B0B0C (dark) / #FFFFFF (light)
  - --color-fg: #EDEFF2 (dark) / #1B1F23 (light)
  - --color-accent: #2D7FF9
  - Status: success #16A34A, warning #D97706, error #DC2626, info #2563EB
- Typography
  - Font family: System default (San Francisco/Segoe UI)
  - Sizes: 12, 14, 16, 20, 24
  - Weight: 400/600/700
- Spacing Scale: 4, 8, 12, 16, 24, 32
- Radius: 4, 8
- Elevation: 0, 1, 2, 4 (shadow levels)

Themes:
- Light/Dark; follow system by default; user override in Settings.
- High-contrast mode supported.

Icons:
- Use a consistent icon set (Feather/Material). Avoid visual noise; favor labels where ambiguous.

## Accessibility (WCAG 2.1 AA)

- Contrast: ≥4.5:1 for text, ≥3:1 for large text/icons.
- Focus: Visible focus ring; Tab order matches visual order.
- Labels: Descriptive accessible names for all controls; tooltips for icons.
- Keyboard: All actions reachable via keyboard; shortcuts discoverable.
- Live Regions: Announce dynamic updates (e.g., connection changes, errors).
- Screen Reader: Provide alt text for screens where applicable; label tile metrics.

## Performance & Responsiveness

- Frame Budget: <16ms per tick for smooth interactions (UI thread). Use QThread for streams.
- Streaming: Adaptive FPS/quality based on device count and CPU; pause offscreen tiles.
- Virtualization: Only render visible tiles; lazy-load thumbnails.
- Caching: LRU for frames; limit memory per tile; recycle buffers.
- Batch Ops: Debounce UI refresh during bulk updates.

## Internationalization (i18n)

- Resource files for all user-facing strings; avoid string concatenation.
- Date/time and numbers localized; avoid hard-coded formats.
- Plan for Chinese/English first; expandable to more.

## Validation & UX Quality Gates

- Navigation discoverable in <30s for new users.
- Primary actions reachable with ≤2 clicks from main view.
- Empty States: Helpful guidance and CTA on first run and empty lists.
- Error States: Recovery steps provided; log link within 1 click.
- Loading: Use skeletons/spinners, never block entire window for >1s.

## UI Components → Source Mapping (UPDATED)

- src/ui/main_window.py: Main frame, layout regions, menu/toolbar/status bar, integrates bottom log panel.
- src/ui/device_wall.py: Grid, virtualization, layout logic (display-only tiles).
- src/ui/widgets/device_screen.py: Tile (presentation only) + status chips.
- src/ui/device_manager.py: Device lists, filters, connect/disconnect.
- src/ui/group_editor_dialog.py: Group CRUD and drag-and-drop (modal).
- src/ui/device_actions_dialog.py: Device interaction & batch operation controls.
- src/ui/script_manager_dialog.py: Script creation/edit/record/run.
- src/ui/log_panel.py: Bottom log panel tabs & filtering.
- src/ui/theme.py: Design tokens, theme switching, high-contrast.
- src/ui/widgets/: Reusable components (badges, chips, dialogs, toasts).

## Android-first Specifics

- Show ADB status indicator (in status bar) and quick fix menu (restart server, authorize device) accessible via Device Actions Dialog and status bar icon.
- Provide USB/WiFi connection toggles with hints in Device Manager.
- Offer template scripts for common Android actions in Script Manager Dialog.

## Future: iOS/HarmonyOS (Roadmap)

- iOS connection flows and signing prompts (macOS only); different automation APIs.
- HarmonyOS discovery/automation differences; adapt scripts via abstraction layer.

## UI Test Heuristics (pytest-qt)

- Visibility: Widgets visible/hidden as expected on state change.
- Interactions: Clicks, key presses trigger correct signals/slots.
- Performance: Grid scroll smoothness; no frame drops under 12 FPS for 20 devices.
- Accessibility: Tab order, focus ring, ARIA names where applicable.

## Metrics & Telemetry (privacy-first)

- Optional opt-in to collect anonymized performance metrics (FPS, latency, errors).
- Never collect PII or device content; document opt-out clearly.

