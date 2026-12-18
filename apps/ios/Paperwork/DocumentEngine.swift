import Foundation
import PDFKit
import UIKit
import Vision
import ImageIO

struct DocumentIssue: LocalizedError {
    let message: String
    init(_ message: String) { self.message = message }
    var errorDescription: String? { message }
}

// Only immutable bytes cross between the UI and worker tasks. Pages share a source.
struct Source: Identifiable {
    let id = UUID()
    let name: String
    let bytes: Data
}

struct PageItem: Identifiable {
    let id = UUID()
    let source: Source
    let index: Int
    var turns = 0

    mutating func rotate() { turns = (turns + 1) % 4 }
    var label: String { "\(source.name) · \(index + 1)" }
}

struct Export: Identifiable {
    let id = UUID()
    let folder: URL
    let files: [URL]

    func discard() { try? FileManager.default.removeItem(at: folder) }
}

enum DocumentEngine {
    static let directory = FileManager.default.temporaryDirectory.appendingPathComponent("Paperwork-Exports", isDirectory: true)

    static func pages(_ source: Source) throws -> [PageItem] {
        let pdf = try load(source)
        return (0..<pdf.pageCount).map { PageItem(source: source, index: $0) }
    }

    static func load(_ source: Source) throws -> PDFDocument {
        guard let pdf = PDFDocument(data: source.bytes) else {
            throw DocumentIssue("Couldn’t open \(source.name) as a PDF.")
        }
        guard !pdf.isEncrypted else {
            throw DocumentIssue("Unlock \(source.name) before importing it.")
        }
        guard pdf.pageCount > 0 else { throw DocumentIssue("This PDF has no pages.") }
        return pdf
    }

    static func read(_ url: URL, image: Bool) throws -> [PageItem] {
        let scoped = url.startAccessingSecurityScopedResource()
        defer { if scoped { url.stopAccessingSecurityScopedResource() } }
        var error: NSError?
        var read: Result<Data, Error>?
        NSFileCoordinator().coordinate(readingItemAt: url, options: [], error: &error) { file in
            read = Result { try Data(contentsOf: file) }
        }
        if let error { throw error }
        guard let read else { throw DocumentIssue("Download this file to your device and try again.") }
        let bytes = try read.get()
        let name = url.lastPathComponent
        return try image ? imagePages(bytes, name: name) : pages(Source(name: name, bytes: bytes))
    }

    static func imagePages(_ bytes: Data, name: String) throws -> [PageItem] {
        let options: [CFString: Any] = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: 5000
        ]
        guard let image = CGImageSourceCreateWithData(bytes as CFData, nil),
              let cg = CGImageSourceCreateThumbnailAtIndex(image, 0, options as CFDictionary) else {
            throw DocumentIssue("Couldn’t read \(name). Try a JPEG, HEIC or PNG image.")
        }
        let size = CGSize(width: CGFloat(cg.width) * 0.48, height: CGFloat(cg.height) * 0.48)
        let bounds = CGRect(origin: .zero, size: size)
        let data = UIGraphicsPDFRenderer(bounds: bounds).pdfData { context in
            context.beginPage()
            UIImage(cgImage: cg).draw(in: bounds)
        }
        return try pages(Source(name: name, bytes: data))
    }

    static func sample() throws -> [PageItem] {
        let renderer = UIGraphicsPDFRenderer(bounds: CGRect(x: 0, y: 0, width: 400, height: 520))
        let data = renderer.pdfData { context in
            let colors: [UIColor] = [.systemOrange, .systemTeal, .systemIndigo]
            for (i, title) in ["Coast", "Forest", "Desert"].enumerated() {
                context.beginPage()
                colors[i].setFill()
                context.cgContext.fill(CGRect(x: 25, y: 25, width: 350, height: 250))
                ("0\(i + 1)" as NSString).draw(at: CGPoint(x: 46, y: 120),
                    withAttributes: [.font: UIFont.boldSystemFont(ofSize: 96), .foregroundColor: UIColor.white])
                (title as NSString).draw(at: CGPoint(x: 28, y: 310),
                    withAttributes: [.font: UIFont.boldSystemFont(ofSize: 40)])
            }
        }
        return try pages(Source(name: "Atlas.pdf", bytes: data))
    }

    static func document(_ items: [PageItem]) throws -> PDFDocument {
        try prepare(items, tool: .organize, dpi: 150).document
    }

    private static func prepare(_ items: [PageItem], tool: Tool, dpi: Int, mark: Watermark? = nil) throws
        -> (document: PDFDocument, plan: Workflow) {
        var ids: [UUID: Int] = [:]
        var sources: [PDFDocument] = []
        var selection: [[String: Int]] = []
        for item in items {
            try Task.checkCancellation()
            if ids[item.source.id] == nil {
                ids[item.source.id] = sources.count
                sources.append(try load(item.source))
            }
            guard let source = ids[item.source.id] else { throw DocumentIssue("Missing input.") }
            selection.append(["source": source, "index": item.index, "turns": item.turns])
        }
        let info: [[String: Any]] = sources.map { pdf in
            ["count": pdf.pageCount, "rotations": (0..<pdf.pageCount).map { pdf.page(at: $0)?.rotation ?? 0 }]
        }
        var request: [String: Any] = ["tool": tool.rawValue, "sources": info, "selection": selection, "dpi": dpi]
        if tool == .watermark {
            guard let mark, !mark.text.isEmpty else { throw DocumentIssue("Enter watermark text.") }
            request["watermark"] = mark.settings
            request["metrics"] = try items.map { item -> [CGFloat] in
                guard let id = ids[item.source.id], let page = sources[id].page(at: item.index) else {
                    throw DocumentIssue("Missing page.")
                }
                let size = Watermark.pageSize(page, turns: item.turns)
                return [size.width, size.height, mark.emWidth]
            }
        }
        let plan = try Workflow.plan(request)
        let result = PDFDocument()
        for step in plan.pages {
            try Task.checkCancellation()
            guard sources.indices.contains(step.source),
                  let page = sources[step.source].page(at: step.index)?.copy() as? PDFPage else {
                throw DocumentIssue("Couldn’t copy the selected page.")
            }
            page.rotation = step.rotation
            result.insert(page, at: result.pageCount)
        }
        return (result, plan)
    }

    static func render(_ page: PDFPage, dpi: Int) throws -> UIImage {
        let bounds = page.bounds(for: .cropBox)
        var size = bounds.size
        if page.rotation % 180 != 0 { size = CGSize(width: size.height, height: size.width) }
        let scale = CGFloat(dpi) / 72
        let pixels = CGSize(width: ceil(size.width * scale), height: ceil(size.height * scale))
        guard pixels.width > 0, pixels.height > 0, pixels.width * pixels.height <= 16_000_000,
              max(pixels.width, pixels.height) <= 8192 else {
            throw DocumentIssue("This page is too large to render safely. Try a lower resolution.")
        }
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = true
        return UIGraphicsImageRenderer(size: pixels, format: format).image { renderer in
            let context = renderer.cgContext
            context.setFillColor(UIColor.white.cgColor)
            context.fill(CGRect(origin: .zero, size: pixels))
            context.translateBy(x: 0, y: pixels.height)
            context.scaleBy(x: scale, y: -scale)
            page.draw(with: .cropBox, to: context)
        }
    }

    private static func recognize(_ page: PDFPage, dpi: Int) throws -> String {
        guard let cg = try render(page, dpi: dpi).cgImage else {
            throw DocumentIssue("Couldn’t prepare this page for text recognition.")
        }
        let request = VNRecognizeTextRequest()
        request.recognitionLevel = .accurate
        request.automaticallyDetectsLanguage = true
        try VNImageRequestHandler(cgImage: cg, options: [:]).perform([request])
        return (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }.joined(separator: "\n")
    }

    static func stamped(_ items: [PageItem], mark: Watermark) throws -> Data {
        let (pdf, plan) = try prepare(items, tool: .watermark, dpi: 150, mark: mark)
        return try mark.draw(pdf, plan: plan)
    }

    static func export(_ items: [PageItem], tool: Tool, dpi: Int = 150, mark: Watermark? = nil) throws -> Export {
        let manager = FileManager.default
        let folder = directory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try manager.createDirectory(at: folder, withIntermediateDirectories: true)
        var files: [URL] = []
        func write(_ data: Data?, _ name: String) throws {
            guard let data, !data.isEmpty else { throw DocumentIssue("No output was created.") }
            let url = folder.appendingPathComponent(name)
            try data.write(to: url, options: [.atomic, .completeFileProtection])
            files.append(url)
        }
        do {
            let (pdf, plan) = try prepare(items, tool: tool, dpi: dpi, mark: mark)
            switch plan.action {
            case .stamp:
                guard let mark else { throw DocumentIssue("Missing watermark.") }
                try write(mark.draw(pdf, plan: plan), plan.filename)
            case .compose:
                try write(pdf.dataRepresentation(), plan.filename)
            case .split, .raster, .text, .ocr, .compress:
                var lines: [String] = []
                let compact = PDFDocument()
                for index in 0..<pdf.pageCount {
                    try Task.checkCancellation()
                    try autoreleasepool {
                        guard let page = pdf.page(at: index) else { throw DocumentIssue("Missing page.") }
                        let name = plan.pages[index].name
                        if plan.action == .split {
                            try write(page.dataRepresentation, name)
                        } else if plan.action == .text || plan.action == .ocr {
                            lines.append(try plan.action == .text ? (page.string ?? "") : recognize(page, dpi: plan.dpi))
                        } else if plan.action == .compress {
                            let image = try render(page, dpi: plan.dpi)
                            guard let bytes = image.jpegData(compressionQuality: plan.quality),
                                  let jpeg = UIImage(data: bytes, scale: CGFloat(plan.dpi) / 72),
                                  let scanned = PDFPage(image: jpeg) else {
                                throw DocumentIssue("Couldn’t compress this scan.")
                            }
                            compact.insert(scanned, at: compact.pageCount)
                        } else {
                            let image = try render(page, dpi: plan.dpi)
                            if plan.format == "png" { try write(image.pngData(), name) }
                            else { try write(image.jpegData(compressionQuality: plan.quality), name) }
                        }
                    }
                }
                if plan.action == .compress {
                    guard let data = compact.dataRepresentation(), let original = pdf.dataRepresentation(),
                          data.count < original.count else {
                        throw DocumentIssue("Compression wouldn’t make this document smaller. Keep the original.")
                    }
                    try write(data, plan.filename)
                } else if !lines.isEmpty {
                    let text = lines.joined(separator: "\n\n")
                    guard !text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else {
                        throw DocumentIssue(plan.action == .text ? "No selectable text. Try Recognize text for scans." : "No text recognized.")
                    }
                    try write(Data(text.utf8), plan.filename)
                }
            }
            try Task.checkCancellation()
            return Export(folder: folder, files: files)
        } catch {
            try? manager.removeItem(at: folder)
            throw error
        }
    }
}
