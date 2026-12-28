// Synax SMZ App: masaüstünde duran, içine bırakılanı sıkıştıran, klasör gibi gezilen uygulama.
import AppKit
import QuickLookThumbnailing
import QuickLookUI
import UniformTypeIdentifiers

private func boyYaz(_ n: Int64) -> String { ByteCountFormatter.string(fromByteCount: n, countStyle: .file) }

final class Izgara: NSCollectionView {
    var onizle: () -> Void = {}, sil: () -> Void = {}, ac: () -> Void = {}
    override func keyDown(with e: NSEvent) {
        switch e.keyCode { case 49: onizle(); case 51, 117: sil(); case 36: ac(); default: super.keyDown(with: e) }
    }
    override func mouseDown(with e: NSEvent) { super.mouseDown(with: e); if e.clickCount == 2, !selectionIndexPaths.isEmpty { ac() } }
    override func menu(for e: NSEvent) -> NSMenu? {
        guard let i = indexPathForItem(at: convert(e.locationInWindow, from: nil)) else { return nil }
        if !selectionIndexPaths.contains(i) { selectionIndexPaths = [i] }
        return super.menu(for: e)
    }
}

final class Oge: NSCollectionViewItem {
    static let kimlik = NSUserInterfaceItemIdentifier("oge")
    var yol = ""
    private let resim = NSImageView(), ad = NSTextField(labelWithString: ""), alt = NSTextField(labelWithString: "")
    override func loadView() {
        view = NSView(); view.wantsLayer = true; view.layer?.cornerRadius = 10
        resim.imageScaling = .scaleProportionallyUpOrDown
        ad.font = .systemFont(ofSize: 12); ad.alignment = .center; ad.maximumNumberOfLines = 2; ad.lineBreakMode = .byTruncatingMiddle; ad.cell?.wraps = true
        alt.font = .systemFont(ofSize: 10); alt.textColor = .secondaryLabelColor; alt.alignment = .center
        for v in [resim, ad, alt] { v.translatesAutoresizingMaskIntoConstraints = false; view.addSubview(v) }
        NSLayoutConstraint.activate([
            resim.topAnchor.constraint(equalTo: view.topAnchor, constant: 8), resim.centerXAnchor.constraint(equalTo: view.centerXAnchor),
            resim.widthAnchor.constraint(equalToConstant: 76), resim.heightAnchor.constraint(equalToConstant: 76),
            ad.topAnchor.constraint(equalTo: resim.bottomAnchor, constant: 6), ad.leadingAnchor.constraint(equalTo: view.leadingAnchor, constant: 4), ad.trailingAnchor.constraint(equalTo: view.trailingAnchor, constant: -4),
            alt.topAnchor.constraint(equalTo: ad.bottomAnchor, constant: 1), alt.leadingAnchor.constraint(equalTo: ad.leadingAnchor), alt.trailingAnchor.constraint(equalTo: ad.trailingAnchor)])
    }
    override var isSelected: Bool { didSet { boya() } }
    override var highlightState: NSCollectionViewItem.HighlightState { didSet { boya() } }
    private func boya() {
        view.layer?.backgroundColor = (isSelected || highlightState == .forSelection || highlightState == .asDropTarget) ? NSColor.controlAccentColor.withAlphaComponent(0.22).cgColor : nil
    }
    func kur(_ k: Kayit, _ boy: (Int64, Int64), _ g: NSImage) {
        yol = k.yol; ad.stringValue = k.ad; ad.toolTip = k.ad; resim.image = g
        alt.stringValue = k.tur == .bag ? "bağ" : boy.0 == boy.1 ? boyYaz(boy.0) : "\(boyYaz(boy.0)) → \(boyYaz(boy.1))"
        view.setAccessibilityLabel("\(k.ad), \(alt.stringValue)")
    }
    func resimKoy(_ g: NSImage) { resim.image = g }
}

final class Soz: NSFilePromiseProvider { var yol = "" }

final class Uygulama: NSObject, NSApplicationDelegate, NSWindowDelegate, NSCollectionViewDataSource, NSCollectionViewDelegate, NSFilePromiseProviderDelegate, QLPreviewPanelDataSource, QLPreviewPanelDelegate, NSMenuItemValidation {
    private var depo: Depo!, pencere: NSWindow!, klasor = "", gorunen: [Kayit] = [], bekleyen: [URL] = [], isSayisi = 0
    private let is_ = DispatchQueue(label: "smz.depo", qos: .userInitiated)  // depoya yalnız buradan dokunulur
    private let sozSirasi = OperationQueue()
    private let izgara = Izgara(), yolYazi = NSTextField(labelWithString: ""), durum = NSTextField(labelWithString: ""), halka = NSProgressIndicator()
    private let bos = NSStackView(), tanitim = NSStackView()
    private let hakkindaYazi = "SynaxCode ile yazılmış bir sıkıştırma programıdır. Metinleri küçülten SMZ motoru, SynaxCode'un kendi dili olan SX ile yazıldı."
    private let cikarD = NSButton(), geri = NSButton(), gecici = FileManager.default.temporaryDirectory.appendingPathComponent("smz-onizleme-" + UUID().uuidString)
    private var onizleme: [URL] = [], kucuk: [String: NSImage] = [:]

    // MARK: açılış
    func applicationDidFinishLaunching(_ n: Notification) {
        let ic = Bundle.main.bundleURL.appendingPathComponent("Contents")
        do { depo = try Depo(kok: ic.appendingPathComponent("Icerik"), smz: ic.appendingPathComponent("MacOS/smz")) }
        catch {
            let a = NSAlert(); a.messageText = "Synax SMZ App açılamadı"
            a.informativeText = error.localizedDescription + "\n\nUygulamayı Masaüstü gibi yazılabilir bir yere taşıyıp yeniden deneyin."; a.runModal(); exit(1)
        }
        menuKur(); pencereKur(); yenile(); NSApp.activate()
        if !bekleyen.isEmpty { ekle(bekleyen, ""); bekleyen = [] }
    }
    /// Simgenin (Masaüstü veya Dock) üstüne bırakılanlar
    func application(_ a: NSApplication, open u: [URL]) { if depo == nil { bekleyen += u } else { ekle(u, "") } }
    func applicationShouldTerminateAfterLastWindowClosed(_ a: NSApplication) -> Bool { true }
    func applicationShouldTerminate(_ a: NSApplication) -> NSApplication.TerminateReply {
        if isSayisi == 0 { return .terminateNow }
        durum.stringValue = "Sürmekte olan iş bitince kapanacak…"
        is_.async { DispatchQueue.main.async { NSApp.reply(toApplicationShouldTerminate: true) } }; return .terminateLater
    }
    func applicationWillTerminate(_ n: Notification) { try? FileManager.default.removeItem(at: gecici) }

    private func menuKur() {
        let ana = NSMenu()
        func alt(_ ad: String, _ o: [(String, Selector, String)]) {
            let m = NSMenu(title: ad), i = NSMenuItem(); for (b, s, t) in o { m.addItem(withTitle: b, action: s, keyEquivalent: t) }; i.submenu = m; ana.addItem(i)
        }
        alt("Synax SMZ App", [("Synax SMZ App Hakkında", #selector(hakkinda), ""), ("Gizle", #selector(NSApplication.hide(_:)), "h"), ("Çık", #selector(NSApplication.terminate(_:)), "q")])
        alt("Dosya", [("Ekle…", #selector(ekleSec), "o"), ("Dışarı Çıkar…", #selector(disariSec), "e"), ("ZIP İçe Aktar…", #selector(zipAlSec), "i"), ("ZIP Olarak Ver…", #selector(zipVerSec), "s"), ("Önizle", #selector(onizle), "y"), ("Sil…", #selector(silSor), "\u{8}"), ("Üst Klasör", #selector(yukari), "["), ("Kapat", #selector(NSWindow.performClose(_:)), "w")])
        alt("Düzen", [("Tümünü Seç", #selector(NSResponder.selectAll(_:)), "a")])
        NSApp.mainMenu = ana
        let sag = NSMenu(); for (b, s) in [("Önizle", #selector(onizle)), ("Dışarı Çıkar…", #selector(disariSec)), ("ZIP Olarak Ver…", #selector(zipVerSec)), ("Sil…", #selector(silSor))] { sag.addItem(withTitle: b, action: s, keyEquivalent: "").target = self }
        izgara.menu = sag
    }
    func validateMenuItem(_ i: NSMenuItem) -> Bool {
        if i.action == #selector(hakkinda) { return true }
        if i.action == #selector(yukari) { return !klasor.isEmpty }
        return i.action == #selector(ekleSec) || i.action == #selector(zipAlSec) || (i.action == #selector(disariSec) || i.action == #selector(zipVerSec)) && !gorunen.isEmpty || !secili.isEmpty
    }

    private func pencereKur() {
        pencere = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 760, height: 520), styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
        pencere.title = Bundle.main.bundleURL.deletingPathExtension().lastPathComponent; pencere.minSize = NSSize(width: 420, height: 300); pencere.center(); pencere.isReleasedWhenClosed = false; pencere.delegate = self
        let d = NSCollectionViewFlowLayout(); d.itemSize = NSSize(width: 124, height: 142); d.sectionInset = NSEdgeInsets(top: 14, left: 14, bottom: 14, right: 14); d.minimumInteritemSpacing = 6; d.minimumLineSpacing = 8
        izgara.collectionViewLayout = d; izgara.isSelectable = true; izgara.allowsMultipleSelection = true; izgara.allowsEmptySelection = true; izgara.backgroundColors = [.clear]
        izgara.dataSource = self; izgara.delegate = self; izgara.register(Oge.self, forItemWithIdentifier: Oge.kimlik)
        izgara.registerForDraggedTypes([.fileURL]); izgara.setDraggingSourceOperationMask(.copy, forLocal: false)
        izgara.onizle = { [unowned self] in onizle() }; izgara.sil = { [unowned self] in silSor() }; izgara.ac = { [unowned self] in ac() }
        let kay = NSScrollView(); kay.documentView = izgara; kay.hasVerticalScroller = true; kay.drawsBackground = false
        geri.image = NSImage(systemSymbolName: "chevron.left", accessibilityDescription: "Üst klasör"); geri.bezelStyle = .texturedRounded; geri.target = self; geri.action = #selector(yukari)
        yolYazi.font = .systemFont(ofSize: 13, weight: .semibold); yolYazi.lineBreakMode = .byTruncatingHead
        let ekleD = NSButton(title: "Ekle…", target: self, action: #selector(ekleSec)); cikarD.target = self; cikarD.action = #selector(disariSec); cikarD.bezelStyle = .rounded; baslik()
        yolYazi.setContentHuggingPriority(.init(1), for: .horizontal); geri.setContentHuggingPriority(.required, for: .horizontal); yolYazi.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        let ust = NSStackView(views: [geri, yolYazi, ekleD, cikarD]); ust.distribution = .fill; ust.edgeInsets = NSEdgeInsets(top: 8, left: 12, bottom: 8, right: 12)
        halka.style = .spinning; halka.controlSize = .small; halka.isDisplayedWhenStopped = false; durum.font = .systemFont(ofSize: 11); durum.textColor = .secondaryLabelColor; durum.lineBreakMode = .byTruncatingMiddle
        durum.setContentCompressionResistancePriority(.defaultLow, for: .horizontal)
        let asagi = NSStackView(views: [durum, halka]); asagi.distribution = .fill; asagi.edgeInsets = NSEdgeInsets(top: 6, left: 12, bottom: 6, right: 12)
        let hepsi = NSStackView(views: [ust, kay, asagi]); hepsi.orientation = .vertical; hepsi.spacing = 0; hepsi.alignment = .leading; pencere.contentView = hepsi
        for v in [ust, kay, asagi] { v.widthAnchor.constraint(equalTo: hepsi.widthAnchor).isActive = true }
        func metin(_ s: String, _ f: NSFont, _ r: NSColor) -> NSTextField { let t = NSTextField(wrappingLabelWithString: s); t.font = f; t.textColor = r; t.alignment = .center; t.isSelectable = false; t.preferredMaxLayoutWidth = 440; return t }
        let logo = NSImageView(image: NSApp.applicationIconImage); logo.imageScaling = .scaleProportionallyUpOrDown; logo.widthAnchor.constraint(equalToConstant: 148).isActive = true; logo.heightAnchor.constraint(equalToConstant: 148).isActive = true
        for v in [logo, metin("Synax SMZ App'e hoş geldiniz", .systemFont(ofSize: 24, weight: .bold), .labelColor), metin(hakkindaYazi, .systemFont(ofSize: 14), .labelColor)] { tanitim.addArrangedSubview(v) }
        for v in [tanitim, metin("Dosya, klasör veya programları buraya bırakın.\nSıkıştırılıp içeri alınırlar; özgünleri Çöp Sepeti'ne taşınır.", .systemFont(ofSize: 13), .secondaryLabelColor)] { bos.addArrangedSubview(v) }
        tanitim.orientation = .vertical; tanitim.spacing = 8; bos.orientation = .vertical; bos.spacing = 18; bos.translatesAutoresizingMaskIntoConstraints = false
        hepsi.addSubview(bos, positioned: .below, relativeTo: kay)  // altta: bırakılan dosyayı ızgara alsın
        NSLayoutConstraint.activate([bos.centerXAnchor.constraint(equalTo: kay.centerXAnchor), bos.centerYAnchor.constraint(equalTo: kay.centerYAnchor), bos.widthAnchor.constraint(lessThanOrEqualTo: kay.widthAnchor, constant: -40)])
        pencere.makeKeyAndOrderFront(nil); pencere.makeFirstResponder(izgara)
    }

    @objc private func hakkinda() { let a = NSAlert(); a.messageText = "Synax SMZ App"; a.informativeText = hakkindaYazi; a.beginSheetModal(for: pencere) }

    // MARK: işler
    private func calistir(_ ne: String, _ f: @escaping () throws -> Void) {
        isSayisi += 1; halka.startAnimation(nil); durum.stringValue = ne
        is_.async {
            var h: Error?; do { try f() } catch { h = error }
            DispatchQueue.main.async {
                self.isSayisi -= 1; if self.isSayisi == 0 { self.halka.stopAnimation(nil) }
                self.yenile(); if let h { self.uyar(h) }
            }
        }
    }
    private func uyar(_ h: Error) { let a = NSAlert(); a.alertStyle = .warning; a.messageText = "İşlem tamamlanamadı"; a.informativeText = h.localizedDescription; a.beginSheetModal(for: pencere) }
    private func yaz(_ s: String) { DispatchQueue.main.async { self.durum.stringValue = s } }

    private func ekle(_ u: [URL], _ hedef: String) {
        calistir("Sıkıştırılıyor…") { [depo] in
            var hatalar: [String] = []
            for x in u {
                do {
                    try depo!.ekle(x, klasor: hedef, paketMi: { NSWorkspace.shared.isFilePackage(atPath: $0.path) }) { self.yaz("Sıkıştırılıyor: \($0)") }
                    do { try FileManager.default.trashItem(at: x, resultingItemURL: nil) }
                    catch { hatalar.append("“\(x.lastPathComponent)” içeri alındı ama özgünü Çöp Sepeti'ne taşınamadı; yerinde duruyor.") }
                } catch { hatalar.append("\(x.lastPathComponent): \(error.localizedDescription) Özgünü yerinde duruyor.") }
            }
            if !hatalar.isEmpty { throw Hata(hatalar.joined(separator: "\n")) }
        }
    }

    private func yenile() {
        let k = klasor
        is_.async { [depo] in
            let l = depo!.icindekiler(k), b = l.map { depo!.boylar($0.yol) }, t = depo!.boylar(nil), n = depo!.kayitlar.filter { $0.tur != .klasor }.count
            DispatchQueue.main.async {
                guard k == self.klasor else { return }
                self.gorunen = l; self.boylar = b; self.izgara.reloadData(); self.baslik(); self.bos.isHidden = !l.isEmpty; self.tanitim.isHidden = !k.isEmpty; self.geri.isEnabled = !k.isEmpty
                self.yolYazi.stringValue = k.isEmpty ? "Tüm içerik" : k.replacingOccurrences(of: "/", with: " › ")
                if self.isSayisi == 0 {
                    let y = t.0 > 0 ? Int((1 - Double(t.1) / Double(t.0)) * 100) : 0
                    self.durum.stringValue = n == 0 ? "Boş" : "\(n) öğe · \(boyYaz(t.0)) yerine \(boyYaz(t.1))" + (y > 0 ? " · %\(y) yer kazancı" : "")
                }
            }
        }
    }
    private var boylar: [(Int64, Int64)] = []
    private var secili: [Kayit] { izgara.selectionIndexPaths.sorted().compactMap { $0.item < gorunen.count ? gorunen[$0.item] : nil } }

    private func ac() { if let k = secili.first, secili.count == 1, k.tur == .klasor { klasor = k.yol; yenile() } else { onizle() } }
    @objc private func yukari() { if !klasor.isEmpty { klasor = (klasor as NSString).deletingLastPathComponent; yenile() } }
    @objc private func ekleSec() {
        let p = NSOpenPanel(); p.canChooseDirectories = true; p.allowsMultipleSelection = true; p.prompt = "İçeri Taşı"; p.message = "Seçilenler sıkıştırılır, özgünleri Çöp Sepeti'ne taşınır."
        let h = klasor; p.beginSheetModal(for: pencere) { if $0 == .OK { self.ekle(p.urls, h) } }
    }
    @objc private func disariSec() {
        let y = secili.isEmpty ? gorunen : secili; guard !y.isEmpty else { return }
        let p = NSOpenPanel(); p.canChooseFiles = false; p.canChooseDirectories = true; p.canCreateDirectories = true; p.prompt = "Buraya Çıkar"
        p.message = secili.isEmpty ? "Görünen \(y.count) öğenin hepsi çıkarılacak." : "\(y.count) öğe çıkarılacak."
        p.beginSheetModal(for: pencere) { r in
            guard r == .OK, let d = p.url else { return }
            self.calistir("Çıkarılıyor…") { [depo = self.depo!] in
                for k in y { try depo.cikar(k.yol, hedef: d.appendingPathComponent(Depo.bosAd(k.ad) { FileManager.default.fileExists(atPath: d.appendingPathComponent($0).path) })) }
                NSWorkspace.shared.activateFileViewerSelecting([d])
            }
        }
    }
    private func baslik() { cikarD.title = secili.isEmpty ? "Tümünü Çıkar…" : "Dışarı Çıkar…"; cikarD.isEnabled = !gorunen.isEmpty }
    func collectionView(_ c: NSCollectionView, didSelectItemsAt i: Set<IndexPath>) { baslik() }
    func collectionView(_ c: NSCollectionView, didDeselectItemsAt i: Set<IndexPath>) { baslik() }
    @objc private func zipAlSec() {
        let p = NSOpenPanel(); p.allowedContentTypes = [.zip]; p.allowsMultipleSelection = true; p.prompt = "İçe Aktar"; p.message = "ZIP içindekiler kasaya eklenir; ZIP dosyası yerinde kalır."
        let h = klasor; p.beginSheetModal(for: pencere) { r in
            guard r == .OK else { return }
            self.calistir("ZIP içe aktarılıyor…") { [depo = self.depo!] in for u in p.urls { try depo.zipAl(u, klasor: h, paketMi: { NSWorkspace.shared.isFilePackage(atPath: $0.path) }) { self.yaz("Sıkıştırılıyor: \($0)") } } }
        }
    }
    @objc private func zipVerSec() {
        let y = secili.isEmpty ? gorunen : secili; guard !y.isEmpty else { return }
        let p = NSSavePanel(); p.allowedContentTypes = [.zip]; p.nameFieldStringValue = (y.count == 1 ? (y[0].ad as NSString).deletingPathExtension : "Synax SMZ") + ".zip"; p.message = "Her bilgisayarda açılan standart ZIP."
        p.beginSheetModal(for: pencere) { r in
            guard r == .OK, let u = p.url else { return }
            self.calistir("ZIP hazırlanıyor…") { [depo = self.depo!] in try depo.zipVer(y.map(\.yol), hedef: u); NSWorkspace.shared.activateFileViewerSelecting([u]) }
        }
    }
    @objc private func silSor() {
        let y = secili; guard !y.isEmpty else { return }
        let a = NSAlert(); a.alertStyle = .critical; a.messageText = y.count == 1 ? "“\(y[0].ad)” silinsin mi?" : "\(y.count) öğe silinsin mi?"
        a.informativeText = "SMZ klasöründen kalıcı olarak silinir, geri alınamaz. Saklamak için önce dışarı çıkarın."
        a.addButton(withTitle: "Vazgeç"); a.addButton(withTitle: "Sil").hasDestructiveAction = true
        a.beginSheetModal(for: pencere) { if $0 == .alertSecondButtonReturn { self.calistir("Siliniyor…") { [depo = self.depo!] in try depo.sil(y.map(\.yol)) } } }
    }

    // MARK: önizleme
    /// Geçici kopya; yalnız depo kuyruğunda çağrılır.
    private func kopya(_ k: Kayit) throws -> URL {
        let d = gecici.appendingPathComponent(k.id), u = d.appendingPathComponent(k.ad)
        if !FileManager.default.fileExists(atPath: u.path) { try FileManager.default.createDirectory(at: d, withIntermediateDirectories: true); try depo.cikar(k.yol, hedef: u) }
        return u
    }
    @objc private func onizle() {
        if QLPreviewPanel.sharedPreviewPanelExists(), QLPreviewPanel.shared().isVisible { QLPreviewPanel.shared().orderOut(nil); return }
        let y = secili.filter { $0.tur != .bag }; guard !y.isEmpty else { return }
        calistir("Önizleme hazırlanıyor…") {
            let u = try y.map(self.kopya)
            DispatchQueue.main.async { self.onizleme = u; let p = QLPreviewPanel.shared()!; p.makeKeyAndOrderFront(nil); p.reloadData() }
        }
    }
    override func acceptsPreviewPanelControl(_ p: QLPreviewPanel!) -> Bool { true }
    override func beginPreviewPanelControl(_ p: QLPreviewPanel!) { p.dataSource = self; p.delegate = self }
    override func endPreviewPanelControl(_ p: QLPreviewPanel!) { p.dataSource = nil; p.delegate = nil }
    func numberOfPreviewItems(in p: QLPreviewPanel!) -> Int { onizleme.count }
    func previewPanel(_ p: QLPreviewPanel!, previewItemAt i: Int) -> QLPreviewItem! { onizleme[i] as NSURL }

    // MARK: ızgara
    func collectionView(_ v: NSCollectionView, numberOfItemsInSection s: Int) -> Int { gorunen.count }
    func collectionView(_ v: NSCollectionView, itemForRepresentedObjectAt i: IndexPath) -> NSCollectionViewItem {
        let o = v.makeItem(withIdentifier: Oge.kimlik, for: i) as! Oge, k = gorunen[i.item]
        let tur = k.tur == .klasor ? UTType.folder : UTType(filenameExtension: (k.ad as NSString).pathExtension) ?? .data
        o.kur(k, boylar[i.item], kucuk[k.id] ?? NSWorkspace.shared.icon(for: tur))
        if kucuk[k.id] == nil, k.tur == .dosya || k.tur == .paket, k.boy < 30_000_000 {
            is_.async {
                guard let u = try? self.kopya(k) else { return }
                let r = QLThumbnailGenerator.Request(fileAt: u, size: CGSize(width: 76, height: 76), scale: 2, representationTypes: [.thumbnail, .icon])
                QLThumbnailGenerator.shared.generateBestRepresentation(for: r) { t, _ in
                    guard let t else { return }
                    DispatchQueue.main.async { self.kucuk[k.id] = t.nsImage; if o.yol == k.yol { o.resimKoy(t.nsImage) } }
                }
            }
        }
        return o
    }
    // içeri bırakma
    func collectionView(_ v: NSCollectionView, validateDrop d: NSDraggingInfo, proposedIndexPath i: AutoreleasingUnsafeMutablePointer<NSIndexPath>, dropOperation o: UnsafeMutablePointer<NSCollectionView.DropOperation>) -> NSDragOperation {
        if d.draggingSource as? NSView === v { return [] }
        let n = i.pointee.item
        if !(o.pointee == .on && n < gorunen.count && gorunen[n].tur == .klasor) { o.pointee = .before; i.pointee = NSIndexPath(forItem: gorunen.count, inSection: 0) }
        return d.draggingSourceOperationMask.contains(.move) ? .move : d.draggingSourceOperationMask.contains(.generic) ? .generic : []
    }
    func collectionView(_ v: NSCollectionView, acceptDrop d: NSDraggingInfo, indexPath i: IndexPath, dropOperation o: NSCollectionView.DropOperation) -> Bool {
        guard let u = d.draggingPasteboard.readObjects(forClasses: [NSURL.self], options: [.urlReadingFileURLsOnly: true]) as? [URL], !u.isEmpty else { return false }
        ekle(u, o == .on ? gorunen[i.item].yol : klasor); return true
    }
    // dışarı sürükleme
    func collectionView(_ v: NSCollectionView, pasteboardWriterForItemAt i: IndexPath) -> NSPasteboardWriting? {
        let k = gorunen[i.item], t = k.tur == .klasor ? UTType.folder : UTType(filenameExtension: (k.ad as NSString).pathExtension) ?? .data
        let s = Soz(fileType: t.identifier, delegate: self); s.yol = k.yol; return s
    }
    func filePromiseProvider(_ s: NSFilePromiseProvider, fileNameForType t: String) -> String { ((s as! Soz).yol as NSString).lastPathComponent }
    func operationQueue(for s: NSFilePromiseProvider) -> OperationQueue { sozSirasi }
    func filePromiseProvider(_ s: NSFilePromiseProvider, writePromiseTo u: URL, completionHandler c: @escaping (Error?) -> Void) {
        let y = (s as! Soz).yol; yaz("Çıkarılıyor: \((y as NSString).lastPathComponent)")
        do { try is_.sync { try depo.cikar(y, hedef: u) }; c(nil) } catch { c(error); DispatchQueue.main.async { self.uyar(error) } }
        DispatchQueue.main.async { self.yenile() }
    }
}

@main struct Giris {
    static func main() { let u = Uygulama(); NSApplication.shared.delegate = u; NSApp.setActivationPolicy(.regular); withExtendedLifetime(u) { NSApp.run() } }
}
