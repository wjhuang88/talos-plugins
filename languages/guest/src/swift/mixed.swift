import Foundation

enum Choice {
    case value(code: Int)
}

protocol Item {
    var name: String { get }
    func result(_ flag: Bool) -> Choice
}

@MainActor class Example: Item {
    var name = "雪"
    func result(_ flag: Bool) -> Choice {
        print(self.name)
        return .value(code: flag ? Int.max : 1)
    }
}

Example().result(true)
