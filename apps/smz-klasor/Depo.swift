// Synax SMZ App deposu: her öğe ayrı sıkıştırılır; böylece tek dosya, tümünü açmadan görülür ve çıkarılır.
import Compression
import CryptoKit
import Foundation

struct Kayit: Codable {
    enum Tur: String, Codable { case klasor, dosya, paket, bag }
    enum Yontem: String, Codable { case yok, ham, lzma, smz, aa }
    var id = UUID().uuidString
    var yol: String
    var tur: Tur
    var boy: Int64 = 0, saklanan: Int64 = 0, yontem = Yontem.yok, ozet = ""
    var izin: UInt16 = 0o644, tarih = Date(), ekler: [String: Data] = [:], hedef = ""
    var ad: String { (yol as NSString).lastPathComponent }
    var ust: String { (yol as NSString).deletingLastPathComponent }
}

struct Hata: LocalizedError { let errorDescription: String?; init(_ s: String) { errorDescription = s } }

final class Depo {
    let kok: URL, smz: URL
    private(set) var kayitlar: [Kayit] = []
    private let fm = FileManager.default, kilit: Int32
    private var dizin: URL { kok.appendingPathComponent("icerik.json") }
    private var veri: URL { kok.appendingPathComponent("veri") }

    init(kok: URL, smz: URL) throws {
        (self.kok, self.smz) = (kok, smz); umask(0o077)  // kasa, geçici dosyalar ve çıkarılırken yazılanlar yalnız sahibine açık
        try fm.createDirectory(at: kok.appendingPathComponent("veri"), withIntermediateDirectories: true)
        // Bağ olan "veri", temizliği başka bir klasöre yöneltirdi
        for a in ["veri", "icerik.json", "kilit"] where (try? fm.destinationOfSymbolicLink(atPath: kok.appendingPathComponent(a).path)) != nil { throw Hata("Kasadaki “\(a)” bir bağ; açılmadı.") }
        for u in [kok, kok.appendingPathComponent("veri")] { try fm.setAttributes([.posixPermissions: 0o700], ofItemAtPath: u.path) }
        kilit = open(kok.appendingPathComponent("kilit").path, O_CREAT | O_RDWR, 0o600)
        guard kilit >= 0, flock(kilit, LOCK_EX | LOCK_NB) == 0 else { throw Hata("Bu SMZ klasörü zaten açık veya yazılamıyor.") }
        let artik = Set(try fm.contentsOfDirectory(atPath: veri.path).filter { !$0.hasPrefix(".") })
        if fm.fileExists(atPath: dizin.path) {
            do { kayitlar = try JSONDecoder().decode([Kayit].self, from: Data(contentsOf: dizin)) }
            catch { throw Hata("İçerik listesi okunamadı. Hiçbir şey değiştirilmedi: \(dizin.path)") }
            // Kimlikler dosya adıdır; dışarıdan gelen bir kasa bunlarla başka yerleri gösteremesin
            guard kayitlar.allSatisfy({ UUID(uuidString: $0.id) != nil && (0...(1 << 50)).contains($0.boy) && (0...(1 << 50)).contains($0.saklanan) && ($0.yontem != .smz || $0.boy <= 1_000_000) && ($0.yontem != .aa || !["", ".", ".."].contains($0.hedef) && !$0.hedef.contains("/") && !$0.hedef.contains("\0")) }) else { throw Hata("İçerik listesi geçersiz. Hiçbir şey değiştirilmedi: \(dizin.path)") }
            // Yarıda kalan eklemenin sahipsiz parçaları
            for a in artik.subtracting(kayitlar.map(\.id)) where UUID(uuidString: a) != nil { try? fm.removeItem(at: veri.appendingPathComponent(a)) }
        } else if !artik.isEmpty { throw Hata("İçerik listesi kayıp ama veri duruyor. Hiçbir şey değiştirilmedi: \(kok.path)") }
    }
    deinit { close(kilit) }

    private func kaydet(_ yeni: [Kayit]) throws { try JSONEncoder().encode(yeni).write(to: dizin, options: .atomic); kayitlar = yeni }
    func icindekiler(_ klasor: String) -> [Kayit] {
        kayitlar.filter { $0.ust == klasor }.sorted { ($0.tur == .klasor ? 0 : 1, $0.ad.lowercased()) < ($1.tur == .klasor ? 0 : 1, $1.ad.lowercased()) }
    }
    private func alt(_ yol: String) -> [Kayit] { kayitlar.filter { $0.yol == yol || $0.yol.hasPrefix(yol + "/") } }
    func boylar(_ yol: String?) -> (Int64, Int64) {
        (yol.map(alt) ?? kayitlar).reduce((0, 0)) { ($0.0 &+ $1.boy, $0.1 &+ $1.saklanan) }
    }

    static func bosAd(_ ad: String, _ dolu: (String) -> Bool) -> String {
        if !dolu(ad) { return ad }
        let n = ad as NSString, uz = n.pathExtension.isEmpty ? "" : "." + n.pathExtension
        return (2...).lazy.map { "\(n.deletingPathExtension) \($0)\(uz)" }.first { !dolu($0) }!
    }

    // MARK: ekleme
    /// Öğeyi sıkıştırır, geri açıp karşılaştırır, sonra listeye yazar. Özgüne dokunmaz.
    func ekle(_ kaynak: URL, klasor: String = "", paketMi: (URL) -> Bool, durum: (String) -> Void = { _ in }) throws {
        let k = kaynak.resolvingSymlinksInPath().path, d = kok.resolvingSymlinksInPath().path
        if d == k || d.hasPrefix(k + "/") || k.hasPrefix(d + "/") { throw Hata("SMZ klasörü kendi içine konamaz.") }
        let ad = Depo.bosAd(kaynak.lastPathComponent) { a in self.kayitlar.contains { $0.yol == (klasor.isEmpty ? a : klasor + "/" + a) } }
        var yeni: [Kayit] = []
        do {
            try topla(kaynak, klasor.isEmpty ? ad : klasor + "/" + ad, paketMi, durum, &yeni)
            try kaydet(kayitlar + yeni)
        } catch { for y in yeni { try? fm.removeItem(at: blob(y)) }; throw error }
    }

    private func topla(_ u: URL, _ yol: String, _ paketMi: (URL) -> Bool, _ durum: (String) -> Void, _ o: inout [Kayit]) throws {
        let oz = try fm.attributesOfItem(atPath: u.path), tip = oz[.type] as? FileAttributeType
        var k = Kayit(yol: yol, tur: .dosya)
        k.izin = (oz[.posixPermissions] as? NSNumber)?.uint16Value ?? 0o644; k.tarih = oz[.modificationDate] as? Date ?? Date(); k.ekler = Depo.ekOku(u)
        durum(k.ad)
        switch tip {
        case FileAttributeType.typeSymbolicLink:
            k.tur = .bag; k.hedef = try fm.destinationOfSymbolicLink(atPath: u.path); o.append(k)
        case FileAttributeType.typeDirectory where !paketMi(u):
            k.tur = .klasor; o.append(k)
            for a in try fm.contentsOfDirectory(atPath: u.path).sorted() where a != ".DS_Store" { try topla(u.appendingPathComponent(a), yol + "/" + a, paketMi, durum, &o) }
        case FileAttributeType.typeDirectory, FileAttributeType.typeRegular:
            if tip == .typeDirectory { k.tur = .paket; k.boy = boyut(u) } else { k.boy = (oz[.size] as? NSNumber)?.int64Value ?? 0 }
            o.append(k)  // hata olursa parçası da temizlensin
            try yaz(u, &o[o.count - 1])
            if try fm.attributesOfItem(atPath: u.path)[.modificationDate] as? Date != k.tarih { throw Hata("“\(k.ad)” eklenirken değişti; eklenmedi.") }
        default: throw Hata("“\(k.ad)” desteklenmeyen bir dosya türü.")
        }
    }

    private func blob(_ k: Kayit) -> URL { veri.appendingPathComponent(k.id) }
    private func boyut(_ u: URL) -> Int64 {
        (fm.enumerator(at: u, includingPropertiesForKeys: [.fileSizeKey])?.allObjects as? [URL] ?? []).reduce(0) { $0 + Int64((try? $1.resourceValues(forKeys: [.fileSizeKey]).fileSize) ?? 0) }
    }

    private func yaz(_ u: URL, _ k: inout Kayit) throws {
        let b = blob(k)
        if k.tur == .paket || k.boy > 200_000_000 {  // bağlar, imzalar ve büyük dosyalar: Apple Archive akışı
            k.yontem = .aa
            try kos("/usr/bin/aa", "archive", "-a", "lzma", "-include-field", "xat", "-d", u.deletingLastPathComponent().path, "-include-path", u.lastPathComponent, "-o", b.path)
            try gecici { g in
                try kos("/usr/bin/aa", "extract", "-d", g.path, "-i", b.path)
                guard fm.contentsEqual(atPath: u.path, andPath: g.appendingPathComponent(u.lastPathComponent).path) else { throw Hata("“\(u.lastPathComponent)” doğrulanamadı; eklenmedi.") }
            }
            k.hedef = u.lastPathComponent  // arşivin içindeki ad
        } else {
            let ham = try Data(contentsOf: u, options: .mappedIfSafe); k.ozet = Depo.ozet(ham); k.yontem = .ham
            var en = ham
            let ornek = ham.prefix(1 << 20) as NSData  // JPEG, MP4, ZIP gibi zaten sıkışık veriyle vakit harcama
            if ham.count > 64, let s = try? ornek.compressed(using: .lzma), Double(s.length) < 0.97 * Double(ornek.length) {
                if let l = try? (ham as NSData).compressed(using: .lzma), l.length < en.count { en = l as Data; k.yontem = .lzma }
                // shortcut: SMZ ~0,1 MB/sn; daha büyük metinde beklemek kazanca değmez. Motor hızlanınca yükselt.
                if ham.count <= 1_000_000, String(data: ham, encoding: .utf8) != nil {
                    try gecici { g in
                        let v = g.appendingPathComponent("v"), a = g.appendingPathComponent("a"); try ham.write(to: v)
                        try kos(smz.path, "paketle", a.path, v.path); let s = try Data(contentsOf: a)
                        if s.count < en.count { en = s; k.yontem = .smz }
                    }
                }
            }
            try en.write(to: b); _ = try oku(k)
        }
        k.saklanan = (try fm.attributesOfItem(atPath: b.path)[.size] as? NSNumber)?.int64Value ?? 0
    }

    // MARK: okuma
    private func oku(_ k: Kayit) throws -> Data {
        // shortcut: bellekte açılır; Windows/Linux sürümünün eklediği daha büyük dosyalar gerekirse diske akıtılmalı
        if k.boy > 200_000_000 { throw Hata("“\(k.ad)” bu sürüm için çok büyük; Windows veya Linux sürümünde çıkarın.") }
        let b = try Data(contentsOf: blob(k), options: .mappedIfSafe); var ham = b
        if k.yontem == .lzma {  // parça parça: sıkıştırma bombası belleği doldurmadan durur
            var i = 0; ham = Data()
            let f = try InputFilter(.decompress, using: .lzma) { n -> Data? in let p = b[(b.startIndex + i)..<(b.startIndex + min(i + n, b.count))]; i += p.count; return p.isEmpty ? nil : p }
            while let p = try f.readData(ofLength: 1 << 20), !p.isEmpty { ham += p; if ham.count > k.boy { throw Hata("“\(k.ad)” bozulmuş; beklenenden büyük.") } }
        }
        if k.yontem == .smz { try gecici { g in
            // Başlıktaki açık boy (4. bayttan 6 bayt) = dosya + 12 baytlık kayıt başı; motor çalışmadan denetlenir
            guard b.count > 10, b.dropFirst(4).prefix(6).reversed().reduce(0, { $0 << 8 | Int64($1) }) == k.boy + 12 else { throw Hata("“\(k.ad)” bozulmuş; boyutu tutmuyor.") }
            try kos(smz.path, "ac", blob(k).path, g.path); let v = g.appendingPathComponent("v")
            guard (try fm.attributesOfItem(atPath: v.path)[.size] as? NSNumber)?.int64Value == k.boy else { throw Hata("“\(k.ad)” bozulmuş; boyutu tutmuyor.") }; ham = try Data(contentsOf: v) } }
        guard ham.count == k.boy, Depo.ozet(ham) == k.ozet else { throw Hata("“\(k.ad)” bozulmuş; sağlama tutmuyor.") }
        return ham
    }

    /// Öğeyi (klasörse içindekilerle) hedefe yazar. Var olanın üzerine yazmaz.
    func cikar(_ yol: String, hedef: URL) throws {
        guard let k = kayitlar.first(where: { $0.yol == yol }) else { throw Hata("Öğe bulunamadı.") }
        if (try? fm.attributesOfItem(atPath: hedef.path)) != nil { throw Hata("“\(hedef.lastPathComponent)” zaten var.") }
        switch k.tur {
        case .bag: try fm.createSymbolicLink(atPath: hedef.path, withDestinationPath: k.hedef); return
        case .klasor:
            try fm.createDirectory(at: hedef, withIntermediateDirectories: false)
            for a in icindekiler(yol) { try cikar(a.yol, hedef: hedef.appendingPathComponent(a.ad)) }
        case .dosya, .paket:
            if k.yontem == .aa {
                // Hedefin yanında aç: aynı diskte taşımak anlıktır ve yarım öğe görünmez.
                let g = hedef.deletingLastPathComponent().appendingPathComponent(".smz-" + UUID().uuidString)
                try fm.createDirectory(at: g, withIntermediateDirectories: false); defer { try? fm.removeItem(at: g) }
                try kos("/usr/bin/aa", "extract", "-d", g.path, "-i", blob(k).path) { self.boyut(g) > k.boy + 16_000_000 }
                let c = g.appendingPathComponent(k.hedef); try Depo.ekYaz(k.ekler, c); try fm.moveItem(at: c, to: hedef)
                return
            }
            try oku(k).write(to: hedef, options: .atomic)
        }
        do { try Depo.ekYaz(k.ekler, hedef) } catch { try? fm.removeItem(at: hedef); throw error }
        try fm.setAttributes([.posixPermissions: NSNumber(value: k.izin), .modificationDate: k.tarih], ofItemAtPath: hedef.path)
    }

    // MARK: standart ZIP
    /// ZIP'in içindekileri, ZIP'in adını taşıyan bir klasör olarak ekler. ZIP'e dokunmaz.
    func zipAl(_ u: URL, klasor: String, paketMi: (URL) -> Bool, durum: (String) -> Void = { _ in }) throws {
        try gecici { g in
            let d = g.appendingPathComponent(u.deletingPathExtension().lastPathComponent); try fm.createDirectory(at: d, withIntermediateDirectories: false)
            let bosYer = { (try? self.fm.attributesOfFileSystem(forPath: g.path)[.systemFreeSize] as? NSNumber)?.int64Value ?? 0 }, sinir = bosYer() / 2  // ZIP bombası diski doldurmasın
            try kos("/usr/bin/ditto", "-x", "-k", "--noqtn", u.path, d.path) { bosYer() < sinir }
            // İnternetten inen ZIP'in işareti içindekilere de geçsin
            if let iz = Depo.ekOku(u)[Depo.karantina] { for a in fm.enumerator(at: d, includingPropertiesForKeys: nil)?.allObjects as? [URL] ?? [] where (try? fm.destinationOfSymbolicLink(atPath: a.path)) == nil {
                let izin = try fm.attributesOfItem(atPath: a.path)[.posixPermissions] as? NSNumber ?? 0o600  // salt okunur dosyaya işaret yazılamaz
                try fm.setAttributes([.posixPermissions: izin.uint16Value | 0o200], ofItemAtPath: a.path); try Depo.ekYaz([Depo.karantina: iz], a); try fm.setAttributes([.posixPermissions: izin], ofItemAtPath: a.path)
            } }
            try ekle(d, klasor: klasor, paketMi: paketMi, durum: durum)
        }
    }
    /// Öğeleri her bilgisayarın açabildiği ZIP olarak yazar.
    func zipVer(_ yollar: [String], hedef: URL) throws {
        try gecici { g in
            let d = g.appendingPathComponent("d"), z = g.appendingPathComponent("z.zip"); try fm.createDirectory(at: d, withIntermediateDirectories: false)
            for y in yollar { try cikar(y, hedef: d.appendingPathComponent((y as NSString).lastPathComponent)) }
            try kos("/usr/bin/ditto", "-c", "-k", "--sequesterRsrc", d.path, z.path)
            // En kısıtlayıcı işaret: kullanıcının onayladığını söyleyen 0x40 biti taşımayan varsa o
            let izler = yollar.flatMap(alt).compactMap { $0.ekler[Depo.karantina] }
            if let iz = izler.first(where: { (Int(String(decoding: $0.prefix { $0 != 59 }, as: UTF8.self), radix: 16) ?? 0) & 0x40 == 0 }) ?? izler.first { try Depo.ekYaz([Depo.karantina: iz], z) }
            if fm.fileExists(atPath: hedef.path) { _ = try fm.replaceItemAt(hedef, withItemAt: z) } else { try fm.moveItem(at: z, to: hedef) }
        }
    }

    func sil(_ yollar: [String]) throws {
        let giden = Set(yollar.flatMap(alt).map(\.id)), eski = kayitlar
        try kaydet(eski.filter { !giden.contains($0.id) })
        for k in eski where giden.contains(k.id) { try? fm.removeItem(at: blob(k)) }
    }

    // MARK: yardımcılar
    static func ozet(_ d: Data) -> String { SHA256.hash(data: d).map { String(format: "%02x", $0) }.joined() }
    private func gecici(_ is_: (URL) throws -> Void) throws {
        let g = fm.temporaryDirectory.appendingPathComponent("smz-" + UUID().uuidString)
        try fm.createDirectory(at: g, withIntermediateDirectories: true); defer { try? fm.removeItem(at: g) }; try is_(g)
    }
    /// `asti` çalışma sürerken yoklanır; doğruysa iş durdurulur (açılınca beklenenden büyüyen arşiv).
    private func kos(_ yol: String, _ arg: String..., asti: (() -> Bool)? = nil) throws {
        let p = Process(), h = Pipe(); p.executableURL = URL(fileURLWithPath: yol); p.arguments = arg; p.standardError = h; p.standardOutput = FileHandle.nullDevice
        try p.run()
        if let asti { while p.isRunning { if asti() { p.terminate(); p.waitUntilExit(); throw Hata("Arşiv beklenenden büyük; durduruldu.") }; usleep(100_000) }; if asti() { throw Hata("Arşiv beklenenden büyük; durduruldu.") } }
        let e = h.fileHandleForReading.readDataToEndOfFile(); p.waitUntilExit()
        if p.terminationStatus != 0 { throw Hata("Sıkıştırma aracı durdu: " + String(decoding: e.prefix(400), as: UTF8.self)) }
    }
    /// Finder etiketleri, yorumlar, karantina bilgisi, kaynak çatalı
    static func ekOku(_ u: URL) -> [String: Data] {
        let n = listxattr(u.path, nil, 0, XATTR_NOFOLLOW); guard n > 0 else { return [:] }
        var b = [CChar](repeating: 0, count: n); let m = listxattr(u.path, &b, n, XATTR_NOFOLLOW); guard m > 0 else { return [:] }
        var s: [String: Data] = [:]
        for ad in b.prefix(m).split(separator: 0).map({ String(decoding: $0.map { UInt8(bitPattern: $0) }, as: UTF8.self) }) {
            let c = getxattr(u.path, ad, nil, 0, 0, XATTR_NOFOLLOW); guard c >= 0 else { continue }
            var d = Data(count: c); let r = d.withUnsafeMutableBytes { getxattr(u.path, ad, $0.baseAddress, c, 0, XATTR_NOFOLLOW) }
            if r == c { s[ad] = d }
        }
        return s
    }
    static let karantina = "com.apple.quarantine"
    static func ekYaz(_ e: [String: Data], _ u: URL) throws {
        for (a, d) in e where d.withUnsafeBytes({ setxattr(u.path, a, $0.baseAddress, d.count, 0, XATTR_NOFOLLOW) }) != 0 && a == karantina {  // internetten inen dosya, Gatekeeper denetimini atlatarak çıkmasın
            throw Hata("“\(u.lastPathComponent)” için güvenlik işareti geri yazılamadı; çıkarılmadı.") }
    }
}
