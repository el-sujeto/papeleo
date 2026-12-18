import XCTest
@testable import Paperwork

final class WorkflowTests: XCTestCase {
    func testSharedCases() throws {
        let url = try XCTUnwrap(Bundle(for: WorkflowTests.self).url(forResource: "cases", withExtension: "json"))
        let cases = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [[String: Any]])
        XCTAssertFalse(cases.isEmpty)
        for example in cases {
            let request = try XCTUnwrap(example["input"] as? [String: Any])
            let name = try XCTUnwrap(example["name"] as? String)
            if example["invalid"] as? Bool == true {
                XCTAssertThrowsError(try Workflow.plan(request), name)
                continue
            }
            let plan = try Workflow.plan(request)
            if let order = example["order"] as? [Int] { XCTAssertEqual(plan.pages.map(\.index), order, name) }
            if let refs = example["sources"] as? [Int] { XCTAssertEqual(plan.pages.map(\.source), refs, name) }
            if let turns = example["angles"] as? [Int] { XCTAssertEqual(plan.pages.map(\.rotation), turns, name) }
            if let format = example["format"] as? String { XCTAssertEqual(plan.format, format, name) }
            if let dpi = example["dpi"] as? Int { XCTAssertEqual(plan.dpi, dpi, name) }
            if let archive = example["archive"] as? Bool { XCTAssertEqual(plan.archive, archive, name) }
        }
    }
}
