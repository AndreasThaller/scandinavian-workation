// Gibt für jeden Präfix (Argument 2…) die 1-basierte Seite aus, deren erste Zeile damit beginnt (0 = nicht gefunden).
import PDFKit
let d = PDFDocument(url: URL(fileURLWithPath: CommandLine.arguments[1]))!
for pre in CommandLine.arguments.dropFirst(2) {
    var hit = 0
    for i in 0..<d.pageCount {
        let first = (d.page(at: i)?.string ?? "").split(separator: "\n").first.map(String.init) ?? ""
        if first.hasPrefix(pre) && i > 2 { hit = i + 1; break }
    }
    print(hit)
}
