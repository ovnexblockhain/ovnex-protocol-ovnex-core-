# OVNEX — Tedarik Zinciri Güvenliği
**Belge:** `docs/security/supply_chain.md`  
**Sürüm:** 1.0  
**Tarih:** Aralık 2026

---

## Derleme Pipeline

### GitHub Actions (Ana Derleme Ortamı)
- Workflow: `.github/workflows/build-desktop-wallet.yml`
- Platform: `windows-latest`, `ubuntu-latest`
- Tetikleme: Push/PR → main branch

**Mevcut Durum — Geliştirme Fırsatı:**
GitHub Actions workflow'larında bazı bağımlılıklar sürüm etiketi ile pinlenmiş
olabilir. Commit SHA ile pinleme daha güvenlidir:

```yaml
# Yetersiz (sürüm etiketi, değişebilir):
uses: actions/checkout@v4

# Daha güvenli (commit SHA):
uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683  # v4.2.2
```

**İyileştirme Görevi:** Tüm `uses:` satırlarını commit SHA ile pinle.

---

## Harici Bağımlılıklar

### Desktop Wallet
Çalışma dizininde üçüncü taraf kaynaklardan yüklenen CDN scripti yoktur.
Tüm JS kodu uygulama içinde paketlenmiştir. ✅

```
"no external scripts — self-hosted"
```

### Chrome Extension
Manifest V3 CSP kuralları gereği tüm kaynaklar yerel. ✅

---

## npm Bağımlılık Denetimi

```bash
# Kritik bulguları düzeltmek için:
cd ovnex-desktop-wallet
npm audit
npm audit fix  # Yalnızca otomatik güvenli düzeltmeler
```

**ÖNEMLİ:** `npm audit fix --force` çalıştırılmamalıdır — breaking change riski.

---

## SHA256 Doğrulama

Her release için kullanıcılar şu adımları izleyebilir:

**Windows (PowerShell):**
```powershell
Get-FileHash .\OVNEX-Desktop-Wallet-Setup-v1.2.0.exe -Algorithm SHA256
# Çıktıyı https://ovnex.io/downloads/SHA256SUMS.txt ile karşılaştır
```

**Linux:**
```bash
sha256sum OVNEX-Desktop-Wallet-Setup-v1.2.0.exe
```

**NOT:** SHA256, dosyanın doğru indirildiğini doğrular. Yayıncının kim olduğunu
kanıtlamaz. Kod imzalama sertifikası ve GPG imzalama eklendiğinde yayıncı
kimliği de doğrulanabilecektir.

---

## SBOM (Software Bill of Materials) — Planlanan

Gelecek sürümde eklenecek:
- `ovnex-desktop-wallet/sbom.json` (CycloneDX formatı)
- Ana bağımlılıklar: electron, electron-builder, @noble/* kütüphaneleri
