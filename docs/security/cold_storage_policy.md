# OVNEX — Soğuk Depolama ve İmzalama Politikası
**Belge:** `docs/security/cold_storage_policy.md`  
**Sürüm:** 1.0  
**Tarih:** Aralık 2026  
**Durum:** POLİTİKA TASLAĞI — Proje sahibi onayı gerekli

---

## 1. Sıcak/Soğuk Cüzdan Ayrımı

### Sıcak Cüzdan (Hot Wallet)
- Tanım: İnternete bağlı sistemde saklanan veya kullanılan özel anahtar
- Kullanım: Küçük miktarlı günlük işlemler, test ödemeleri
- Mevcut Durum: Kurucu cüzdanı yerel PC'de — **bu ideal değildir**
- Risk: PC güvenliği, kötü amaçlı yazılım, ekran görüntüsü

### Soğuk Cüzdan (Cold Wallet)
- Tanım: İnternetten tamamen izole, air-gapped sistemde saklanan özel anahtar
- Kullanım: Premine + dev-fee birikimi, büyük transferler
- Hedef: Kurucu bakiyesinin büyük bölümü soğuk depoda olmalı

---

## 2. Kurucu Cüzdan Politikası (Planlanan)

```
YÜRÜRLÜĞE GİRMEMİŞTİR — TASLAK

Minimum sıcak bakiye: 50,000 OVNX (günlük operasyonlar için)
Soğuk depoya aktarım eşiği: Bakiye 100,000 OVNX'i aşınca
Soğuk depo ortamı: Air-gapped cihaz (internet bağlantısı yok)
Seed yedekleri: En az 2 ayrı fiziksel lokasyon, kağıt yedek
İmzalama: Çevrimiçi olmayan cihazda işlem imzala, imzalı TX'i yayınla
```

**ÖNEMLİ:** Bu politika, dev-fee adresi konsensüse gömülü olduğundan rotasyon
yapmaz. Kurucu cüzdan adresini değiştirmek hard fork gerektirir.
Şu anda planlanan yalnızca anahtar yönetimi iyileştirmesidir.

---

## 3. İmzalı Release Kanalı

### Mevcut Durum
- SHA256SUMS.txt oluşturuluyor ✅
- GitHub Releases kullanılıyor ✅
- PGP/GPG imzalama: **YOKTUR** (planlanan)
- Windows kod imzalama sertifikası: **YOKTUR** (SmartScreen uyarısı)

### Hedef
1. Proje imzalama anahtarı oluştur (GPG, offline oluştur)
2. Her release'i GPG ile imzala: `sha256sums.asc`
3. Public key'i GitHub ve `ovnex.io`'da yayınla
4. Kullanıcılara doğrulama talimatı ver

---

## 4. Çoklu Yedek Stratejisi

| Yedek Tipi | İçerik | Lokasyon | Şifreleme |
|---|---|---|---|
| Kağıt yedek #1 | 25 kelime seed | Fiziksel güvenli kutu | Yok (kağıt) |
| Kağıt yedek #2 | 25 kelime seed | Farklı lokasyon | Yok (kağıt) |
| Dijital yedek | Şifreli seed | Air-gapped USB | AES-256 |
| Blockchain yedek | data.mdb | Yerel PC + Hostinger | SHA256 doğrulama |

---

## 5. Deploy Hesabı Erişim Disiplini

```
Deploy / CI hesabı (GitHub Actions, Hostinger deploy):
- Kurucu özel anahtarına erişmemeli
- Ayrı servis hesabı kullanılmalı
- Secret'lar GitHub Actions secrets üzerinden yönetilmeli
- Repo'ya push yetkisi: sadece main branch koruması
```

---

## 6. Olaya Müdahale (Incident Response)

### Şüpheli Anahtar Ifşası Durumunda
1. **Hemen:** İnternete bağlı tüm oturumları kapat
2. **Değerlendirme:** Hangi ortamda, ne zaman ifşa oldu?
3. **Fon güvenliği:** Mümkünse yeni temiz adrese transfer
4. **Raporlama:** Topluluk şeffaflık raporu yayınla
5. **Protokol değişikliği:** Dev-fee adresi değişimi için hard fork değerlendirmesi

### NOT: Bu belge plan içerir. Hiçbir işlem proje sahibinin açık onayı olmadan yapılmaz.

---

*Son güncelleme: Aralık 2026 — FAZ 17*
