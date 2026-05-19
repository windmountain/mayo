import SwiftUI

struct SettingsView: View {
    @AppStorage("ncidHost") private var host = "raspberrypi.local"
    @AppStorage("ncidPort") private var port = "3333"
    @EnvironmentObject var client: NCIDClient

    var body: some View {
        Form {
            Section("NCID Server") {
                TextField("Host", text: $host)
                TextField("Port", text: $port)
            }
            Button("Reconnect") {
                client.connect()
            }
        }
        .formStyle(.grouped)
        .frame(width: 320)
        .padding(.bottom)
    }
}
