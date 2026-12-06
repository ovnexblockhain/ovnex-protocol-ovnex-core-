# OVNEX Blockchain — Post-Quantum Cryptography (PQC) Yol Haritası
**Belge:** `docs/security/PQC_ROADMAP.md`  
**Sürüm:** 1.0  
**Tarih:** Aralık 2026  
**Durum:** ARAŞTIRMA AŞAMASI

---

> **DURUM UYARISI:** OVNEX mainnet **henüz kuantum korumalı değildir.**
> Bu belge dürüst bir yol haritasıdır — taahhüt değil, plan.
> Tarihler "planlanan" anlamındadır; garantili değildir.
>
> Kullanılabilecek etiket: `"Quantum-Ready Roadmap — STATUS: Research Phase"`
>
> Kullanılmaması gereken ifadeler: "quantum-proof", "kırılamaz", "%100 güvenli",
> "hacklenemez", "kuantuma karşı korumalı".

---

## Yeni Stratejik Vizyon

OVNEX'in amacı: **Yüksek Güvenlik + Kuantum Mekaniği Şifreleme** odaklı blockchain.
Bu vizyon iki paralel programla hayata geçirilir:

1. **Kuantum-Hazır Yol Haritası** — Dürüst, aşamalı PQC geçiş planı
2. **Operasyonel Sertleştirme** — Bugün uygulanabilen güvenlik önlemleri

---

## Kriptografi Envanteri

### Mevcut OVNEX Kriptografisi

| Bileşen | Algoritma | Kuantum Tehdidi |
|---|---|---|
| Blok hash | Keccak-256 (RandomX içinde) | Düşük (Grover 2^128) |
| Adres: spend anahtar çifti | Curve25519 / Ed25519 | **KRİTİK** (Shor) |
| Adres: view anahtar çifti | Curve25519 / Ed25519 | **KRİTİK** (Shor) |
| İşlem imzası | CLSAG (Ring Signature) | **KRİTİK** (spend key'den) |
| Key images | Ed25519 türevi | **KRİTİK** |
| Pedersen commitments | EC tabanlı | YÜKSEK |
| Range proofs | Bulletproofs | ARAŞTIRMA gerekli |
| Cüzdan vault | AES-256-GCM | Güvenli |
| Parola türetme | PBKDF2/Argon2id | Güvenli |
| Mnemonic checksum | Keccak-256 | Güvenli |
| TLS (web) | TLS 1.3 (ECDH) | ORTA (key exchange) |

---

## Üç Fazlı Geçiş Planı

---

### FAZ 1 — Araştırma & Temel (Aralık 2026 — DEVAM EDİYOR)

**Hedef:** Tehdit modelini anlamak, belgelemek, kullanıcıları bilgilendirmek.

**Tamamlananlar:**
- [x] `docs/security/THREAT_MODEL.md` oluşturuldu
- [x] `docs/security/PQC_ROADMAP.md` oluşturuldu
- [x] `quantum.html` sayfa tasarımı planlandı (bkz. FAZ 2)
- [x] Kullanıcı hijyeni uyarıları: seed kağıda, clipboard hijack koruması

**Devam Edenler:**
- [ ] Mevcut CLSAG/Ring Signature yapısının ayrıntılı analizi
- [ ] ML-DSA-87 imza boyutu analizi (imza: 4,627B, pubkey: 2,592B)
- [ ] Adres formatı alternatifleri:
  - (a) Adreste PQ anahtar commitment (hash) + ilk harcamada tam anahtar açıklaması
  - (b) Kompakt ML-DSA-65 (imza: 3,293B)
  - (c) PQ-only şema (tam geçiş, geriye dönük uyumsuzluk)
- [ ] @noble/post-quantum kütüphanesi değerlendirmesi
- [ ] Araştırma ortamı kurulumu

**STATUS: ARAŞTIRMA — mainnet henüz kuantum korumalı DEĞİL**

---

### FAZ 2 — Prototip & Testnet (Planlanan: Q1-Q2 2027)

**Hedef:** `pqc-hybrid` branch'inde çalışan prototip, testnet hard fork.

**Planlanan Teknik Çalışmalar:**

#### 2a — Araştırma Branch
```
git checkout -b pqc-hybrid
```
- C++ için: `liboqs` veya `PQClean` entegrasyonu (ML-DSA-87/65)
- JS/WASM için: `@noble/post-quantum` modülü
- Ed25519 + ML-DSA **hibrit imza** prototipi

#### 2b — Hibrit v2 Adres Formatı (Araştırma)
Mevcut adres: `netbyte(1B) + spend_pub(32B) + view_pub(32B) + checksum(4B)` → Base58
Problem: ML-DSA-87 public key 2,592 byte — Base58 adres çok uzun olur.

Araştırma seçenekleri:
1. **Commitment şeması:** Adreste `hash(ML-DSA_pubkey)` sakla, harcamada tam key aç
   (Zcash Bonsai benzeri yaklaşım)
2. **ML-DSA-65:** Daha küçük ama hâlâ büyük (1,952B pubkey)
3. **SLH-DSA:** Hash tabanlı, daha küçük imza ama yavaş
4. **FN-DSA (FALCON):** Daha kompakt ama implementasyon karmaşık

#### 2c — Testnet Hard Fork
- Yeni consensus kuralları testnet'te test edilecek
- Mevcut mainnet konsensüsüne hiçbir değişiklik yapılmaz
- Regtest ve testnet üzerinde tam E2E testi

**STATUS: PLANLANMIYOR — Araştırma tamamlanana kadar başlanmaz**

---

### FAZ 3 — Mainnet Hard Fork (Planlanan: 2027 H2)

**Ön Koşullar (hepsi tamamlanmalı):**
1. FAZ 2 testnet'te en az 3 ay sorunsuz çalışma
2. Bağımsız kriptografi denetimi (akademik veya profesyonel)
3. Topluluk bilgilendirmesi ve onayı
4. Legacy→Hibrit adres migrasyon aracı (view-key sweep)
5. Blok boyutu ve işlem ücreti analizinin tamamlanması

**Teknik Gereksinimler:**
- Blok boyutu: ML-DSA imzaları mevcut CLSAG'dan büyük → blok limiti gözden geçirilmeli
- Çift harcama: Key image mantığının hibrit modda çalışması
- Halka gizliliği: Ring signature'ın PQ imzalarla uyumu
- Mixins: PQ key'lerle ring member gizliliği korunmalı

**STATUS: 2027 H2 PLANLANIYOR (koşullu)**

---

## Teknik Notlar

### Shor Algoritması ve ECC
Yeterli qubit'e sahip bir kuantum bilgisayarı Shor algoritmasıyla ayrık logaritma
problemini polinom zamanda çözebilir. Bu, Curve25519 dahil tüm eliptik eğri tabanlı
şifrelemeyi tehdit eder. Mevcut en güçlü kuantum bilgisayarları bunu yapacak kapasitede
değildir; ancak "harvest now, decrypt later" tehdidi şimdiden geçerlidir.

### Grover Algoritması ve Simetrik Şifreleme
Grover algoritması simetrik arama uzayını karekök alarak küçültür — AES-256 için
teorik efektif güvenlik 128 bit'e iner. 128 bit güvenlik hâlâ pratik olarak kırılamaz
kabul edilir. AES-256 ve Keccak-256 PQC geçişi gerektirmez.

### AI + Kriptanalitik Risk
AI'ın matematiksel zayıflık keşiflerini hızlandırabileceği öngörülmektedir.
Ancak "AI RSA'yı kırdı" tarzı iddialar kaynaklarıyla doğrulanana kadar araştırma
bulgusu değil, spekülasyon sayılmalıdır. OVNEX bu tür gelişmeleri izleyecek ve
ekleme yapacaktır.

### ML-DSA vs ML-KEM Farkı
- **ML-KEM (Kyber):** Anahtar kapsülleme mekanizması — anahtar değişimi için
- **ML-DSA (Dilithium):** Dijital imza — OVNEX'in ihtiyacı bu
ML-KEM imza algoritması DEĞİLDİR; blockchain imza şeması için kullanılamaz.

### PQC-TLS Yanlış Anlaması
Sunucu-istemci iletişiminde PQC-TLS kullanmak (örn. `ovnex.io` HTTPS),
zincir üzerindeki Ed25519 spend imzalarını korumaz. Bunlar ayrı katmanlardır.

---

## Araştırma Kaynakları

- NIST FIPS 203 (ML-KEM): https://csrc.nist.gov/pubs/fips/203/final
- NIST FIPS 204 (ML-DSA): https://csrc.nist.gov/pubs/fips/204/final
- NIST FIPS 205 (SLH-DSA): https://csrc.nist.gov/pubs/fips/205/final
- @noble/post-quantum (JS): https://github.com/paulmillr/noble-post-quantum
- liboqs (C/C++): https://github.com/open-quantum-safe/liboqs
- Monero PQC tartışması: https://monero.stackexchange.com/questions/tagged/post-quantum
- Zcash Bonsai (adres commitment): https://zips.z.cash/

---

## Sürüm Geçmişi

| Tarih | Versiyon | Değişiklik |
|---|---|---|
| Aralık 2026 | 1.0 | İlk versiyon — Yeni stratejik vizyon ile |
