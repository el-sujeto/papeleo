import XCTest

final class NavigationTests: XCTestCase {
    @MainActor
    func testOrganizer() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launch()
        let organize = app.buttons["Organize PDF"]
        XCTAssertTrue(organize.waitForExistence(timeout: 20))
        capture("Toolbox")
        organize.tap()
        let sample = app.buttons["Try sample PDF"]
        XCTAssertTrue(sample.waitForExistence(timeout: 8))
        sample.tap()
        let page = app.buttons["Preview Atlas.pdf · 1"]
        XCTAssertTrue(page.waitForExistence(timeout: 10))
        capture("Organizer")
        app.buttons["Rotate Atlas.pdf · 1"].tap()
        page.tap()
        let done = app.buttons["Done"]
        XCTAssertTrue(done.waitForExistence(timeout: 8))
        capture("Page preview")
        done.tap()
        XCTAssertTrue(app.buttons["Save PDF"].waitForExistence(timeout: 8))
    }

    @MainActor
    func testWatermarkControls() {
        continueAfterFailure = false
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.buttons["Organize PDF"].waitForExistence(timeout: 20))
        let tool = app.buttons["Watermark PDF"]
        for _ in 0..<4 {
            if tool.exists && tool.isHittable { break }
            app.swipeUp()
        }
        tool.tap()
        let sample = app.buttons["Try sample PDF"]
        XCTAssertTrue(sample.waitForExistence(timeout: 10))
        sample.tap()
        XCTAssertTrue(app.images["Watermark preview"].waitForExistence(timeout: 20))
        XCTAssertTrue(app.buttons["Save PDF"].isEnabled)
        capture("Watermark")
    }

    func capture(_ name: String) {
        let screenshot = XCTAttachment(screenshot: XCUIScreen.main.screenshot())
        screenshot.name = name
        screenshot.lifetime = .keepAlways
        add(screenshot)
    }
}
