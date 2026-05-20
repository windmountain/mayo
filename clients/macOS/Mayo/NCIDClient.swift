import Combine
import Foundation
import Network

class NCIDClient: ObservableObject {
    @Published var recentCalls: [CallRecord] = []
    @Published var isConnected = false
    @Published var menuBarIcon = "phone.fill"

    private var connection: NWConnection?
    private var buffer = ""
    private var reconnectWork: DispatchWorkItem?
    private var generation = 0
    private var callIconWork: DispatchWorkItem?

    init() {
        connect()
    }

    func connect() {
        reconnectWork?.cancel()
        connection?.cancel()
        generation += 1
        let gen = generation
        isConnected = false
        buffer = ""

        let host = UserDefaults.standard.string(forKey: "ncidHost") ?? "mayo.local"
        let portStr = UserDefaults.standard.string(forKey: "ncidPort") ?? "3333"
        guard let portNum = UInt16(portStr) else { return }

        let conn = NWConnection(
            to: .hostPort(
                host: NWEndpoint.Host(host),
                port: NWEndpoint.Port(rawValue: portNum)!
            ),
            using: .tcp
        )
        connection = conn

        conn.stateUpdateHandler = { [weak self] state in
            DispatchQueue.main.async {
                guard let self, self.generation == gen else { return }
                switch state {
                case .ready:
                    self.isConnected = true
                    self.receive(gen: gen)
                case .failed:
                    self.isConnected = false
                    self.scheduleReconnect()
                default:
                    break
                }
            }
        }
        conn.start(queue: .global(qos: .background))
    }

    private func receive(gen: Int) {
        connection?.receive(minimumIncompleteLength: 1, maximumLength: 4096) { [weak self] data, _, isComplete, error in
            guard let self else { return }
            if let data, let str = String(data: data, encoding: .utf8) {
                DispatchQueue.main.async {
                    guard self.generation == gen else { return }
                    self.buffer += str
                    self.processBuffer()
                }
            }
            if error == nil && !isComplete {
                self.receive(gen: gen)
            } else {
                DispatchQueue.main.async {
                    guard self.generation == gen else { return }
                    self.isConnected = false
                    self.scheduleReconnect()
                }
            }
        }
    }

    private func processBuffer() {
        var lines = buffer.components(separatedBy: "\n")
        buffer = lines.removeLast()
        for line in lines {
            handleLine(line.trimmingCharacters(in: .whitespacesAndNewlines))
        }
    }

    private func handleLine(_ line: String) {
        guard line.hasPrefix("CID:") else { return }
        guard let record = parseRecord(line) else { return }
        recentCalls.insert(record, at: 0)
        if recentCalls.count > 4 {
            recentCalls = Array(recentCalls.prefix(4))
        }
        if line.hasPrefix("CID:") {
            startCallAnimation()
        }
    }

    func stopCallAnimation() {
        callIconWork?.cancel()
        callIconWork = nil
        menuBarIcon = "phone.fill"
    }

    private func startCallAnimation() {
        stopCallAnimation()
        menuBarIcon = "phone.arrow.down.left.fill"
        let work = DispatchWorkItem { [weak self] in self?.stopCallAnimation() }
        callIconWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 5, execute: work)
    }

    private func parseRecord(_ line: String) -> CallRecord? {
        var fields: [String: String] = [:]
        let parts = line.components(separatedBy: "*")
        var i = 1
        while i + 1 < parts.count {
            fields[parts[i]] = parts[i + 1]
            i += 2
        }
        guard let dateStr = fields["DATE"],
              let timeStr = fields["TIME"],
              let number = fields["NMBR"],
              !number.isEmpty else { return nil }

        let formatter = DateFormatter()
        formatter.dateFormat = "MMddyyyyHHmm"
        let date = formatter.date(from: dateStr + timeStr) ?? Date()
        return CallRecord(date: date, number: number, name: fields["NAME"] ?? "")
    }

    private func scheduleReconnect() {
        let work = DispatchWorkItem { [weak self] in self?.connect() }
        reconnectWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + 5, execute: work)
    }
}
