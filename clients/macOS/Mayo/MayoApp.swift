import Combine
import SwiftUI

@main
struct MayoApp: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var appDelegate

    var body: some Scene {
        Settings { EmptyView() }
    }
}

class AppDelegate: NSObject, NSApplicationDelegate {
    private let client = NCIDClient()
    private var statusItem: NSStatusItem?
    private var popover: NSPopover?
    private var settingsWindow: NSWindow?
    private var cancellables = Set<AnyCancellable>()

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.accessory)

        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        item.button?.image = NSImage(systemSymbolName: "phone.fill", accessibilityDescription: "Mayo")
        item.button?.action = #selector(togglePopover)
        item.button?.target = self
        statusItem = item

        client.$menuBarIcon
            .receive(on: DispatchQueue.main)
            .sink { [weak self] name in
                self?.statusItem?.button?.image = NSImage(systemSymbolName: name, accessibilityDescription: "Mayo")
            }
            .store(in: &cancellables)

        let pop = NSPopover()
        pop.contentViewController = NSHostingController(
            rootView: ContentView().environmentObject(client)
        )
        pop.behavior = .transient
        popover = pop
    }

    @objc private func togglePopover() {
        guard let button = statusItem?.button else { return }
        if popover?.isShown == true {
            popover?.performClose(nil)
        } else {
            popover?.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
        }
    }

    func openSettings() {
        if settingsWindow == nil {
            let window = NSWindow(
                contentRect: NSRect(x: 0, y: 0, width: 320, height: 400),
                styleMask: [.titled, .closable],
                backing: .buffered,
                defer: false
            )
            window.title = "Settings"
            window.isReleasedWhenClosed = false
            window.contentViewController = NSHostingController(
                rootView: SettingsView().environmentObject(client)
            )
            window.center()
            settingsWindow = window
        }
        NSApp.activate(ignoringOtherApps: true)
        settingsWindow?.makeKeyAndOrderFront(nil)
    }
}
