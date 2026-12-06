# OVNEX Blockchain — Tehdit Modeli
**Belge:** `docs/security/THREAT_MODEL.md`  
**Sürüm:** 1.0  
**Tarih:** Aralık 2026  
**Durum:** YÜRÜRLÜKTE

---

## Yönetici Özeti

OVNEX (OVNX), RandomX CPU-mineable bir CryptoNote/Zephyr türevi Layer-1 blockchain'dir.
Bu belge üç bağımsız tehdit sınıfını analiz eder:

| Tehdit Sınıfı | Önem | Zaman Çerçevesi |
|---|---|---|
| A) Operasyonel Güvenlik | KRİTİK | Şimdi |
| B) İletişim Güvenliği | YÜKSEK | Şimdi |
| C) Zincir Üzerindeki Kriptografi (PQC) | ARAŞTIRMA | 2027+ |

---

## A) Operasyonel Güvenlik Tehditleri

### A1 — Tek Nokta Riski (Single Point of Failure)
**Risk:** Mainnet zinciri tek sunucuda çalışıyorsa sunucu arızası zinciri durdurur.

**Mevcut Durum (Aralık 2026):**
- Instabox: h=3937, ANA node — dış portlar kısıtlı, peers=0
- Azure: erişim kesintili, önceden ana node idi
- AlwaysData: RAM kısıtı nedeniyle node çalıştırılamıyor
- Daytona: geçici/test ortamı

**Azaltma:**
- [x] Zincir yedeği alındı: `blockchain_backup/data.mdb` (SHA256: 02AE4EBF...F07, 6.5MB)
- [ ] İkinci kalıcı node gerekli (açık portlu VPS)
- [ ] Blockchain export scripti otomasyonu

### A2 — Kurucu Özel Anahtarı Riski
**Risk:** Kurucu ve dev-fee cüzdanı (`WtTSWh...`) özel anahtarının ele geçirilmesi.

**Mevcut Durum:**
- 25 kelimelik seed `GIZLI_KURUCU_CUZDAN_SEED.txt` dosyasında yerel PC'de saklanıyor
- Bu dosya `.gitignore`'da tanımlı, git history'de hiç görünmemiş ✅
- Ancak önceki oturumlarda terminal ekranında kısmen görüntülenmiş olabilir

**ÖNEMLİ UYARI:**
Daha önce herhangi bir terminal ekranında, AI bağlamında veya log dosyasında
kurucu özel anahtarı materyali görüntülendiyse, bu materyal potansiyel olarak
ele geçirilmiş sayılmalıdır. Dosya silme kesin güvence sağlamaz — SSD snapshot'ları
ve yedekler eski veriyi içerebilir.

**Azaltma:**
- Seed'i fiziksel kağıda saklayın
- Digital depolama: şifreli air-gapped cihaz
- Dev-fee adresi konsensüse gömülüdür — rotasyon için hard fork gerekir
- Kısa vadeli plan: fonları soğuk cüzdana taşıyın (konsensüs değişikliği olmadan adres aynı kalır)

### A3 — RPC Erişim Güvenliği
**Risk:** Açık RPC endpoint'lerine yetkisiz erişim.

**Mevcut Durum:**
- Instabox node: `--restricted-rpc` ile çalışıyor ✅
- Dış portlar filtrelenmiş (Docker bridge) — dışarıdan erişilemiyor ✅
- Hostinger API: `explorer_search.php`, `update_stats.php` API key korumalı ✅

### A4 — Tedarik Zinciri Riski
**Risk:** Derleme sürecinde veya bağımlılıklarda backdoor.

**Mevcut Durum:**
- GitHub Actions ile deterministik derleme ✅
- Electron app.asar içeriği `npx asar list` ile doğrulanabilir ✅
- npm bağımlılıkları: `npm audit` ile denetlenmeli
- SHA256SUMS.txt imzasız binary dağıtımı — kod imzalama yok (Windows SmartScreen uyarısı)

**Azaltma:**
- Action adımlarını commit SHA ile pinle (sürüm etiketi yerine)
- npm audit kritik bulgularını düzelt
- Kod imzalama sertifikası alınması planlanıyor

---

## B) İletişim Güvenliği Tehditleri

### B1 — P2P Ağ İletişimi
**Risk:** Zincir mesajlarının izlenmesi veya manipülasyonu.

**Mevcut Durum:**
- P2P bağlantı şifrelenmemiş (Monero/Zephyr tabanlı protokol)
- NAT arkasındaki node'lar arası bağlantı sorunu (peers=0)

### B2 — RPC ve API İletişimi
**Durum:**
- `ovnex.io` HTTPS ✅
- Hostinger SSH: port 65002, parola tabanlı (anahtar tabanlıya geçiş önerilir)
- Instabox SSH: anahtar tabanlı ✅

### B3 — Cüzdan-API İletişimi
**Durum:**
- Desktop wallet: `ovnex.io/api/*` HTTPS ✅
- Chrome Extension: `ovnex.io/api/*` HTTPS ✅
- Bakiye API: sadece public adres gönderiliyor (view key gönderilmiyor) ✅

---

## C) Zincir Üzerindeki Kriptografi — PQC Tehdit Analizi

> **ÖNEMLİ UYARI:** OVNEX mainnet **henüz kuantum korumalı değildir**.
> Bu bölüm araştırma amaçlıdır. "Quantum-Ready Roadmap" etiketi kullanılır;
> "quantum-proof", "kırılamaz" veya "hacklenemez" iddiaları asla yapılmamalıdır.

### C1 — Güvenli Kalan Algoritmalar

| Algoritma | Kullanım | Kuantum Sonrası Durum |
|---|---|---|
| Keccak-256 | Blok hash, adres checksum | GÜVENLI (Grover: 2^128 efektif) |
| AES-256-GCM | Cüzdan vault şifrelemesi | GÜVENLI (Grover: 2^128 efektif) |
| SHA-256 | Çeşitli hash operasyonları | GÜVENLI |
| Argon2id/scrypt | Parola türetme | GÜVENLI |

**Not:** Grover algoritması simetrik şifreleme için teorik anahtar boyutunu yarıya indirir.
AES-256, efektif 128-bit güvenlik sağlamaya devam eder — bu yeterlidir.

### C2 — Risk Altındaki Algoritmalar

| Algoritma | Kullanım | Risk |
|---|---|---|
| Curve25519/Ed25519 | Spend/view anahtar çiftleri | KRİTİK: Shor ile kırılabilir |
| CLSAG (Ring Signature) | İşlem imzalama | KRİTİK: Harcama anahtarından türetilir |
| CryptoNote adres formatı | Public spend+view key gömülü | YÜKSEK: Adres public key'i ifşa eder |

**OVNEX Adres Riski Detayı:**
Bir OVNEX adresi (`WtTSWh...`) public spend key'i düz metin olarak içerir.
Kriptografik açıdan yeterince güçlü bir kuantum bilgisayarına sahip saldırgan,
bu public key'den private spend key'i Shor algoritmasıyla türetebilir ve
o adresteki tüm fonları süpürebilir.

### C3 — Harvest Now, Decrypt Later (HNDL)
**Risk:** Saldırganlar bugün zincir verilerini (adresler, işlemler) toplayıp,
gelecekte yeterli kuantum kapasitesine ulaştıklarında çözebilir.

Bu risk şimdiden başlıyor — public key'ler blockchain üzerinde kalıcı.
Geçiş ertelenmemelidir.

### C4 — Mevcut NIST PQC Standartları (2024)
- **ML-KEM (FIPS 203):** Anahtar kapsülleme/şifreleme — imza algoritması DEĞİLDİR
- **ML-DSA (FIPS 204, Dilithium):** Dijital imza
- **SLH-DSA (FIPS 205, SPHINCS+):** Hash tabanlı dijital imza

**ÖNEMLİ:** PQC-TLS (sunucu iletişimi) zincir üzerindeki imzaları korumaz.
Ed25519 harcama anahtarları ve CLSAG imzaları ayrı bir PQC geçişi gerektirir.

---

## Öncelik Sıralaması

### P0 — Hemen
- [ ] Kurucu seed fiziksel kağıt yedek — dijital kopyaları güvenli yok et
- [x] Blockchain yedeği alındı (data.mdb, 6.5MB)
- [ ] İkinci kalıcı node — açık portlu VPS gerekli
- [ ] npm audit kritik bulguları

### P1 — Kısa Vadeli (1-4 Hafta)
- [ ] Hostinger cron panel üzerinden PHP pusher aktivasyonu
- [ ] AlwaysData: RAM sorunu çözümü veya başka node ortamı
- [ ] API proxy endpoint (CORS destekli, cüzdanlar için)
- [ ] Instabox exclusive-node config güncellemesi

### P2 — Orta Vadeli (Q1 2027)
- [ ] PQC araştırma: `docs/security/PQC_ROADMAP.md` takip
- [ ] Testnet PQC prototip branch
- [ ] Kod imzalama sertifikası
- [ ] Bağımsız güvenlik denetimi planlaması

---

*Bu belge proje sahibi tarafından incelenmeli ve onaylanmalıdır.*
*Fon transferi veya konsensüs değişikliği için ayrıca açık onay gerekir.*
