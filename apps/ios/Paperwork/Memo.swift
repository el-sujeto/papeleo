import SwiftUI

struct Memo: View {
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var revealed = false

    var body: some View {
        VStack(alignment: .leading, spacing: 16) {
            HStack {
                Text("EXPEDIENTE 0042")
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
            Text("Tu papeleo de anoche acaba de pedir vacaciones.")
            (Text("Lleva más tiempo aquí ") + Text("que tú.").bold().italic())
                .opacity(revealed ? 1 : 0)
            Text("— Dirección de Archivo").font(.system(.footnote, design: .monospaced))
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
