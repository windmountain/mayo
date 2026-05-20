import SwiftUI

struct SettingsView: View {
    @AppStorage("ncidHost") private var host = "mayo.local"
    @AppStorage("ncidPort") private var port = "3333"
    @AppStorage("setupNoteDismissed") private var setupNoteDismissed = false
    @EnvironmentObject var client: NCIDClient

    var body: some View {
        Form {
            if !setupNoteDismissed {
                Section {
                    HStack(alignment: .top, spacing: 8) {
                        Text("Setting up for the first time? Plug in the appliance, connect to the **Mayo Setup** WiFi network (password: `firsttimesetup`), and follow the instructions at **http://192.168.4.1** to connect it to your network. Then come back here and enter the host.")
                            .font(.callout)
                            .foregroundStyle(.secondary)
                        Button { setupNoteDismissed = true } label: {
                            Image(systemName: "xmark")
                                .font(.caption)
                                .foregroundStyle(.secondary)
                        }
                        .buttonStyle(.plain)
                    }
                }
            }
            Section {
                Text("If Bonjour is working on your network, the host is **mayo.local**. Otherwise, the appliance blinks its IP address on the LED. It starts with 3 seconds of rapid blinking, then a pause, then the digits: one blink per digit (ten blinks for 0), a short pause between digits, and a longer pause between octets.")
                    .font(.callout)
                    .foregroundStyle(.secondary)
            }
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
