import SwiftUI
import PDFKit
import PhotosUI
import UniformTypeIdentifiers

private actor Thumbnails {
    private var current: (id: UUID, document: PDFDocument)?
    private let cache = NSCache<NSUUID, UIImage>()

    init() { cache.countLimit = 64 }

    func image(_ item: PageItem) -> UIImage? {
        guard !Task.isCancelled else { return nil }
        if let image = cache.object(forKey: item.id as NSUUID) { return image }
        if current?.id != item.source.id {
            guard let doc = try? DocumentEngine.load(item.source) else { return nil }
            current = (item.source.id, doc)
        }
        guard !Task.isCancelled, let page = current?.document.page(at: item.index) else { return nil }
        let image = page.thumbnail(of: CGSize(width: 64, height: 82), for: .cropBox)
        cache.setObject(image, forKey: item.id as NSUUID)
        return image
    }
}

private struct PageRow: View {
    let item: PageItem
    let thumbnails: Thumbnails
    let open: () -> Void
    let rotate: () -> Void
    @State private var thumbnail: UIImage?

    var body: some View {
        HStack {
            Button(action: open) {
                HStack(spacing: 14) {
                    Group {
                        if let thumbnail {
                            Image(uiImage: thumbnail).resizable().scaledToFit()
                                .rotationEffect(.degrees(Double(item.turns) * 90))
                        } else { Image(systemName: "doc") }
                    }
                    .frame(width: 62, height: 62)
                    .shadow(color: .black.opacity(0.12), radius: 2)
                    VStack(alignment: .leading) {
                        Text(item.source.name).lineLimit(1).truncationMode(.middle)
                        Text("Page \(item.index + 1)").font(.caption).foregroundStyle(.secondary)
                    }
                }
            }
            .buttonStyle(.plain)
            .accessibilityLabel("Preview \(item.label)")
            Spacer()
            Button(action: rotate) {
                Image(systemName: "rotate.right").frame(width: 44, height: 44)
            }.buttonStyle(.borderless).accessibilityLabel("Rotate \(item.label)")
        }
        .task(id: item.id) {
            let image = await thumbnails.image(item)
            if !Task.isCancelled { thumbnail = image }
        }
        .onDisappear { thumbnail = nil }
    }
}

struct Editor: View {
    let tool: Tool
    @State private var pages: [PageItem] = []
    @State private var thumbnails = Thumbnails()
    @State private var importing = false
    @State private var photos: [PhotosPickerItem] = []
    @State private var watermark = WatermarkStyle.initial.map { Watermark(style: $0) }
    @State private var dpi = 150
    @State private var busy = false
    @State private var failure: String?
    @State private var preview: PageItem?
    @State private var output: Export?
    @State private var shared: Export?

    private var canSave: Bool {
        !pages.isEmpty && (tool != .watermark || watermark?.text.isEmpty == false) && (tool != .merge || Set(pages.map { $0.source.id }).count > 1)
    }

    var body: some View {
        List {
            Section {
                Button { importing = true } label: {
                    Label(pages.isEmpty ? "Choose files" : "Add files", systemImage: "folder.badge.plus")
                }
                if tool == .images {
                    PhotosPicker(selection: $photos, selectionBehavior: .ordered, matching: .images) {
                        Label("Choose photos", systemImage: "photo.on.rectangle")
                    }
                } else if pages.isEmpty {
                    Button("Try sample PDF") {
                        add { try DocumentEngine.sample() }
                    }
                }
            } footer: {
                Text(tool == .compress ? "Creates a 120 DPI image copy. Selectable text, links and form fields will be lost." : tool.detail)
            }
            if !pages.isEmpty {
                if tool == .watermark, let mark = Binding($watermark) {
                    WatermarkControls(mark: mark, pages: pages)
                }
                if tool.raster {
                    Picker("Resolution", selection: $dpi) {
                        ForEach([96, 150, 300], id: \.self) { Text("\($0) DPI").tag($0) }
                    }
                }
                if tool == .rotate {
                    Button("Rotate all clockwise") {
                        for i in pages.indices { pages[i].rotate() }
                    }
                }
                Section {
                    ForEach(pages) { page in
                        PageRow(item: page, thumbnails: thumbnails) { preview = page } rotate: {
                            if let i = pages.firstIndex(where: { $0.id == page.id }) { pages[i].rotate() }
                        }
                    }
                    .onMove { pages.move(fromOffsets: $0, toOffset: $1) }
                    .onDelete { pages.remove(atOffsets: $0) }
                } header: {
                    Text("Pages (\(pages.count))")
                } footer: {
                    Text(tool == .watermark ? "Tap a page to see the original." : canSave ? "Tap to preview. Use Edit to reorder or delete. Save to Files in the share sheet to keep a copy." : "Add a second PDF to merge.")
                }
            }
        }
        .navigationTitle(tool.title)
        .navigationBarTitleDisplayMode(.inline)
        .toolbar { if !pages.isEmpty { EditButton() } }
        .safeAreaInset(edge: .bottom) {
            if !pages.isEmpty {
                Button(action: save) {
                    Label(tool.action, systemImage: "square.and.arrow.up")
                        .frame(maxWidth: .infinity).padding(.vertical, 6)
                }
                .buttonStyle(.borderedProminent)
                .tint(.primary)
                .foregroundStyle(Color(uiColor: .systemBackground))
                .disabled(!canSave)
                .padding().background(.bar)
            }
        }
        .disabled(busy)
        .navigationBarBackButtonHidden(busy)
        .overlay {
            if busy {
                ProgressView("Processing on device").padding(24).background(.regularMaterial, in: RoundedRectangle(cornerRadius: 18))
            }
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: tool == .images ? [.image] : [.pdf],
                      allowsMultipleSelection: true) { result in
            let image = tool == .images
            add {
                try result.get().flatMap { try DocumentEngine.read($0, image: image) }
            }
        }
        .onChange(of: photos) { _, selected in
            guard !selected.isEmpty else { return }
            photos = []
            add {
                var imported: [PageItem] = []
                for (i, photo) in selected.enumerated() {
                    guard let data = try await photo.loadTransferable(type: Data.self) else {
                        throw DocumentIssue("Couldn’t load photo \(i + 1).")
                    }
                    imported += try DocumentEngine.imagePages(data, name: "Photo \(i + 1)")
                }
                return imported
            }
        }
        .sheet(item: $preview) { page in
            NavigationStack {
                Preview(page: page, pages: pages)
                    .navigationTitle("Preview").navigationBarTitleDisplayMode(.inline)
                    .toolbar { Button("Done") { preview = nil } }
            }
        }
        .sheet(item: $output, onDismiss: { shared?.discard(); shared = nil }) { result in
            ShareSheet(files: result.files)
        }
        .alert("Paperwork", isPresented: Binding(get: { failure != nil }, set: { if !$0 { failure = nil } })) {
            Button("OK") { failure = nil }
        } message: { Text(failure ?? "") }
    }

    private func add(_ operation: @escaping @Sendable () async throws -> [PageItem]) {
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let added = try await Task.detached(priority: .userInitiated, operation: operation).value
                pages.append(contentsOf: added)
            } catch { failure = error.localizedDescription }
        }
    }

    private func save() {
        let selection = pages, resolution = dpi, mode = tool, mark = watermark
        busy = true
        Task { @MainActor in
            defer { busy = false }
            do {
                let result = try await Task.detached(priority: .userInitiated) {
                    try DocumentEngine.export(selection, tool: mode, dpi: resolution, mark: mark)
                }.value
                shared = result
                output = result
            } catch { failure = error.localizedDescription }
        }
    }
}

private struct Preview: UIViewRepresentable {
    let page: PageItem
    let pages: [PageItem]

    func makeUIView(context: Context) -> PDFView {
        let view = PDFView()
        view.document = try? DocumentEngine.document(pages)
        view.displayMode = .singlePageContinuous
        view.displayDirection = .vertical
        if let position = pages.firstIndex(where: { $0.id == page.id }),
           let initial = view.document?.page(at: position) {
            view.go(to: initial)
        }
        view.autoScales = true
        return view
    }
    func updateUIView(_ uiView: PDFView, context: Context) {}
}

private struct ShareSheet: UIViewControllerRepresentable {
    let files: [URL]
    func makeUIViewController(context: Context) -> UIActivityViewController {
        UIActivityViewController(activityItems: files, applicationActivities: nil)
    }
    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}
