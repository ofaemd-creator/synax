# SYNAX Agent Office (VS Code Extension)

**SYNAX Agent Office**, Visual Studio Code ve Antigravity IDE içinde çalışan **gerçek, çoklu-ajanlı (5 uzman ajan) otonom çalışma ofisidir** — sadece görsel değil; doğrudan çalışma alanınızdaki dosyaları okur, arar, cerrahi diff ile düzenler ve terminalde gerçek test/derleme komutlarını çalıştırır.

## 5 Uzman Ajan
1. **Mimar (`architect`)** — Proje ağacını tarar, mimari ve adım adım görev planı çıkarır.
2. **Kodlayıcı (`coder`)** — Dosyaları okur, cerrahi `edit_file` / `write_file` ile gerçek kod yazar (VS Code diff + onaylı uygulama).
3. **Testçi (`tester`)** — `run_command` ile gerçek test ve lint komutlarını çalıştırır, çıktıları doğrular.
4. **Güvenlik (`security`)** — Kod ve değişiklikleri OWASP, gizli anahtar sızıntısı ve hata yönetimi açısından denetler.
5. **Araştırmacı (`researcher`)** — SYNAX Core 2.0'ın 923 beceri kütüphanesi ve resmi mevzuat/SUT bilgi tabanıyla ekibe domain rehberliği sağlar.

## Kullanım
- Sol aktivite çubuğundaki **SYNAX Agent Office** simgesine tıklayın veya `⌘⇧⌥O` ile tam ekran ofisi açın.
- Tek bir ajanın masasına tıklayıp doğrudan görev verin ya da **Takım Görevi Başlat** ile 4 aşamalı otonom boru hattını (Mimar → Kodlayıcı → Güvenlik → Testçi) çalıştırın.
