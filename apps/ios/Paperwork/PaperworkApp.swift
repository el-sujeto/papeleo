import SwiftUI
import PDFKit

extension Tool {
    var title: String {
        switch self {
        case .organize: "Organize PDF"
        case .merge: "Merge PDFs"
        case .split: "Split PDF"
        case .rotate: "Rotate PDF"
        case .images: "Images to PDF"
        case .png: "PDF to PNG"
        case .jpeg: "PDF to JPEG"
        case .text: "Extract text"
        case .ocr: "Recognize text"
        case .watermark: "Watermark PDF"
        case .compress: "Compress scans"
        }
    }

    var symbol: String {
        switch self {
        case .organize: "square.grid.2x2"
        case .merge: "square.stack.3d.up"
        case .split: "scissors"
        case .rotate: "rotate.right"
        case .images: "photo.on.rectangle"
        case .png: "photo"
        case .jpeg: "photo.stack"
        case .text: "text.alignleft"
        case .ocr: "text.viewfinder"
        case .watermark: "seal"
        case .compress: "arrow.down.right.and.arrow.up.left"
        }
    }

    var tint: Color {
        switch self {
        case .organize, .images, .compress: .orange
        case .merge, .jpeg, .watermark: .purple
        case .split, .text, .ocr: .teal
        case .rotate, .png: .blue
        }
    }

    var detail: String {
        switch self {
        case .organize: "Reorder, remove or extract pages."
        case .merge: "Join multiple PDFs in any order."
        case .split: "Save each page as its own PDF."
        case .rotate: "Turn one page or the entire PDF."
        case .images: "Combine photos into one document."
        case .png: "Save pages as lossless images."
        case .jpeg: "Export smaller image files."
        case .text: "Save selectable text to a text file."
        case .ocr: "Read a scan, then save the text."
        case .watermark: "Preview a custom text stamp."
        case .compress: "Reduce the size of scanned pages."
        }
    }

    var action: String {
        switch self {
        case .split: "Save separate PDFs"
        case .png, .jpeg: "Save images"
        case .text, .ocr: "Save text"
        case .compress: "Save compressed copy"
        default: "Save PDF"
        }
    }
}

@main
struct PaperworkApp: App {
    init() {
        // Remove leftovers from an interrupted share on the previous launch.
        try? FileManager.default.removeItem(at: DocumentEngine.directory)
    }

    var body: some Scene {
        WindowGroup {
            Toolbox()
                .tint(Color(uiColor: .systemOrange))
        }
    }
}

struct Toolbox: View {
    @State private var search = ""
    @State private var showReminder = false
    @State private var privacy = false
    @Environment(\.dynamicTypeSize) private var typeSize

    private var filteredTools: [Tool] {
        Tool.allCases.filter {
            search.isEmpty || $0.title.localizedCaseInsensitiveContains(search)
                || $0.detail.localizedCaseInsensitiveContains(search)
                || ($0 == .ocr && "ocr".localizedCaseInsensitiveContains(search))
        }
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 16) {
                    HStack {
                        Image(systemName: "square.3.layers.3d")
                            .font(.largeTitle.bold()).foregroundStyle(.orange)
                        Text("Paperwork").font(.largeTitle.bold())
                    }.accessibilityAddTraits(.isHeader)
                    Button { privacy = true } label: {
                        Label("Processed on this device", systemImage: "lock.shield")
                            .font(.subheadline.weight(.medium))
                            .foregroundStyle(.green)
                    }
                    if filteredTools.isEmpty {
                        ContentUnavailableView.search(text: search)
                    }
                    LazyVGrid(columns: [GridItem(.adaptive(minimum: typeSize.isAccessibilitySize ? 280 : 148), spacing: 12)], spacing: 12) {
                        ForEach(filteredTools) { tool in
                            NavigationLink(value: tool) {
                                VStack(alignment: .leading, spacing: 9) {
                                    Image(systemName: tool.symbol)
                                        .font(.title2.weight(.medium))
                                        .foregroundStyle(tool.tint)
                                        .frame(width: 46, height: 46)
                                        .background(tool.tint.opacity(0.13), in: RoundedRectangle(cornerRadius: 13))
                                    Text(tool.title).font(.headline)
                                    Text(tool.detail).font(.subheadline).foregroundStyle(.secondary)
                                        .fixedSize(horizontal: false, vertical: true)
                                    Spacer(minLength: 0)
                                }
                                .padding(15)
                                .frame(maxWidth: .infinity, minHeight: 178, alignment: .topLeading)
                                .background(Color(uiColor: .secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 20))
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier(tool.title)
                        }
                    }
                    Button { showReminder.toggle() } label: {
                        Text(verbatim: showReminder ? "no ordenaste tu papeleo anoche." : "Made by el sujeto")
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                            .frame(maxWidth: .infinity, minHeight: 44)
                            .contentShape(Rectangle())
                    }
                    .buttonStyle(.plain)
                }
                .padding()
                .frame(maxWidth: 850)
            }
            .background(Color(uiColor: .systemGroupedBackground))
            .navigationBarTitleDisplayMode(.inline)
            .searchable(text: $search, prompt: "Search tools")
            .navigationDestination(for: Tool.self) { Editor(tool: $0) }
            .alert("Your files", isPresented: $privacy) {
                Button("OK") {}
            } message: {
                Text("Processing stays on your device. Files and Photos may download items from cloud storage. Use On My iPhone or On My iPad for local storage. Sharing a result sends it to the destination you choose.")
            }
        }
    }
}
