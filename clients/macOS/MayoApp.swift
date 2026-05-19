import SwiftUI

@main
struct MayoApp: App {
    @StateObject private var client = NCIDClient()

    var body: some Scene {
        MenuBarExtra("Mayo", systemImage: "phone.fill") {
            ContentView()
                .environmentObject(client)
        }
        .menuBarExtraStyle(.window)

        Settings {
            SettingsView()
                .environmentObject(client)
        }
    }
}
