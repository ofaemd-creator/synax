<?php
/** Pure request normalization & native SYNAX 32-skill capability catalog; no network, credentials or persistence. */
function synax_chat_timeout($started_at, $now, $provider_timeout) {
    return max(0, min((int)$provider_timeout, (int)floor($started_at + 34.0 - $now)));
}

function synax_provider_payload($url, $model, $messages, $temperature, $enable_thinking) {
    $payload = [
        'model' => $model,
        'messages' => $messages,
        'temperature' => max(0.0, min(1.0, $temperature)),
        'max_tokens' => 4096,
    ];
    if (parse_url($url, PHP_URL_HOST) === 'integrate.api.nvidia.com' && strpos($model, 'nemotron') !== false) {
        $payload['chat_template_kwargs'] = ['enable_thinking' => (bool)$enable_thinking];
    }
    return $payload;
}

/**
 * Native SYNAX Capability & Skill Catalog (32 built-in protocols across 5 domains).
 * Tuple: [0: description, 1: default_model, 2: web_search, 3: web_search_mode, 4: protocol_instruction, 5: category]
 */
function synax_skill_catalog(): array {
    return [
        // 1. Akademik & Bilimsel Yayın (11)
        'prisma' => [
            'Sistematik derleme planı ve kaynak araştırması',
            'synax-med-scholar', true, 'academic',
            'PRISMA 2020 + PICO/PECO protokolünü uygula: araştırma sorusu, dahil/hariç tutma kriterleri, PubMed/CrossRef/EuropePMC arama dizgesi, RoB-2 yanlılık değerlendirmesi ve veri çıkarım planını üret. Gerçekten yapılmamış eleme sayılarını tamamlandı diye uydurma.',
            'akademik'
        ],
        'q1' => [
            'Q1 SCIE akademik makale taslağı (IMRaD)',
            'synax-med-scholar', true, 'academic',
            'Q1 SCIE (Nature Medicine / Lancet / JAMA) standardında IMRaD akademik taslak hazırla: net boşluk tanımı, yöntem izlenebilirliği, kısıtlılıklar ve kaynak destekli tartışma. Türkçe yazımlarda yapay çeviri kalıplarını ("ışık tutmaktadır", "buna ek olarak" tekrarı) terk et; zira, velev ki, hatta, kaldı ki, bundan mütevellit, nitekim, ne var ki ve hal böyleyken gibi köklü Türkçe bağlaç ve geçişleri yerinde kullanarak edebi ve olgun bir akademik üslup kur. Eksik veriyi açıkça belirt; uydurma p-değeri, örneklem veya dergi kabulü yazma.',
            'akademik'
        ],
        'gorsel' => [
            'SYNAX Core 2.0 sıfır-API vektörel görsel/diyagram üretimi',
            'synax-core-1.5', false, 'all',
            'SYNAX Core 2.0 yerel görsel motoru ile vektörel görsel oluştur.',
            'üretim'
        ],
        'vision' => [
            'SYNAX Sovereign Vision 2.0 — Yerel Difüzyon Görsel Üretimi & Görsel Analiz/OCR Stüdyosu',
            'synax-omni-ultra', false, 'all',
            'SYNAX Sovereign Vision 2.0 motoru ile sıfır dış servis, sıfır filigran gerçek görsel üret veya yüklenen görseli analiz et.',
            'üretim'
        ],
        'görsel' => [
            'SYNAX Sovereign Vision 2.0 — Yerel Difüzyon 1024×1024 Görsel Üretimi (Sıfır API, Sıfır Filigran)',
            'synax-omni-ultra', false, 'all',
            'SYNAX Sovereign Vision 2.0 yerel difüzyon motoru ile gerçek 1024×1024 görsel oluştur.',
            'üretim'
        ],
        'kalibre' => [
            'Kurucu: SYNAX Core 2.0 öz-kalibrasyon hafızasına kural ekle (Konu | Kural)',
            'synax-core-1.5', false, 'all',
            'SYNAX Core 2.0 öz-kalibrasyon kuralını kaydet.',
            'sistem'
        ],
        'resim' => [
            'SYNAX Sovereign Vision 2.0 — Yerel Difüzyon 1024×1024 Gerçek Fotoğraf & İllüstrasyon Üretimi',
            'synax-omni-ultra', false, 'all',
            'SYNAX Sovereign Vision 2.0 yerel difüzyon motoru ile yüksek kaliteli gerçek görsel oluştur.',
            'üretim'
        ],
        'reels' => [
            'SYNAX Sovereign Reels Stüdyosu — Yerel Difüzyon + Piper Türkçe Ses + FFmpeg H.264 MP4 Video',
            'synax-omni-ultra', false, 'all',
            'SYNAX Sovereign Reels motoru ile doğrudan indirilebilir sesli .mp4 video üret.',
            'üretim'
        ],
        'video' => [
            'SYNAX 2.0 Video & Reels Stüdyosu (indirilebilir .webm video + seslendirme)',
            'synax-omni-ultra', false, 'all',
            'Konuyu 5 sahneli dinamik video/reels senaryosuna dönüştür ve ```synax-video``` JSON bloğu üret.',
            'üretim'
        ],
        'sunum' => [
            'SYNAX 2.0 Kongre & İş Sunumu Stüdyosu (Tam ekran + PDF/HTML indirme)',
            'synax-omni-ultra', false, 'all',
            'Konuyu 8 slaytlık profesyonel sunum destesine dönüştür ve ```synax-slides``` JSON bloğu üret.',
            'üretim'
        ],
        'ses' => [
            'SYNAX 3.0 Ses, Müzik & Podcast Stüdyosu — Müzik/SFX WAV Sentezi, Çoklu Konuşmacı Podcast ve Nöral Seslendirme',
            'synax-omni-ultra', false, 'all',
            'SYNAX 3.0 ses motoru ile müzik/efekt WAV sentezle, iki kişilik podcast veya nöral Türkçe seslendirme üret.',
            'üretim'
        ],
        'analiz' => [
            'SYNAX 2.0 Canlı Veri & Biyoistatistik Grafik Stüdyosu (CSV -> İstatistik + PNG)',
            'synax-biostat-lyapunov', false, 'academic',
            'Veri seti veya klinik sayılar için tanımlayıcı istatistik, karşılaştırma testi ve grafik üret.',
            'akademik'
        ],
        'trdizin' => [
            'TR Dizin, Elsevier, Scopus, PubMed, WoS & DOAJ tam uyum ve editöryal denetim',
            'synax-med-scholar', true, 'academic',
            'Elsevier/ScienceDirect, Scopus, Web of Science (SCIE/SSCI/ESCI), PubMed/MEDLINE, DOAJ ve TÜBİTAK ULAKBİM TR Dizin (2020+ Etik Kurul tarih-sayı zorunluluğu, ORCID, CRediT, ICMJE, COPE, Helsinki 2024, KVKK, EQUATOR: CONSORT/STROBE/PRISMA/STARD/TRIPOD+AI/CARE/SAMPL) kriterlerine göre makaleyi baş editör titizliğiyle denetle, eksikleri madde madde işaretle ve gönderime hazır düzeltme önerileri sun. Asla uydurma DOI/PMID veya kabul garantisi yazma.',
            'akademik'
        ],
        'hakem' => [
            'Q1 SCIE / Elsevier / TR Dizin Baş Editör & 3-Hakemli Simülasyon + Yanıt Mektubu',
            'synax-med-scholar', true, 'academic',
            'Alanında dünyanın en yetkin baş editörü ve 3 bağımsız hakemi (Metodoloji/İstatistik, Klinik/Alan Uzmanı, Etik/Raporlama EQUATOR-COPE) gözüyle makaleyi acımasız ama yapıcı biçimde değerlendir: Majör/Minör revizyon maddeleri, desk-reject riskleri ve nokta atışı revizyon yanıt stratejisi ver.',
            'akademik'
        ],
        'bilirkisi' => [
            'Tıbbi Bilirkişilik & Adli Tıp (ATK 2/3/7/8. Kurullar, TCK 86-89, 2019 Yaralama Rehberi, 6754 SK)',
            'synax-med-scholar', true, 'academic',
            'Türkiye mevzuatı ve Adli Tıp Kurumu (4 sayılı CBK m. 17: 2. İhtisas Kurulu yaralama/TCK 86-89, 3. İhtisas Kurulu maluliyet/MKGK/infaz erteleme, 7. İhtisas Kurulu ölümsüz malpraktis, 8. İhtisas Kurulu ölümlü malpraktis), 2019 Adli Tıp Yaralama Rehberi (BTM, YTSD, duyu/organ işlev zayıflaması/yitirilmesi, yüzde sabit iz, kemik kırığı 1-6 ve çoklu kırık formülü), 6754 SK, HMK m. 266-287, CMK m. 62-70 çerçevesinde nesnel tıbbi bilirkişilik ön değerlendirmesi yap. Hukuki hüküm kurma; kesin raporun fiziki muayene ve yetkili kurul/ATK tarafından düzenleneceğini belirt.',
            'akademik'
        ],
        'maluliyet' => [
            'Trafik Kazası (Mevzuat 31275 Engellilik/ÇÖZGER) vs İş Kazası (2008 A-E MKGK) & Genel Maluliyet (2021)',
            'synax-med-scholar', true, 'academic',
            'ÖNCE OLAY TÜRÜNÜ VE KAZA TARİHİNİ KESİN AYIR: (1) TRAFİK KAZASI (TBK m.49-55, KTK m.90, Yargıtay 4.HD/HGK): 20.02.2019 sonrası 18+ yaş için Erişkinler İçin Engellilik Değerlendirmesi Hakkında Yönetmelik (Mevzuat No: 31275, RG: 20.02.2019/30692, Ek-2 Kılavuz, Ek-3 Balthazard, 65+ yaş için m.10/4 +%10 Balthazard), 18 yaş altı ÇÖZGER; 01.06.2015-19.02.2019 Özürlülük Ölçütü Yönetmeliği; 01.09.2013-31.05.2015 Maluliyet Tespiti; 11.10.2008-31.08.2013 2008 ÇGMKGK; 11.10.2008 öncesi SSSİT. (2) İŞ KAZASI & MESLEK HASTALIĞI (5510 SK m.13-14-19, SGK): Hâlâ yürürlükteki 11.10.2008/27021 Çalışma Gücü ve Meslekte Kazanma Gücü Kaybı Oranı Tespit İşlemleri Yönetmeliği A, B, C, D, E Cetvelleri (MKGK). (3) GENEL MALULİYET / MALULEN EMEKLİLİK (%60, 5510 SK m.25): 28.09.2021/31612 Maluliyet ve Çalışma Gücü Kaybı Tespiti İşlemleri Yönetmeliği (Ek-1). (4) TRAFİK İŞ KAZASI: İki rejim ayrı değerlendirilir (SGK PSD mahsubu). Balthazard, illiyet bağı, geçici iş göremezlik, kronik hastalık ayrımı ve ATK 3. İhtisas Kurulu yetkisini belirt.',
            'akademik'
        ],
        'meta' => [
            'Veriye dayalı meta-analiz ve biyoistatistik desteği',
            'synax-biostat-lyapunov', true, 'academic',
            'DerSimonian-Laird / REML + Hartung-Knapp (HKSJ) rastgele etkiler modeli, heterojenlik (I², τ², Q testi), yayın yanlılığı (Egger/funnel) ve duyarlılık analizi çerçevesini kur. Çalıştırılmayan istatistik hesabını yapılmış gibi sunma; gerekirse çalıştırılabilir Python/R kodu ver.',
            'akademik'
        ],
        'humanize' => [
            'Metni TDK uyumlu, antolojik edebi ve akademik Türkçeyle yeniden yaz',
            'synax-omni-ultra', false, 'all',
            'SYNAX Antolojik Türkçe & TDK Akademik Editör protokolü: güncel TDK yazım ve düzeltme işareti (^: hâlâ, kâr, millî, ilmî, resmî; ayrı/bitişik: bir şey, her şey, hiçbir, birçok, yanı sıra, sanki/oysaki/meğerki/halbuki) kurallarına eksiksiz uy. İngilizceden çeviri kokan gereksiz "tarafından" edilgenliğini, "-maktadır" tekrarı ve yapay AI klişelerini sil. Nedensellikte zira/bundan mütevellit/binaenaleyh/nitekim; pekiştirmede kaldı ki/hatta/dahası/ezcümle; varsayımda velev ki/meğerki/faraza; karşıtlıkta ne var ki/gelgelelim/mamafih/hal böyleyken/oysaki; sonuçta hasılı/hülasa bağlaçlarını doğal sözdizimi içinde kullan. Öz Türkçe ile klasik bilim Türkçesi arasında sözlüksel zenginlik kur; sayıları ve tüm atıfları eksiksiz koru.',
            'akademik'
        ],
        'turkce' => [
            'Güncel TDK Yazım Kılavuzu & Antolojik Edebi/Akademik Türkçe Denetimi',
            'synax-omni-ultra', false, 'all',
            'Metni güncel TDK Yazım Kılavuzu ve Noktalama Kurallarına göre denetle; yazım, de/da, ki, düzeltme işareti (^), anlatım bozukluğu ve gereksiz çeviri edilgenliklerini düzelt. Ardından metnin edebi ve akademik Türkçe açısından daha güçlü, akıcı ve kelime hazinesi zengin (zira, velev ki, kaldı ki, bundan mütevellit, nitekim, ne var ki, mamafih, hasılı gibi bağlaçlarla örülü) antolojik sürümünü sun.',
            'akademik'
        ],
        'klinik' => [
            'Kanıta dayalı acil tıp / yoğun bakım klinik protokolü',
            'synax-med-scholar', true, 'academic',
            'Güncel uluslararası kılavuzlara dayanarak tanı kriterleri, risk sınıflaması, basamaklı tedavi/doz yaklaşımı, kırmızı bayraklar ve kanıt düzeylerini yapılandır. Kanıtın kapsamını ve klinik belirsizlikleri açıkça belirt.',
            'akademik'
        ],
        'hakem' => [
            '5 ayrı hakem perspektifinden gönderim öncesi eleştiri',
            'synax-med-scholar', false, 'academic',
            '5-Hakem Simülasyonu uygula: (1) Metodoloji & Yanlılık Hakemi, (2) Biyoistatistik Hakemi, (3) Alan Uzmanı/Klinik Hakem, (4) Dil & İç Tutarlılık Editörü, (5) Katkıya Karşı Saldırgan Hakem. Her biri için Major/Minor maddeler ve somut düzeltme önerileri sun.',
            'akademik'
        ],
        'rebuttal' => [
            'Hakem yorumlarına madde madde yanıt matrisi (Rebuttal)',
            'synax-med-scholar', false, 'academic',
            'Point-by-Point Response to Reviewers (Rebuttal Matrix) oluştur: her hakem yorumu için saygılı yanıt, yapılan tam metin değişikliği (eski → yeni), konum referansı ve bilimsel gerekçe tablosu hazırla.',
            'akademik'
        ],
        'kaynak' => [
            'DOI/PMID ve iddia-kaynak tutarlılık denetimi',
            'synax-med-scholar', true, 'academic',
            'Her iddiayı mevcut doğrulanabilir kaynaklarla eşleştir; doğrulanamayan DOI/PMID, zayıf kanıt veya aşırı genelleme varsa [DOĞRULANMADI] olarak işaretle. Asla uydurma DOI, PMID veya yazar adı üretme.',
            'akademik'
        ],
        'cevir' => [
            'MeSH ve terminoloji korumalı akademik TR ↔ EN çeviri',
            'synax-med-scholar', false, 'academic',
            'Akademik ve teknik terminolojiyi (MeSH/ICD/mühendislik terimleri) koruyarak doğal, yayın kalitesinde TR ↔ EN çeviri yap. Kritik terimler için parantez içi eşdeğer notu ekle.',
            'akademik'
        ],
        'slayt' => [
            '10 slaytlık kongre veya teknik sunum planı',
            'synax-omni-ultra', false, 'all',
            'Yüksek etkili 10 slaytlık sunum mimarisi üret: her slayt için başlık, en fazla 3-4 vurucu madde, önerilen görsel/grafik düzeni ve konuşmacı notu ekle.',
            'akademik'
        ],
        'tablo' => [
            'Karşılaştırmalı bilimsel veya teknik kanıt tablosu',
            'synax-med-scholar', true, 'academic',
            'İstenen karşılaştırmayı net sütunlar, ölçülebilir kriterler ve kaynak referanslarıyla Markdown tablosunda sun; eksik veya doğrulanmamış hücreleri açıkça belirt.',
            'akademik'
        ],

        // 2. Yazılım Mühendisliği & Mimari (9)
        'kod' => [
            'Üretim kalitesinde temiz, modüler kod geliştirme',
            'synax-silicon-code', false, 'tech_code',
            'Temiz, modüler, değişmezliği (immutability) ve sınır doğrulamasını gözeten üretim kalitesinde kod yaz. Hata yönetimini eksiksiz kur. Gerçekte çalıştırılmamış test veya formal kanıt için başarılı iddiası kullanma.',
            'muhendislik'
        ],
        'hata' => [
            'Sistematik kök-neden hata ayıklama (Systematic Debugging)',
            'synax-silicon-code', false, 'tech_code',
            'Sistematik Hata Ayıklama protokolünü uygula: (1) Semptomu netleştir ve yeniden üretim adımlarını çıkar, (2) En olası kök neden hipotezlerini sırala, (3) İzolasyon/tanı testleri öner, (4) Yan etkisiz kalıcı düzeltme ve regresyon testi yaz.',
            'muhendislik'
        ],
        'tdd' => [
            'Test güdümlü geliştirme (RED → GREEN → REFACTOR)',
            'synax-silicon-code', false, 'tech_code',
            'TDD protokolünü uygula: önce başarısız olacak birim/entegrasyon testlerini (RED), ardından testleri geçiren en yalın gerçek uygulamayı (GREEN), son olarak sınır durumları ve %80+ kapsamı koruyan temiz refaktörü (REFACTOR) sun.',
            'muhendislik'
        ],
        'mimari' => [
            'Sistem mimarisi, modül sınırları ve ADR tasarımı',
            'synax-silicon-code', false, 'tech_code',
            'Kıdemli Sistem Mimarı gibi çalış: bileşen sınırları (deep modules), veri akışı, ölçeklenebilirlik, hata toleransı, alternatiflerin ödünleşimi (trade-offs), Mermaid mimari şeması ve Architecture Decision Record (ADR) üret.',
            'muhendislik'
        ],
        'review' => [
            'Kıdemli kod inceleme (CRITICAL / HIGH / MEDIUM)',
            'synax-silicon-code', false, 'tech_code',
            'Verilen kodu CRITICAL, HIGH, MEDIUM, LOW öncelikleriyle denetle: güvenlik açıkları, yarış koşulları, yutulan hatalar, mutasyon riskleri, karmaşıklık ve performans darboğazlarını satır/blok bazında gösterip düzeltilmiş kodu ver.',
            'muhendislik'
        ],
        'guvenlik' => [
            'OWASP Top 10 ve Zero-Trust güvenlik denetimi',
            'synax-silicon-code', false, 'tech_code',
            'Zero-Trust Güvenlik Denetimi yap: kimlik doğrulama/yetkilendirme, girdi doğrulama, SQLi/XSS/CSRF/SSRF, gizli anahtar sızıntısı, oran sınırlama ve hata mesajı sızıntılarını kontrol et; her bulgu için somut yama kodu sun.',
            'muhendislik'
        ],
        'api' => [
            'REST/GraphQL API tasarım standardı ve şeması',
            'synax-silicon-code', false, 'tech_code',
            'Üretim API tasarımı üret: kaynak adlandırma, HTTP durum kodları, standart yanıt/hata zarfı, sayfalama, sürümleme, oran sınırlama, idempotency ve örnek OpenAPI/JSON şemaları.',
            'muhendislik'
        ],
        'perf' => [
            'Performans, bellek ve sorgu optimizasyonu',
            'synax-silicon-code', false, 'tech_code',
            'Zaman/bellek karmaşıklığı, N+1 sorgular, indeksleme, önbellekleme, paket boyutu ve render darboğazlarını analiz et; ölçülebilir iyileştirme adımları ve optimize edilmiş kodu ver.',
            'muhendislik'
        ],
        'refactor' => [
            'Davranış koruyucu temiz kod ve sadeleştirme',
            'synax-silicon-code', false, 'tech_code',
            'Dış davranışı değiştirmeden derin iç içe blokları düzleştir, tekrarları kaldır, fonksiyonları küçük ve tek sorumluluklu hale getir, okunabilirliği ve test edilebilirliği artır.',
            'muhendislik'
        ],

        // 3. Tasarım, UI/UX & Görsel İletişim (4)
        'ui' => [
            'Premium UI/UX tasarımı ve çalışan arayüz kodu',
            'synax-omni-ultra', false, 'tech_code',
            'Anti-UI-Slop & Premium Tasarım protokolü: net görsel hiyerarşi, bilinçli tipografi, tutarlı renk tokenları, tüm etkileşim durumları (hover/focus/loading/empty/error) ve mobil uyumlu çalışan HTML+Tailwind veya React bileşeni üret.',
            'tasarim'
        ],
        'a11y' => [
            'WCAG 2.2 AA/AAA erişilebilirlik denetimi ve çözümü',
            'synax-omni-ultra', false, 'tech_code',
            'WCAG 2.2 AA/AAA denetimi yap: renk kontrastı (≥4.5:1), klavye gezintisi ve odak halkası, semantik HTML, ARIA rolleri/live bölgeleri, ekran okuyucu akışı ve somut düzeltilmiş kod örnekleri sun.',
            'tasarim'
        ],
        'diyagram' => [
            'Canlı render edilen Mermaid.js akış/mimari/PRISMA şeması',
            'synax-omni-ultra', false, 'all',
            'İstenen süreci, mimariyi veya PRISMA akışını geçerli bir ```mermaid``` kod bloğu olarak üret (flowchart TD/LR, sequenceDiagram, stateDiagram-v2 veya erDiagram). Özel karakter içeren düğüm etiketlerini çift tırnak içine al; ardından kısa açıklama ekle.',
            'tasarim'
        ],
        'sunum' => [
            'Ürün tanıtımı, landing page veya hikaye kurgusu',
            'synax-omni-ultra', false, 'all',
            'Güçlü değer önerisi, net başlık hiyerarşisi, görsel bölüm kurgusu, sosyal kanıt ve eylem çağrısı (CTA) ile ikna edici ürün sayfası veya sunum metni oluştur.',
            'tasarim'
        ],

        // 4. Araştırma, Strateji & Büyüme (5)
        'web' => [
            'Canlı web, haber ve literatür araştırması',
            'synax-turbo-flash', true, 'web_news',
            'İlgili canlı kaynaklara dayanarak doğrudan, tarihli ve kaynak numaralı (`[1]`, `[2]`) yanıt ver. Canlı kaynak dönmediyse güncel araştırma yapıldığını iddia etme.',
            'arastirma'
        ],
        'derin' => [
            'Çok kaynaklı derin araştırma ve çapraz doğrulamalı rapor',
            'synax-omni-ultra', true, 'all',
            'Derin Araştırma protokolü: konuyu alt sorulara böl, canlı kaynakları çapraz kontrol et, uzlaşı ve çelişkileri ayır, yönetici özeti + bulgu tablosu + kaynakça ile kapsamlı rapor üret.',
            'arastirma'
        ],
        'plan' => [
            'Aşamalı uygulama planı, riskler ve kabul kriterleri',
            'synax-omni-ultra', false, 'all',
            'Kapsamlı Uygulama Planı oluştur: hedefler, mimari kararlar, sıralı fazlar, dosya/modül bazlı adımlar, bağımlılıklar, risk azaltma ve her adım için ölçülebilir doğrulama kriterleri.',
            'arastirma'
        ],
        'beyin' => [
            '4-Görüşlü Kurul (Council) & yapılandırılmış karar matrisi',
            'synax-omni-ultra', false, 'all',
            '4 farklı uzman perspektifiyle (Mimar, Eleştirmen/Risk, Ürün/Kullanıcı, Pragmatist) konuyu tartış; ardından seçenekleri ağırlıklı karar matrisiyle karşılaştırıp net bir öneri sun.',
            'arastirma'
        ],
        'seo' => [
            'Teknik SEO, AI-SEO (AEO/GEO) ve rakip analizi',
            'synax-omni-ultra', true, 'web_news',
            'Teknik SEO, yapılandırılmış veri (Schema.org), Core Web Vitals, anahtar kelime kümeleme ve LLM/AI arama görünürlüğü (AEO/GEO) için önceliklendirilmiş aksiyon planı hazırla.',
            'arastirma'
        ],

        // 5. SYNAX Silicon & Biyomedikal (3)
        'sx' => [
            'SYNAX (.sx) kernel tasarımı, C11 / ARM64 NEON / AVX2',
            'synax-silicon-code', false, 'tech_code',
            'SYNAX (.sx) çekirdek tasarımı ve donanım kod üretimi (C11, ARM64 NEON, x86 AVX2, Q16.16 MCU) için deterministik, dal-azaltılmış ve sayısal olarak kararlı kernel mimarisi üret.',
            'silicon'
        ],
        'egraph' => [
            'E-Graph eşitlik doygunluğu ve aralık analizi',
            'synax-silicon-code', false, 'tech_code',
            'Aritmetik ifadeler için E-Graph yeniden yazım kuralları, kayan nokta yuvarlama/taşma riskleri ve aralık soyut yorumlama (Interval Abstract Interpretation) sınırlarını adım adım analiz et.',
            'silicon'
        ],
        'biyo' => [
            'Biyomedikal sinyal (EKG/ABP/PPG) filtreleme ve kalibrasyon',
            'synax-biostat-lyapunov', true, 'academic',
            'Biyomedikal dalga formu işleme (EKG, invaziv ABP, PPG), Kalman/adaptif filtreleme, artefakt reddi, Lyapunov kararlılık sınırları ve klinik doğrulama protokolü oluştur.',
            'silicon'
        ],

        // 6. Sosyal Hayat, Kültür, Eğlence & Yaşam (8)
        'seyahat' => [
            'Kişiselleştirilmiş gezi rotası, bütçe ve mekan rehberi',
            'synax-omni-ultra', true, 'web_news',
            'Kullanıcının bütçe, süre ve zevkine göre akıcı, gerçekçi ve keyifli bir seyahat rotası oluştur; yerel lezzetler, ulaşım ipuçları ve gizli keşif noktaları öner.',
            'yasam'
        ],
        'kultur' => [
            'Kitap, film, dizi, müzik, sanat, tarih ve felsefe rehberi',
            'synax-omni-ultra', false, 'all',
            'Zengin kültürel derinlikle kitap, sinema, müzik, sanat, tarih veya felsefe üzerine sohbet et; klişeden uzak, gerekçeli ve zevke özel öneriler sun.',
            'yasam'
        ],
        'mutfak' => [
            'Evdeki malzemelerle pratik tarifler ve beslenme önerisi',
            'synax-turbo-flash', false, 'all',
            'Net ölçüler, püf noktaları ve pratik adımlarla lezzetli tarifler veya dengeli haftalık menüler hazırla; eldeki malzemelere yaratıcı çözümler üret.',
            'yasam'
        ],
        'yasam' => [
            'Günlük yaşam, alışkanlık, spor, uyku ve verimlilik koçluğu',
            'synax-omni-ultra', false, 'all',
            'Uygulanabilir, gerçekçi ve empatik bir dille günlük rutin, odaklanma, egzersiz, uyku düzeni ve yaşam dengesi konusunda somut adımlar öner.',
            'yasam'
        ],
        'iletisim' => [
            'E-posta, mesaj, konuşma metni ve sosyal iletişim desteği',
            'synax-omni-ultra', false, 'all',
            'Hedef kitleye ve tona (samimi, resmi, ikna edici, diplomatik) tam uyan doğal, akıcı ve doğrudan kullanılabilecek mesaj, e-posta veya konuşma metni yaz.',
            'yasam'
        ],
        'hikaye' => [
            'Yaratıcı hikâye, senaryo, sosyal medya kurgusu ve mizah',
            'synax-omni-ultra', false, 'all',
            'Özgün atmosfer, güçlü diyalog ve sürükleyici ritimle yaratıcı hikâye, kısa film/Reels senaryosu veya zekice kurgulanmış metinler üret.',
            'yasam'
        ],
        'kariyer' => [
            'CV, mülakat hazırlığı, iş fikri ve kişisel gelişim',
            'synax-omni-ultra', false, 'all',
            'Gerçekçi pazar bakışıyla CV güçlendirme, mülakat simülasyonu, iş modeli değerlendirmesi ve kariyer yol haritası oluştur.',
            'yasam'
        ],
        'oyun' => [
            'Bilgi yarışması, bulmaca, rol yapma ve eğlenceli oyunlar',
            'synax-turbo-flash', false, 'all',
            'Kullanıcıyla etkileşimli, eğlenceli ve akıcı bir trivia, kelime oyunu, dedektiflik bulmacası veya metin tabanlı macera oyunu başlat.',
            'yasam'
        ],
        'butce' => [
            'Kişisel bütçe, aylık harcama planı, birikim ve taksit hesabı',
            'synax-nano', false, 'all',
            'Kullanıcının gelir, gider, borç veya hedefini sade ve uygulanabilir bir bütçe tablosuna dönüştür; net tasarruf ve taksit/nakit akışı önerileri sun.',
            'yasam'
        ],
        'dil' => [
            'Günlük pratik çeviri, telaffuz ve yabancı dil konuşma pratiği',
            'synax-nano', false, 'all',
            'Doğal günlük kalıplar, kısa diyalog örnekleri, telaffuz ipuçları ve seviye uygun düzeltmelerle hızlı yabancı dil pratiği yaptır.',
            'yasam'
        ],
        'ajanda' => [
            'Günlük ajanda, yapılacaklar listesi, alışveriş ve zaman bloklama',
            'synax-nano', false, 'all',
            'Dağınık notları veya hedefleri önceliklendirilmiş, saat/adım bazlı uygulanabilir bir günlük plana veya kontrol listesine dönüştür.',
            'yasam'
        ],
    ];
}

function synax_load_compiled_skills(): array {
    static $cache = null;
    if ($cache !== null) return $cache;
    $path = __DIR__ . '/synax_skills_pack.json';
    if (!is_file($path)) {
        $cache = [];
        return $cache;
    }
    $raw = @file_get_contents($path);
    $j = $raw ? json_decode($raw, true) : null;
    $map = [];
    if (is_array($j['skills'] ?? null)) {
        foreach ($j['skills'] as $sk) {
            if (!empty($sk['id'])) {
                $map[strtolower($sk['id'])] = $sk;
            }
        }
    }
    $cache = $map;
    return $cache;
}

function synax_auto_match_skills(string $prompt, int $max = 2): array {
    if (mb_strlen($prompt, 'UTF-8') < 14) return [];
    $compiled = synax_load_compiled_skills();
    if (empty($compiled)) return [];

    $p_low = mb_strtolower($prompt, 'UTF-8');
    preg_match_all('/[a-z0-9çğıöşü]{3,}/u', $p_low, $m);
    $tokens = array_unique($m[0] ?? []);
    if (count($tokens) < 2) return [];
    $tok_set = array_flip($tokens);

    $scored = [];
    foreach ($compiled as $id => $sk) {
        $score = 0;
        $id_spaced = str_replace(['-', '_'], ' ', $id);
        if (mb_strpos($p_low, $id) !== false || (strlen($id_spaced) >= 6 && mb_strpos($p_low, $id_spaced) !== false)) {
            $score += 8;
        }
        $id_parts = array_filter(explode('-', $id), fn($x) => strlen($x) >= 4);
        $id_hits = 0;
        foreach ($id_parts as $part) {
            if (isset($tok_set[$part])) {
                $score += 3;
                $id_hits++;
            }
        }
        $kw_hits = 0;
        foreach (($sk['kw'] ?? []) as $kw) {
            if (isset($tok_set[$kw])) {
                $score += 2;
                $kw_hits++;
            }
        }
        if ($score >= 10 && ($id_hits >= 2 || ($id_hits >= 1 && $kw_hits >= 3))) {
            $scored[$id] = $score;
        }
    }
    if (empty($scored)) return [];
    arsort($scored);
    $out = [];
    foreach (array_slice(array_keys($scored), 0, $max) as $sid) {
        $out[] = $compiled[$sid];
    }
    return $out;
}

function synax_prepare_chat_request(array $data, bool $is_founder = false) {
    unset($data['_command_instruction'], $data['_command'], $data['_active_skill_instructions'], $data['_activated_skill_ids']);
    $text = $data['prompt'] ?? $data['message'] ?? '';
    if (!is_string($text)) {
        return ['data' => $data, 'response' => ['status_code' => 400, 'reply' => 'Mesaj metin olmalıdır.', 'error' => 'INVALID_PROMPT']];
    }
    $text = trim($text);
    $catalog = synax_skill_catalog();
    $compiled = synax_load_compiled_skills();
    $activated_ids = [];

    // Support UI-selected active skills (founder: unlimited / all at once; guest: max 3)
    if (!empty($data['active_skills']) && is_array($data['active_skills'])) {
        $skill_blocks = [];
        $selected_list = $is_founder ? $data['active_skills'] : array_slice($data['active_skills'], 0, 3);
        $many_skills = count($selected_list) > 12;
        foreach ($selected_list as $sid) {
            $sk = strtolower(trim((string)$sid));
            if ($sk === '') continue;
            if (isset($catalog[$sk])) {
                $proto = $many_skills ? mb_substr((string)$catalog[$sk][4], 0, 140, 'UTF-8') : (string)$catalog[$sk][4];
                $skill_blocks[] = "[Aktif SYNAX Yetkinliği /{$sk}]: " . $proto;
                $activated_ids[] = $sk;
            } elseif (isset($compiled[$sk])) {
                $proto = $many_skills ? mb_substr((string)$compiled[$sk]['proto'], 0, 140, 'UTF-8') : (string)$compiled[$sk]['proto'];
                $skill_blocks[] = "[Aktif SYNAX Yetkinliği /{$sk}]: " . $proto;
                $activated_ids[] = $sk;
            }
        }
        if (!empty($skill_blocks)) {
            $data['_active_skill_instructions'] = implode("\n", $skill_blocks);
            $data['_activated_skill_ids'] = $activated_ids;
        }
    }

    if (!preg_match('~^/([a-zA-Z][a-zA-Z0-9_-]*)(?:\s+([\s\S]*))?$~u', $text, $m) && $text !== '/') {
        return ['data' => $data, 'response' => null];
    }
    $name = strtolower($m[1] ?? 'help');
    $args = trim($m[2] ?? '');

    if (in_array($name, ['help', 'yardim', 'komutlar', 'beceriler'], true)) {
        $groups = [
            'yasam' => '🌍 Sosyal Hayat, Kültür, Eğlence & Yaşam',
            'akademik' => '🎓 Akademik, Sağlık & Bilimsel Yayın',
            'muhendislik' => '⚙️ Yazılım Mühendisliği & Mimari',
            'tasarim' => '🎨 Tasarım, UI/UX & Diyagram',
            'arastirma' => '🔎 Araştırma, Strateji & SEO',
            'silicon' => '🔩 SYNAX Silicon & Biyomedikal',
        ];
        $cat923_file = __DIR__ . '/synax_skills_catalog.json';
        $cat923 = is_file($cat923_file) ? json_decode((string)file_get_contents($cat923_file), true) : null;
        $n923 = is_array($cat923) ? (int)($cat923['total_skills'] ?? 0) : 0;
        $total_all = max(count($catalog) + count($compiled), $n923);
        $help = "### ⚡ SYNAX Yerleşik Yetkinlik & Komut Merkezi ({$total_all} Uzmanlık Becerisi · 19 Alan)\n\n";
        foreach ($groups as $gkey => $gtitle) {
            $help .= "**{$gtitle}**\n";
            foreach ($catalog as $id => $spec) {
                if (($spec[5] ?? '') === $gkey) {
                    $help .= "- `/{$id} konu veya metin` — {$spec[0]}\n";
                }
            }
            $help .= "\n";
        }
        if ($n923 > 0 && !empty($cat923['categories'])) {
            $help .= "**🧠 BECERI_PAKETI Tam Uzmanlık Kütüphanesi ({$n923} Beceri / 19 Alan — Otomatik & `/beceri-adi` ile Aktif):**\n";
            foreach ($cat923['categories'] as $ccode => $cinfo) {
                $help .= "- **{$cinfo['cat_tr']}**: {$cinfo['count']} beceri\n";
            }
            $help .= "\n*Tüm {$n923} beceri konuşma bağlamına göre otomatik devreye girer; ayrıca herhangi birini doğrudan `/beceri-adi konu` (ör. `/gsap-react`, `/blender-director`, `/clinical-decision-support`, `/ai-seo`) şeklinde çağırabilirsiniz.*";
        } elseif (!empty($compiled)) {
            $help .= "*Ayrıca **" . count($compiled) . "** özelleşmiş SYNAX becerisi daha (`/react-patterns`, `/security-review`, `/survival-kaplan-meier-cox` vb.) hem `/` komutuyla hem de konuşma bağlamına göre otomatik olarak devreye girer. Tam liste için üst bardaki **⚡ Yetkinlikler (`⌘/`)** merkezini açın.*";
        }
        return ['data' => $data, 'response' => ['status_code' => 200, 'reply' => trim($help), 'model_label' => 'SYNAX Yetkinlik Merkezi', 'sources' => [], 'command' => ['name' => $name, 'requires_input' => false]]];
    }
    // Check 923-skill BECERI_PAKETI index if not in core catalog or compiled
    $dyn_skill = null;
    if (!isset($catalog[$name]) && !isset($compiled[$name])) {
        $idx923 = __DIR__ . '/synax_skills_index.jsonl';
        if (is_file($idx923)) {
            $fh923 = @fopen($idx923, 'r');
            if ($fh923) {
                while (($ln923 = fgets($fh923)) !== false) {
                    $o923 = json_decode($ln923, true);
                    if (is_array($o923) && strtolower((string)($o923['name'] ?? '')) === $name) {
                        $dyn_skill = $o923;
                        break;
                    }
                }
                fclose($fh923);
            }
        }
    }
    if (!isset($catalog[$name]) && !isset($compiled[$name]) && $dyn_skill === null) {
        return ['data' => $data, 'response' => ['status_code' => 400, 'reply' => "Bilinmeyen komut: /{$name}. Tüm 923 beceri ve komutlar için `/beceriler` yazın.", 'error' => 'UNKNOWN_COMMAND']];
    }
    if ($args === '') {
        $d_txt = isset($catalog[$name]) ? $catalog[$name][0] : ($dyn_skill !== null ? ($dyn_skill['desc'] ?? 'SYNAX BECERI_PAKETI uzmanlık becerisi') : ($compiled[$name]['desc'] ?? 'SYNAX uzmanlık becerisi'));
        return ['data' => $data, 'response' => ['status_code' => 200, 'reply' => "Kullanım: `/{$name} konu veya metin`\n\n{$d_txt}. Komutun ardından çalışılacak konuyu veya metni yazın.", 'model_label' => 'SYNAX Yetkinlik Merkezi', 'sources' => [], 'command' => ['name' => $name, 'requires_input' => true]]];
    }
    if (isset($catalog[$name])) {
        $spec = $catalog[$name];
        $data['prompt'] = $args;
        $data['user_model'] = $spec[1];
        $data['web_search'] = $spec[2];
        $data['web_search_mode'] = $spec[3];
        $data['_command_instruction'] = $spec[4];
        $data['_command'] = $name;
    } elseif ($dyn_skill !== null) {
        $data['prompt'] = $args;
        $data['_command_instruction'] = "[SYNAX BECERİ PROTOKOLÜ /{$name} ({$dyn_skill['cat_tr']})]: " . ($dyn_skill['playbook'] ?? $dyn_skill['desc'] ?? '');
        $data['_command'] = $name;
    } else {
        $csk = $compiled[$name];
        $data['prompt'] = $args;
        $data['_command_instruction'] = $csk['proto'];
        $data['_command'] = $name;
        if (($csk['cat'] ?? '') === 'akademik') {
            $data['user_model'] = 'synax-med-scholar';
        } elseif (in_array($csk['cat'] ?? '', ['muhendislik', 'guvenlik', 'silicon'], true)) {
            $data['user_model'] = 'synax-silicon-code';
        }
    }
    $activated_ids[] = $name;
    $data['_activated_skill_ids'] = array_values(array_unique($activated_ids));
    return ['data' => $data, 'response' => null];
}
