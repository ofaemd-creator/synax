import AppKit
import Foundation
import WebKit

final class SynaxSMZHostDelegate: NSObject, NSApplicationDelegate, NSWindowDelegate {
    private var window: NSWindow!
    private var webView: WKWebView!
    private var backendProc: Process?
    private let port = 8765

    func applicationDidFinishLaunching(_ notification: Notification) {
        ensureBackendRunning()
        setupWindow()
        loadApp()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    func applicationWillTerminate(_ notification: Notification) {
        if let proc = backendProc, proc.isRunning {
            proc.terminate()
        }
    }

    func application(_ application: NSApplication, open urls: [URL]) {
        ensureBackendRunning()
        let paths = urls.map { $0.path }
        guard !paths.isEmpty, let apiURL = URL(string: "http://127.0.0.1:\(port)/api/add-paths") else { return }
        var req = URLRequest(url: apiURL)
        req.httpMethod = "POST"
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        req.httpBody = try? JSONSerialization.data(withJSONObject: ["paths": paths, "target_dir": ""])
        URLSession.shared.dataTask(with: req) { [weak self] _, _, _ in
            DispatchQueue.main.async {
                self?.webView?.reload()
            }
        }.resume()
    }

    private func setupWindow() {
        let rect = NSRect(x: 0, y: 0, width: 1180, height: 760)
        window = NSWindow(
            contentRect: rect,
            styleMask: [.titled, .closable, .miniaturizable, .resizable],
            backing: .buffered,
            defer: false
        )
        window.title = "Synax SMZ App"
        window.center()
        let config = WKWebViewConfiguration()
        webView = WKWebView(frame: rect, configuration: config)
        window.contentView = webView
        window.delegate = self
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)
    }

    private func loadApp() {
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            guard let self = self else { return }
            let probeURL = URL(string: "http://127.0.0.1:\(self.port)/api/list")!
            for _ in 0..<24 {
                if let (_, resp) = try? URLSession.shared.syncDataTask(with: probeURL),
                   (resp as? HTTPURLResponse)?.statusCode == 200 {
                    break
                }
                Thread.sleep(forTimeInterval: 0.15)
            }
            DispatchQueue.main.async {
                if let u = URL(string: "http://127.0.0.1:\(self.port)/") {
                    self.webView.load(URLRequest(url: u))
                }
            }
        }
    }

    private func ensureBackendRunning() {
        let probeURL = URL(string: "http://127.0.0.1:\(port)/api/list")!
        if let (_, resp) = try? URLSession.shared.syncDataTask(with: probeURL),
           (resp as? HTTPURLResponse)?.statusCode == 200 {
            return
        }
        guard let resDir = Bundle.main.resourceURL else { return }
        let script = resDir.appendingPathComponent("smz_folder_app.py").path
        let candidates = [
            "/Users/o.farukaydin/.local/bin/python3",
            "/opt/homebrew/bin/python3",
            "/usr/local/bin/python3",
            "/usr/bin/python3",
        ]
        let py = candidates.first(where: { FileManager.default.isExecutableFile(atPath: $0) }) ?? "/usr/bin/python3"
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: py)
        proc.arguments = [script, "--no-browser", "--port", "\(port)"]
        try? proc.run()
        backendProc = proc
    }
}

private extension URLSession {
    func syncDataTask(with url: URL) throws -> (Data, URLResponse) {
        var outData: Data?
        var outResp: URLResponse?
        var outErr: Error?
        let sem = DispatchSemaphore(value: 0)
        dataTask(with: url) { d, r, e in
            outData = d; outResp = r; outErr = e; sem.signal()
        }.resume()
        _ = sem.wait(timeout: .now() + 0.5)
        if let e = outErr { throw e }
        return (outData ?? Data(), outResp ?? URLResponse())
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = SynaxSMZHostDelegate()
app.delegate = delegate
app.run()
