# 06 — Güvenlik

## 1. Tehdit modeli (mevcut dokümanlar)

| Doküman | Kapsam |
|---|---|
| `docs/security/THREAT_MODEL.md` | Ağ, cüzdan, node, operasyonel tehditler |
| `docs/security/PQC_ROADMAP.md` | Post-kuantum geçiş planı (3 faz) |
| `docs/security/cold_storage_policy.md` | Soğuk saklama prosedürü |
| `docs/security/supply_chain.md` | Bağımlılık/tedarik zinciri |
| `EXTENSION_THREAT_MODEL.md` | Chrome uzantısı için tehdit modeli (bayat) |

## 2. Protokol seviyesinde güvenlik

| Konu | Durum |
|---|---|
| Dev fee bypass | **Engelli** — 2 çıktı zorunlu + deterministik anahtar doğrulaması |
| Genesis premine | **Kilitli** — tam 3.000.000 OVNX, tek çıktı; farklıysa blok reddedilir |
| Stablecoin/oracle saldırı yüzeyi | **Yok** — `HF_VERSION_DJED=99` |
| 51% saldırısı | **Açık risk** — CPU ağı, hash düşük, checkpoint mekanizması var ama doldurulmamış |
| Peer dağıtımı | **Yok** — `peers=0`, tek düğüm |
| Deterministik derleme | `gitian.yml` var (kullanımda mı belirsiz) |

## 3. Web/API güvenliği

| Önlem | Nerede |
|---|---|
| JSON-RPC metot beyaz listesi (16 metot) | `api/rpc.php` |
| CORS: `rpc.php` `*`, `update_stats.php` yalnız `https://ovnex.io` | API |
| Telemetri API key doğrulaması + web kökü dışı key dosyası | `api/update_stats.php` |
| Yükseklik gerileme koruması | `update_stats.php` |
| Faucet: 24s/adres + 24s/IP, atomik `fopen(x)` | `faucet_claim.php` |
| Presale: 5/saat/IP (flock), aynı-origin, TXID tekrar reddi, e-posta **hash**'i | `presale_claim.php` |
| Adres regex `^Wt[0-9A-Za-z]{85,105}$` | faucet/presale |
| `nosniff`, `no-store` başlıkları | API |
| `.htaccess` DirectoryIndex + yedek | `htaccess_current.txt` |

**Açık nokta:** `rpc.php` tünel yoksa **sentetik veri** döndürüyor. Bu, saldırgan
için değil ama kullanıcı için bir bütünlük sorunu: explorer/cüzdan gerçek zincir yerine
`stats.json` kopyasını görebilir.

## 4. Cüzdan güvenliği

### Masaüstü (Electron)
- `contextIsolation: true`, `nodeIntegration: false`, `preload.js` köprüsü.
- Anahtar üretimi tamamen yerel (`ovnex_crypto.js`), ağ çağrısı yok.
- Kasa AES-256-GCM ile şifreli; seed yalnız kullanıcı isteğiyle (`get-seed` + şifre) açığa çıkar.
- **Risk:** kripto motoru bağımsız denetlenmemiş; `debug_*.mjs` dosyaları üretim
  paketine girmemeli.

### Tarayıcı uzantısı
- Yalnız `storage` izni, `connect-src https://ovnex.io`, `script-src 'self'`.
- AES-256-GCM + PBKDF2 100.000 iterasyon.
- İşlem imzalama yok → anahtar hırsızlığının zincir üstü etkisi sınırlı.

### Seed / anahtar hijyeni
- `KNOWN_BURNED_ADDRESSES.md`: test adresi #1 yakılmış ilan edilmiş, seed **silinmiş**.
- **Ancak** aynı adres hem `GOVERNANCE_WALLET_ADDRESS` hem `founder_wallet` olarak
  kullanılıyor → bkz. bulgular B-02 (en kritik madde).

## 5. Sır yönetimi ve git hijyeni

```
.gitignore kapsamı: .ovnex_secrets.json, GIZLI_*_CUZDAN_SEED.txt,
                    ADMIN_CREDENTIALS.txt, ovnex_key.pem, *.exe/zip/tar.gz ...
```

- FAZ 30'da **GitHub PAT git geçmişinden silindi** (`git filter-repo`), `origin`
  remote token'sız URL'ye çevrildi, `connect_ssh.py` kimlik bilgisi içermiyor.
- `AGENT_STATE.json → gitignore_audit` (2026-12-06): tüm gizli dosyalar git
  geçmişinde **yok**.
- `update_stats.php` içindeki eski API key "legacy fallback" olarak duruyor ve
  **rotasyon bekliyor** (kod yorumu bunu söylüyor).

**Kalan riskler**
1. `AGENT_STATE.json` içinde presale/EVM/TRON/Solana **private key'leri açık metin**.
2. `GIZLI_*_SEED.txt` dosyaları proje kökünde düz metin.
3. Eski PAT iptal edilmediyse hâlâ geçerli olabilir (next_steps P0).
4. `ovnex_key.pem` (Azure) hâlâ duruyor.

## 6. PQC (post-kuantum) programı

`docs/security/PQC_ROADMAP.md` — **durum: araştırma fazı**, `mainnet_pqc: false`.
Site `quantum.html` + `api/security.json` bu durumu açıkça "NOT yet quantum-proof"
olarak yayınlıyor. `rust-core/ovnex-crypto-wasm` hedefi: Keccak-256 + Ed25519'in
Rust/wasm hali, ardından ML-DSA-65 (Dilithium) PoC — hardfork gerektiriyor.

## 7. Yasal/uyum notları

- `terms.html`, `privacy.html` mevcut.
- Presale'de KYC yok, ödeme zincir üstü, iade politikası tanımlı değil.
- `INSTABOX_APPEAL_DRAFT.md` — Instabox hesap itirazı taslağı (operasyonel).
- Marka: `info@ovnex.io` doğrulanmış geliştirici hesabı iddiası sadece niyet beyanı.

## 8. Güvenlik kontrol listesi (öneri)

- [ ] `AGENT_STATE.json`'dan private key'leri çıkar (parola yöneticisi/HSM'e taşı)
- [ ] Eski GitHub PAT'i iptal et, yenisini yalnız `ovnex_secrets` içinde tut
- [ ] `update_stats.php` legacy API key'i döndür ve koddan sil
- [ ] Governance adresini gerçek, seed'i **erişilebilir** bir cüzdana taşı (hardfork/consensus kısıtı varsa belgele)
- [ ] `debug_*.mjs`, `verify*.py` gibi artıkları üretim paketinden çıkar
- [ ] Checkpoint listesini gerçek blok hash'leriyle doldur
- [ ] `wOVNX`/`OvnexBridge` için bağımsız audit + reserve proof
- [ ] `stats.json` fallback'ini UI'da "tahmini veri" olarak etiketle
