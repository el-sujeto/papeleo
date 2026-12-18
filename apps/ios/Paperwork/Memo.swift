import SwiftUI

struct Memo: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var revealed = false

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                Text("EXPEDIENTE 2319")
                Spacer()
                Text("PENDIENTE")
                    .foregroundStyle(.red)
                    .padding(5)
                    .overlay(RoundedRectangle(cornerRadius: 3).stroke(.red, lineWidth: 2))
                    .rotationEffect(.degrees(-6))
                    .opacity(revealed ? 1 : 0)
            }
            .font(.system(.caption, design: .monospaced, weight: .semibold))
            Divider()
            Text("Wazowski… no ordenaste tu papeleo anoche.")
            (Text("Te estoy vigilando. ") + Text("Siempre vigilando.").bold().italic())
                .opacity(revealed ? 1 : 0)
            Text("— Roz").font(.system(.footnote, design: .monospaced))
        }
        .font(.system(.title3, design: .serif))
        .padding(26)
        .presentationDetents([.height(310), .large])
        .presentationDragIndicator(.visible)
        .task {
            if !reduceMotion {
                try? await Task.sleep(for: .milliseconds(1200))
            }
            withAnimation(reduceMotion ? nil : .easeIn(duration: 0.25)) { revealed = true }
        }
    }
}
