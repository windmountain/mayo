import SwiftUI

struct ContentView: View {
    @EnvironmentObject var client: NCIDClient

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            if client.recentCalls.isEmpty {
                Text("No calls yet")
                    .foregroundColor(.secondary)
                    .padding()
                    .frame(maxWidth: .infinity, alignment: .center)
            } else {
                ForEach(Array(client.recentCalls.enumerated()), id: \.element.id) { index, call in
                    CallRow(call: call)
                    if index < client.recentCalls.count - 1 {
                        Divider().padding(.horizontal, 8)
                    }
                }
            }

            Divider()

            HStack(spacing: 6) {
                Circle()
                    .fill(client.isConnected ? Color.green : Color.red)
                    .frame(width: 6, height: 6)
                Text(client.isConnected ? "Connected" : "Disconnected")
                    .font(.caption)
                    .foregroundColor(.secondary)
                Spacer()
                Button("Settings") {
                    NSApp.activate(ignoringOtherApps: true)
                    (NSApp.delegate as? AppDelegate)?.openSettings()
                }
                .font(.caption)
                .buttonStyle(.plain)
                .foregroundColor(.secondary)
                Text("·")
                    .font(.caption)
                    .foregroundColor(Color(NSColor.tertiaryLabelColor))
                Button("Quit") { NSApplication.shared.terminate(nil) }
                    .font(.caption)
                    .buttonStyle(.plain)
                    .foregroundColor(.secondary)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 7)
        }
        .frame(width: 280)
        .onAppear {
            client.stopCallAnimation()
        }
    }
}

struct CallRow: View {
    let call: CallRecord
    @State private var isHovered = false
    @State private var copied = false

    private var timeString: String {
        let f = DateFormatter()
        f.dateFormat = Calendar.current.isDateInToday(call.date) ? "h:mm a" : "M/d h:mm a"
        return f.string(from: call.date)
    }

    var body: some View {
        Button {
            NSPasteboard.general.clearContents()
            NSPasteboard.general.setString(call.number, forType: .string)
            copied = true
            DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { copied = false }
        } label: {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text(call.name.isEmpty ? "Unknown" : call.name)
                        .font(.system(size: 13, weight: .medium))
                        .lineLimit(1)
                    Text(call.number)
                        .font(.system(size: 12))
                        .foregroundColor(.secondary)
                }
                Spacer()
                if copied {
                    Text("Copied")
                        .font(.system(size: 11))
                        .foregroundColor(.green)
                } else {
                    Text(timeString)
                        .font(.system(size: 11))
                        .foregroundColor(Color(NSColor.tertiaryLabelColor))
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 8)
            .background(isHovered ? Color.accentColor.opacity(0.12) : Color.clear)
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .onHover { isHovered = $0 }
    }
}
