# macOS App — Building and Running

The Swift source files are in `clients/macOS/`. You'll create an Xcode project that points at them.

## Create the Xcode Project

1. Open Xcode → **File → New → Project**
2. Choose **macOS → App**
3. Set:
   - Product Name: `Mayo`
   - Interface: **SwiftUI**
   - Language: **Swift**
   - Uncheck "Include Tests"
4. Save the project inside `clients/macOS/` (Xcode will create a `Mayo/` subfolder there for the generated files)

## Configure the Target

**Deployment target:** In the project navigator, click the target → General → set "Minimum Deployments" to **macOS 13.0** (required for `MenuBarExtra`)

**Hide dock icon:** Target → Info tab → add a row:
- Key: `Application is agent (UIElement)`
- Type: Boolean
- Value: YES

## Add the Source Files

Xcode generates a `ContentView.swift` — delete it. Then drag these five files from `clients/macOS/` into the Xcode project navigator:

- `MayoApp.swift`
- `CallRecord.swift`
- `NCIDClient.swift`
- `ContentView.swift`
- `SettingsView.swift`

When prompted, make sure "Copy items if needed" is **unchecked** so Xcode references the files in place rather than duplicating them.

## Build & Run

- Hit **⌘R** — the app will appear in your menu bar with no dock icon
- To stop it, use the Quit option in the app menu or stop it in Xcode
- `print()` output appears in Xcode's console pane
- Mayo connects to the Mayo Server on launch and retries every 5 seconds on failure, so the UI can be tested without the Pi present
