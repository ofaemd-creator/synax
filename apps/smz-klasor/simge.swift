// Klasör simgesini çizer: simge.swift CIKTI.png  |  simge.swift --giydir CIKTI.png UYGULAMA.app
import AppKit
let a = CommandLine.arguments
if a[1] == "--giydir" {
    let ok = NSWorkspace.shared.setIcon(NSImage(contentsOfFile: a[2]), forFile: a[3], options: [])
    var u = URL(fileURLWithPath: a[3]), d = URLResourceValues(); d.hasHiddenExtension = true; try? u.setResourceValues(d); exit(ok ? 0 : 1)
}
let n = 1024.0, r = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: 1024, pixelsHigh: 1024, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: r)
func renk(_ h: Int) -> NSColor { NSColor(srgbRed: CGFloat(h >> 16) / 255, green: CGFloat(h >> 8 & 255) / 255, blue: CGFloat(h & 255) / 255, alpha: 1) }
func kutu(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ k: Double) -> NSBezierPath { NSBezierPath(roundedRect: NSRect(x: x, y: y, width: w, height: h), xRadius: k, yRadius: k) }
renk(0x0B7F86).setFill(); kutu(64, 560, 400, 280, 56).fill(); kutu(64, 200, 896, 560, 56).fill()          // arka kapak ve kulak
NSGradient(starting: renk(0x5FE0DC), ending: renk(0x17A3A8))!.draw(in: kutu(64, 160, 896, 530, 56), angle: -90)  // ön kapak
let orta = n / 2; renk(0x0A4F57).setFill(); kutu(orta - 14, 160, 28, 530, 0).fill()                          // fermuar
for i in 0..<13 { let y = 176 + Double(i) * 40; renk(i % 2 == 0 ? 0xFFFFFF : 0xD6F7F5).setFill(); kutu(i % 2 == 0 ? orta - 44 : orta, y, 44, 22, 6).fill() }
renk(0xFFC24B).setFill(); kutu(orta - 42, 500, 84, 110, 22).fill(); kutu(orta - 24, 400, 48, 130, 22).fill()
renk(0x0A4F57).setFill(); kutu(orta - 10, 424, 20, 56, 10).fill()
try! r.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: a[1]))
