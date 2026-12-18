import XCTest
import PDFKit
import UIKit
@testable import Paperwork

final class DocumentTests: XCTestCase {
    func testReorderMergeAndRotateWithoutChangingSource() throws {
        let pages = try DocumentEngine.sample()
        var last = try DocumentEngine.sample()[2]
        last.rotate()
        let result = try DocumentEngine.export([pages[1], last, pages[0]], tool: .merge)
        defer { result.discard() }
        let doc = try XCTUnwrap(PDFDocument(url: result.files[0]))
        XCTAssertEqual(doc.pageCount, 3)
        XCTAssertTrue(doc.page(at: 0)?.string?.contains("Forest") == true)
        XCTAssertTrue(doc.page(at: 1)?.string?.contains("Desert") == true)
        XCTAssertEqual(doc.page(at: 1)?.rotation, 90)
        XCTAssertEqual(try DocumentEngine.load(last.source).page(at: 2)?.rotation, 0)
    }

    func testSplitAndCleanUp() throws {
        let output = try DocumentEngine.export(DocumentEngine.sample(), tool: .split)
        defer { output.discard() }
        XCTAssertEqual(output.files.count, 3)
        for file in output.files {
            XCTAssertEqual(PDFDocument(url: file)?.pageCount, 1)
        }
        output.discard()
        XCTAssertFalse(FileManager.default.fileExists(atPath: output.folder.path))
    }

    func testRasterAndImageImport() throws {
        var item = try DocumentEngine.sample()[0]
        item.rotate()
        for tool in [Tool.png, Tool.jpeg] {
            let output = try DocumentEngine.export([item], tool: tool, dpi: 144)
            defer { output.discard() }
            let bytes = try Data(contentsOf: output.files[0])
            let image = try XCTUnwrap(UIImage(data: bytes))
            XCTAssertEqual(image.size.width, 1040)
            XCTAssertEqual(image.size.height, 800)
            let imported = try DocumentEngine.imagePages(bytes, name: "test")
            XCTAssertEqual(try DocumentEngine.document(imported).pageCount, 1)
        }
    }

    func testInvalidInputAndEmptyOutput() throws {
        XCTAssertThrowsError(try DocumentEngine.pages(Source(name: "Broken", bytes: Data("invalid".utf8))))
        XCTAssertThrowsError(try DocumentEngine.export([], tool: .organize))
    }

    func testText() throws {
        let output = try DocumentEngine.export(DocumentEngine.sample(), tool: .text)
        defer { output.discard() }
        let text = try String(contentsOf: output.files[0], encoding: .utf8)
        XCTAssertTrue(text.contains("Coast"))
        XCTAssertTrue(text.contains("Forest"))
    }
}
