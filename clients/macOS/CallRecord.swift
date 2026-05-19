import Foundation

struct CallRecord: Identifiable {
    let id = UUID()
    let date: Date
    let number: String
    let name: String
}
