import Foundation
import JavaScriptCore

// These raw values are stable operation IDs. Localized UI strings belong in the app.
enum Tool: String, CaseIterable, Identifiable {
    case organize = "order"
    case merge, split, rotate, images, png
    case jpeg = "jpg"
    case text, ocr, compress, watermark

    var id: String { rawValue }
    var raster: Bool { self == .png || self == .jpeg }
}

struct Workflow: Decodable {
    enum Action: String, Decodable {
        case compose, split, raster, text, ocr, compress, stamp
    }

    struct Page: Decodable {
        let source: Int
        let index: Int
        let rotation: Int
        let name: String
        let placement: Placement?
    }

    struct Placement: Decodable { let x, y, size: CGFloat }
    let watermark: WatermarkStyle?
    let version: Int
    let pages: [Page]
    let action: Action
    let dpi: Int
    let quality: Double
    let format: String
    let filename: String
    let archive: Bool

    private struct Reply: Decodable {
        let result: Workflow?
        let error: String?
    }

    private static let script = Bundle.main.url(forResource: "PaperworkCore", withExtension: "js")
        .flatMap { try? String(contentsOf: $0, encoding: .utf8) }

    static func plan(_ request: [String: Any]) throws -> Workflow {
        let failure = DocumentIssue("Couldn’t load the document workflow.")
        guard let script, let context = JSContext() else { throw failure }
        // A context is local to this operation, never shared across worker threads.
        context.evaluateScript(script)
        let input = try JSONSerialization.data(withJSONObject: request)
        guard context.exception == nil,
              let core = context.objectForKeyedSubscript("PaperworkCore"),
              let output = core.invokeMethod("planJSON", withArguments: [String(decoding: input, as: UTF8.self)]),
              context.exception == nil, let json = output.toString() else { throw failure }
        let reply = try JSONDecoder().decode(Reply.self, from: Data(json.utf8))
        guard let result = reply.result, result.version == 1 else {
            throw DocumentIssue(reply.error ?? failure.message)
        }
        return result
    }
}
