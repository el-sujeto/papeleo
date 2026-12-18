import SwiftUI
import PDFKit

struct WatermarkStyle: Decodable, Equatable {
    var color: String
    var opacity, angle, size: Double
    var position: String

    static let initial = try? Workflow.plan(["tool": "watermark", "sources": [["count": 1]]]).watermark

    var ink: UIColor {
        let rgb = Int(color.dropFirst(), radix: 16) ?? 0
        return UIColor(red: CGFloat(rgb >> 16) / 255, green: CGFloat((rgb >> 8) & 255) / 255,
                       blue: CGFloat(rgb & 255) / 255, alpha: 1)
    }
}

struct Watermark: Equatable {
    var label = "Draft"
    var style: WatermarkStyle
    var text: String { label.trimmingCharacters(in: .whitespacesAndNewlines) }
    var settings: [String: Any] {
        ["color": style.color, "opacity": style.opacity, "angle": style.angle,
         "size": style.size, "position": style.position]
    }
    var emWidth: CGFloat {
        (text as NSString).size(withAttributes: [.font: UIFont.boldSystemFont(ofSize: 100)]).width / 100
    }

    static func pageSize(_ page: PDFPage, turns: Int = 0) -> CGSize {
        let size = page.bounds(for: .cropBox).size
        return (page.rotation + turns * 90) % 180 == 0 ? size : CGSize(width: size.height, height: size.width)
    }

    // Render PDF content and text into a new PDF context, without a bitmap intermediate.
    func draw(_ pdf: PDFDocument, plan: Workflow) throws -> Data {
        guard let ink = plan.watermark, let first = pdf.page(at: 0) else {
            throw DocumentIssue("Couldn’t load the watermark.")
        }
        let renderer = UIGraphicsPDFRenderer(bounds: CGRect(origin: .zero, size: Self.pageSize(first)))
        var count = 0
        let data = renderer.pdfData { context in
            let cg = context.cgContext
            for (i, step) in plan.pages.enumerated() {
                guard !Task.isCancelled, let page = pdf.page(at: i), let spot = step.placement else { break }
                let rect = CGRect(origin: .zero, size: Self.pageSize(page))
                context.beginPage(withBounds: rect, pageInfo: [:])
                cg.saveGState()
                cg.translateBy(x: 0, y: rect.height)
                cg.scaleBy(x: 1, y: -1)
                page.draw(with: .cropBox, to: cg)
                cg.restoreGState()
                cg.saveGState()
                cg.translateBy(x: spot.x, y: spot.y)
                cg.rotate(by: -ink.angle * .pi / 180)
                let attributes: [NSAttributedString.Key: Any] = [
                    .font: UIFont.boldSystemFont(ofSize: spot.size),
                    .foregroundColor: ink.ink.withAlphaComponent(ink.opacity / 100)
                ]
                let size = (text as NSString).size(withAttributes: attributes)
                (text as NSString).draw(at: CGPoint(x: -size.width / 2, y: -size.height / 2), withAttributes: attributes)
                cg.restoreGState()
                count += 1
            }
        }
        try Task.checkCancellation()
        guard count == plan.pages.count else { throw DocumentIssue("Couldn’t stamp every page.") }
        return data
    }
}

private struct PreviewKey: Equatable {
    let source: UUID
    let turns: Int
    let mark: Watermark
}

struct WatermarkControls: View {
    @Binding var mark: Watermark
    let pages: [PageItem]
    @State private var index = 0
    @State private var preview: UIImage?
    @State private var error: String?

    private var color: Binding<Color> {
        Binding(get: { Color(uiColor: mark.style.ink) }, set: { value in
            var r: CGFloat = 0, g: CGFloat = 0, b: CGFloat = 0, a: CGFloat = 0
            if UIColor(value).getRed(&r, green: &g, blue: &b, alpha: &a) {
                let byte = { (x: CGFloat) in Int((min(1, max(0, x)) * 255).rounded()) }
                mark.style.color = String(format: "#%02X%02X%02X", byte(r), byte(g), byte(b))
            }
        })
    }

    var body: some View {
        let current = min(index, pages.count - 1)
        let page = pages[current]
        Section {
            Group {
                if let error { Text(error).font(.footnote) }
                else if let preview { Image(uiImage: preview).resizable().scaledToFit().shadow(radius: 2).accessibilityLabel("Watermark preview") }
                else { ProgressView() }
            }
            .frame(maxWidth: .infinity).frame(height: 200)
            .task(id: PreviewKey(source: page.id, turns: page.turns, mark: mark)) {
                let snapshot = mark
                do {
                    try await Task.sleep(for: .milliseconds(180))
                    let image = try await Task.detached(priority: .userInitiated) {
                        let data = try DocumentEngine.stamped([page], mark: snapshot)
                        return PDFDocument(data: data)?.page(at: 0)?.thumbnail(of: CGSize(width: 720, height: 720), for: .cropBox)
                    }.value
                    try Task.checkCancellation()
                    preview = image
                    error = image == nil ? "Preview unavailable." : nil
                } catch {
                    if !Task.isCancelled { self.error = error.localizedDescription }
                }
            }
            Stepper("Page \(current + 1) of \(pages.count)", value: $index, in: 0...(pages.count - 1))
            TextField("Watermark text", text: $mark.label)
            ColorPicker("Color", selection: color, supportsOpacity: false)
            control("Opacity", $mark.style.opacity, 1...100, "%")
            control("Angle", $mark.style.angle, -180...180, "°")
            control("Size", $mark.style.size, 8...144, " pt")
            Picker("Position", selection: $mark.style.position) {
                ForEach(["center", "top", "bottom", "left", "right"], id: \.self) { Text($0.capitalized).tag($0) }
            }
            Button("Reset watermark") {
                if let style = WatermarkStyle.initial { mark = Watermark(style: style) }
            }
        } header: {
            Text("Live preview")
        } footer: {
            Text("Applies to every page. The exported copy can lose interactive fields and links.")
        }
        .onChange(of: pages.count) { _, count in index = min(index, max(0, count - 1)) }
    }

    private func control(_ title: String, _ value: Binding<Double>, _ range: ClosedRange<Double>, _ unit: String) -> some View {
        VStack {
            HStack { Text(title); Spacer(); Text("\(Int(value.wrappedValue))\(unit)").monospacedDigit() }
            Slider(value: value, in: range, step: 1).accessibilityLabel(title)
        }
    }
}
