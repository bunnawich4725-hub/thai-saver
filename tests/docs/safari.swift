import AppKit
import WebKit
// swift safari.swift in.html out.pdf : the page as WebKit (Safari) draws it into a PDF, tables with their lines
let app = NSApplication.shared
let given = CommandLine.arguments
class Done: NSObject, WKNavigationDelegate {
    func webView(_ web: WKWebView, didFinish navigation: WKNavigation!) {
        web.createPDF { result in
            switch result {
            case .success(let data): try! data.write(to: URL(fileURLWithPath: given[2])); print("made", data.count); exit(0)
            case .failure(let error): print("failed", error); exit(1)
            }
        }
    }
}
let web = WKWebView(frame: NSRect(x: 0, y: 0, width: 760, height: 1000)), done = Done()
web.navigationDelegate = done
let page = URL(fileURLWithPath: given[1])
web.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
DispatchQueue.main.asyncAfter(deadline: .now() + 60) { print("too long"); exit(2) }
app.run()
