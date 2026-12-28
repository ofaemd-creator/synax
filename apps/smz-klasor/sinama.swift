import Foundation
@main struct Sinama {
    static func bekle(_ x: Bool, _ s: String) { if !x { print("BAŞARISIZ:", s); exit(1) } }
    static func patlar(_ s: String, _ f: () throws -> Void) { do { try f(); print("BAŞARISIZ (hata beklenirdi):", s); exit(1) } catch {} }
    static func main() throws {
        let fm = FileManager.default, g = fm.temporaryDirectory.appendingPathComponent("smz-sinama-" + UUID().uuidString), smz = URL(fileURLWithPath: CommandLine.arguments[1])
        defer { try? fm.removeItem(at: g) }
        let d = g.appendingPathComponent("Ders Notları"); let kok = g.appendingPathComponent("depo")
        for a in ["alt/boş", "Ufak.app/Contents/MacOS"] { try fm.createDirectory(at: d.appendingPathComponent(a), withIntermediateDirectories: true) }
        let metin = String(repeating: "Şok, dokuların yetersiz perfüzyonudur; önce sıvı verilir.\n", count: 200)
        try metin.write(to: d.appendingPathComponent("şok.txt"), atomically: true, encoding: .utf8)
        try Data((0..<9000).map { _ in UInt8.random(in: 0...255) }).write(to: d.appendingPathComponent("alt/rastgele.bin"))
        try Data(repeating: 7, count: 2_000_000).write(to: d.appendingPathComponent("alt/tekrar.bin")); try Data().write(to: d.appendingPathComponent("sıfır"))
        try "#!/bin/sh\n".write(to: d.appendingPathComponent("Ufak.app/Contents/MacOS/x"), atomically: true, encoding: .utf8)
        try fm.setAttributes([.posixPermissions: 0o755], ofItemAtPath: d.appendingPathComponent("Ufak.app/Contents/MacOS/x").path)
        try "salt".write(to: d.appendingPathComponent("salt.txt"), atomically: true, encoding: .utf8); try fm.setAttributes([.posixPermissions: 0o444], ofItemAtPath: d.appendingPathComponent("salt.txt").path)
        try fm.createSymbolicLink(atPath: d.appendingPathComponent("bağ").path, withDestinationPath: "şok.txt")
        let q = "com.apple.quarantine", iz = Data("0083;5f5e1000;Safari;".utf8), ic = "Ufak.app/Contents/MacOS/x"
        try Depo.ekYaz(["com.ornek.etiket": Data("kırmızı".utf8), q: iz], d.appendingPathComponent("şok.txt"))
        try Depo.ekYaz([q: Data("00c3;5f5e1000;Safari;".utf8)], d.appendingPathComponent("alt/rastgele.bin"))  // onaylanmış; ZIP yine de onaysız işaret almalı
        for a in ["Ufak.app", ic] { try Depo.ekYaz([q: iz], d.appendingPathComponent(a)) }
        let tarih = Date(timeIntervalSince1970: 1_600_000_000); try fm.setAttributes([.modificationDate: tarih, .posixPermissions: 0o600], ofItemAtPath: d.appendingPathComponent("şok.txt").path)
        let paket = { (u: URL) in u.pathExtension == "app" }
        var s: Depo? = try Depo(kok: kok, smz: smz)
        patlar("ikinci açılış") { _ = try Depo(kok: kok, smz: smz) }
        try s!.ekle(d, paketMi: paket); try s!.ekle(d.appendingPathComponent("şok.txt"), klasor: "Ders Notları", paketMi: paket)
        patlar("kendi içine") { try s!.ekle(g, paketMi: paket) }
        let yarim = UUID().uuidString; s = nil; try Data("artık".utf8).write(to: kok.appendingPathComponent("veri/" + yarim)); s = try Depo(kok: kok, smz: smz)
        bekle(!fm.fileExists(atPath: kok.appendingPathComponent("veri/" + yarim).path), "sahipsiz parça")
        let y = Dictionary(uniqueKeysWithValues: s!.kayitlar.map { ($0.ad, $0) })
        bekle(y["şok.txt"]?.yontem == .smz && y["rastgele.bin"]?.yontem == .ham && y["tekrar.bin"]?.yontem == .lzma && y["Ufak.app"]?.yontem == .aa, "yöntemler \(s!.kayitlar.map { ($0.ad, $0.yontem) })")
        bekle(y["şok 2.txt"] != nil, "ad çakışması")
        try s!.sil(["Ders Notları/şok 2.txt"])
        let c = g.appendingPathComponent("çıktı"); try s!.cikar("Ders Notları", hedef: c)
        bekle(fm.contentsEqual(atPath: d.path, andPath: c.path), "çıkan aynı değil")
        let o = try fm.attributesOfItem(atPath: c.appendingPathComponent("şok.txt").path)
        bekle(o[.modificationDate] as? Date == tarih && (o[.posixPermissions] as? NSNumber)?.intValue == 0o600 && Depo.ekOku(c.appendingPathComponent("şok.txt"))["com.ornek.etiket"] == Data("kırmızı".utf8), "öznitelik")
        bekle(fm.isExecutableFile(atPath: c.appendingPathComponent("Ufak.app/Contents/MacOS/x").path), "çalıştırma izni")
        for a in ["şok.txt", "Ufak.app", ic] { bekle(Depo.ekOku(c.appendingPathComponent(a))[q] != nil, "karantina işareti: " + a) }
        for a in ["", "veri", "icerik.json", "kilit", "veri/" + y["şok.txt"]!.id, "veri/" + y["Ufak.app"]!.id] {
            let m = (try fm.attributesOfItem(atPath: kok.appendingPathComponent(a).path)[.posixPermissions] as? NSNumber)!.intValue; bekle(m & 0o077 == 0, "kasa izni \(a) \(String(m, radix: 8))")
        }
        let zip = g.appendingPathComponent("Paylaş.zip"); try s!.zipVer(["Ders Notları"], hedef: zip); bekle(Depo.ekOku(zip)[q].map { !String(decoding: $0, as: UTF8.self).hasPrefix("00c") } == true, "verilen ZIP karantina"); try s!.zipAl(zip, klasor: "", paketMi: paket)
        try s!.cikar("Paylaş/Ders Notları", hedef: g.appendingPathComponent("zipten")); bekle(fm.contentsEqual(atPath: d.path, andPath: g.appendingPathComponent("zipten").path), "ZIP gidiş dönüş"); bekle(Depo.ekOku(g.appendingPathComponent("zipten/alt/tekrar.bin"))[q] != nil, "ZIP karantina"); try s!.sil(["Paylaş"])
        patlar("üzerine yazma") { try s!.cikar("Ders Notları", hedef: c) }
        let b = kok.appendingPathComponent("veri/" + y["rastgele.bin"]!.id); var v = try Data(contentsOf: b); v[5] ^= 1; try v.write(to: b)
        patlar("bozuk parça") { try s!.cikar("Ders Notları/alt/rastgele.bin", hedef: g.appendingPathComponent("z")) }
        s = nil; let j = kok.appendingPathComponent("icerik.json"); let duz = try String(contentsOf: j, encoding: .utf8)
        try duz.replacingOccurrences(of: y["rastgele.bin"]!.id, with: "../x").write(to: j, atomically: true, encoding: .utf8); patlar("kaçan kimlik") { _ = try Depo(kok: kok, smz: smz) }
        let tek = y["tekrar.bin"]!; try duz.replacingOccurrences(of: "\"boy\":\(tek.boy)", with: "\"boy\":1000").write(to: j, atomically: true, encoding: .utf8)
        s = try Depo(kok: kok, smz: smz); bekle(s!.kayitlar.contains { $0.id == tek.id && $0.boy == 1000 }, "bomba sınaması boş")
        do { try s!.cikar(tek.yol, hedef: g.appendingPathComponent("bomba")); bekle(false, "bomba") } catch { bekle(error.localizedDescription.contains("beklenenden büyük"), "bomba: \(error)") }; s = nil
        try duz.replacingOccurrences(of: "\"boy\":\(tek.boy)", with: "\"boy\":\(Int64.max)").write(to: j, atomically: true, encoding: .utf8); patlar("taşan boyut") { _ = try Depo(kok: kok, smz: smz) }
        try duz.replacingOccurrences(of: "\"hedef\":\"Ufak.app\"", with: "\"hedef\":\"..\"").write(to: j, atomically: true, encoding: .utf8)
        bekle(try String(contentsOf: j, encoding: .utf8) != duz, "hedef sınaması boş"); patlar("kaçan hedef") { _ = try Depo(kok: kok, smz: smz) }
        let bagli = g.appendingPathComponent("bagli"); try fm.createDirectory(at: bagli, withIntermediateDirectories: true)
        try fm.createSymbolicLink(at: bagli.appendingPathComponent("veri"), withDestinationURL: d); patlar("bağ olan veri") { _ = try Depo(kok: bagli, smz: smz) }
        try Data("bozuk".utf8).write(to: j)
        patlar("bozuk liste") { _ = try Depo(kok: kok, smz: smz) }
        try fm.removeItem(at: j); patlar("kayıp liste") { _ = try Depo(kok: kok, smz: smz) }
        bekle(fm.fileExists(atPath: b.path), "veri korunmalıydı"); print("DEPO TESTLERİ GEÇTİ")
    }
}
