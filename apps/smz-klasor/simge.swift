// Uygulamaya Finder simgesi giydirir: simge.swift simge.png UYGULAMA.app
import AppKit
let a = CommandLine.arguments
let ok = NSWorkspace.shared.setIcon(NSImage(contentsOfFile: a[1]), forFile: a[2], options: [])
var u = URL(fileURLWithPath: a[2]), d = URLResourceValues(); d.hasHiddenExtension = true; try? u.setResourceValues(d); exit(ok ? 0 : 1)
