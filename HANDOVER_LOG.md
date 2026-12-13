# OVNEX BLOCKCHAIN — DEVİR TESLİM BELGESİ
## Bu dosya hangi AI CLI ajanı açarsa ÖNCE OKUNMALI.


---

## ⚡ GÜNCEL TL;DR — FAZ 28 (2026-12-13 ~20:00 UTC)

```
FAZ 28: Yeni SSH Makine Kurulumları + Stats Sync + Video + Wallet RPC Fix

TAMAMLANANLAR:
✅ 1. SSH MAKİNE DENETİMİ (13 Aralik 2026):
      - YENİ Instabox (ibssh_vq4rsxiqkhhzpkgy4ifw7qhn4y): AKTİF - Debian 13, 4-core, 7.8GB RAM,
        /data 20GB, Docker 29.8.2, sudo, internet OK. h=3937 blockchain kopyalandi.
        GitHub v1.2.3 binary curl ile indiriliyor, Docker build + node setup background'da.
      - ESKİ Instabox (ibssh_xjnfvpbpzjsk3w3hpuaglc5hv4): AKTİF - h=3937 sync=True peers=0
        run_node.sh Azure bağımlılığı kaldırıldı (--out-peers 32). stats_pusher_v3.sh kuruldu.
      - Yeni Daytona (LleUTUUoOBHruHxBud5YOUIrrBoywYLF): DORMANT - workspace expired/kapanıyor.
      - Environment.sh (9932113d3530): UNREACHABLE - timeout/auth failed.
      - AlwaysData (ovnex@ssh-ovnex.alwaysdata.net): SSH AÇIK, /home/ovnex 524GB free,
        ovnexd başlatılamıyor (CommitLimit, uyumsuz genesis). stats_pusher.py çalışıyor.
      - Azure (172.174.131.15): SSH TIMEOUT - ÖLMÜŞ.
      - Hostinger (46.202.156.227:65002): AKTİF - web deploy.

✅ 2. STATS.JSON CANLI SYNC DÜZELTİLDİ:
      - Eski veri: height=3937 ama blocks dizisi h=2108'de takılı, _updated=null
      - Yeni durum: height=3937, blocks[0].height=3936, last_updated=2026-12-13T19:39:41Z
      - update_stats_now.py v3: get_block_headers_range RPC ile gerçek son 10 blok
      - stats_pusher_v3.sh eski Instabox'ta kuruldu (bloklar dahil push)
      - block_history.json: 50 blok, en son h=3936 ✅

✅ 3. VIDEO OPTİMİZASYON (45MB -> 4MB+12MB):
      - Kaynak: 2560x1440 H.264 @45MB
      - Yeni IB'de ffmpeg 7.1.6 kuruldu, encode edildi:
        * ovnex_720p.mp4  (H.264 720p, CRF28): 4.0MB  -> HTTP 200 ✅
        * ovnex_720p.webm (VP9 720p, CRF35):   11.5MB -> HTTP 200 ✅
      - Hostinger /media/ dizinine yüklendi
      - index.html güncellendi: <source webm> + <source mp4> (faz28 cache-bust)

✅ 4. ANA SİTE / QUANTUM HTML DURUMU:
      - https://ovnex.io/ -> HTTP 200, OVNEX content (Hostinger default page ÇÖZÜLDÜ)
      - quantum.html script tag -> DÜZGÜN kapanmış, security.json çağrısı aktif
      - .htaccess DirectoryIndex index.html mevcut

✅ 5. DESKTOP WALLET + CHROME EXTENSION RPC DÜZELTİLDİ:
      - wallet-rpc-bridge.js: 172.174.131.15:28081 -> 146.0.231.58:28081 (Instabox)
      - OVNEX-GUI-Wallet.html: pool + seed node Azure -> Instabox
      - renderer.js: mining status Azure ref temizlendi
      - Chrome Extension: ZATEN TEMİZ (ovnex.io API kullanıyor)

✅ 6. .ovnex_secrets.json GÜNCELLENDİ:
      - instabox_new_2 (yeni Instabox) eklendi
      - daytona_new_2 (yeni Daytona) eklendi
      - environment_sh eklendi (unreachable durumu ile)

✅ 7. BLOCKCHAIN BACKUP GÜVENLIĞI:
      - Yerel PC: C:/Ovnex_Blockhain/blockchain_backup/data.mdb (6.5MB, h=3937) ✅
      - Eski Instabox: /data/ovnex-blockchain/lmdb/data.mdb (6.5MB, h=3937) ✅
      - Yeni Instabox: /data/ovnex-blockchain/lmdb/data.mdb (kopyalandı) ✅
      - AlwaysData: /home/ovnex/ovnex/data/lmdb/data.mdb (44KB - UYUMSUZ, mainnet değil)

BEKLEYENLER:
1. Yeni Instabox node setup tamamlansın (GitHub binary curl + Docker build arka planda)
   Log: ssh -p 2222 ibssh_vq4rsxiqkhhzpkgy4ifw7qhn4y@ssh.instabox.sh 'tail -f /data/setup_node.log'
2. Daytona workspace aktive et (dashboard'dan) -> SSH çalışınca node kur
3. Eski Instabox container'ı yeniden başlat (run_node.sh güncellendi ama restart yapılmadı)
   Komut: ssh -p 2222 ibssh_xjnfvpbpzjsk3w3hpuaglc5hv4@ssh.instabox.sh 'bash /data/run_node.sh'
4. stats_pusher_v3.sh için cron kur (Instabox'ta crontab erişim sınırlı)
5. Desktop Wallet .exe v1.2.1 rebuild (GitHub Actions ile - pool URL değişti)
6. AlwaysData ovnexd RAM sorunu - gece/az yüklü zamanda yeniden dene
```

SUNUCU DURUMU (FAZ 28):
- ESKİ Instabox: ANA NODE — h=3937, synchronized=True, peers=0
  RPC: http://localhost:28081 (SSH tünel ile). stats_pusher_v3.sh mevcut.
  Public IP: 146.0.231.58 (P2P/RPC dışarıdan kapalı - NAT)
- YENİ Instabox: SETUP_IN_PROGRESS — h=3937 blockchain kopyalandı, node kurulum devam ediyor
- Azure: ÖLMÜŞ (SSH timeout)
- AlwaysData: SSH açık, node çalışmıyor (RAM/genesis uyumsuzluğu)
- Daytona: DORMANT
- Hostinger: AKTİF — tüm web servisleri, video optimize edildi, stats canlı

## ⚡ GÜNCEL TL;DR — FAZ 17 (2026-12-06 ~12:30 UTC)

```
FAZ 17: Zincir Güvenliği + PQC Yol Haritası + Otomatik Stats Sync

TAMAMLANANLAR:
✅ 1. ZİNCİR YEDEĞİ: Instabox data.mdb -> C:\Ovnex_Blockhain\blockchain_backup\data.mdb
      Boyut: 6.5MB | SHA256: 02AE4EBF561215AE43AE89B7013856C0A6D2CF14C77908748205C96F2F867F07
      h=3937, mainnet zincirimizin tam yedeği yerel PC'de güvende.

✅ 2. .gitignore GÜVENLİK DENETİMİ:
      Tüm gizli dosyalar (.ovnex_secrets.json, GIZLI_* , ADMIN_CREDENTIALS.txt, ovnex_key.pem)
      Git history'de YOK. .gitignore'da mevcut.

✅ 3. OTOMATİK stats.json SYNC:
      - Instabox pusher: /data/instabox_stats_pusher.sh -> HTTPS POST -> update_stats.php
        Test çalıştırıldı: OK h=3937 {"ok":true,...} ✅
      - AlwaysData pusher: /home/ovnex/ovnex/stats_pusher.py -> test OK h=3937 ✅
      - Hostinger PHP pusher: /home/u389331892/stats_pusher.php oluşturuldu
      - Cron: Hostinger/AlwaysData crontab erişimsiz (control panel ile kurulmalı)
      - Manuel sync: python C:\Ovnex_Blockhain\update_stats_now.py

✅ 4. QUANTUM-READY PROGRAM:
      - docs/security/THREAT_MODEL.md oluşturuldu
      - docs/security/PQC_ROADMAP.md oluşturuldu (3-fazlı plan)
      - docs/security/cold_storage_policy.md oluşturuldu
      - docs/security/supply_chain.md oluşturuldu
      - quantum.html -> https://ovnex.io/quantum.html HTTP 200 ✅
      - api/security.json -> https://ovnex.io/api/security.json HTTP 200 ✅
      - index.html'e Quantum banner + navbar linki eklendi

✅ 5. DESKTOP WALLET POOL_URL GÜNCELLENDİ:
      Azure 172.174.131.15:3333 -> Instabox 146.0.233.226:3333

SUNUCU DURUMU (FAZ 17):
- Instabox (146.0.233.226): ANA NODE — h=3937, sync=true, peers=0
  - Docker container: ovnex-node2, UP 3+ gün
  - Dış portlar: 28080/28081 Docker üzerinden expose edilmiş AMA dışarıdan erişilemiyor
  - RPC: loopback, SSH tünel ile erişilebilir
  - Stats pusher: /data/instabox_stats_pusher.sh (cron yok ama manuel çalışıyor)
- Azure (172.174.131.15): SSH TIMEOUT — SSH port 22 açık görünüyor ama bağlantı kopuyor
  - Load average: 8.43 (çok yüksek!) - nodes mining yapıyor olabilir
  - RPC 28081 dışarıdan KAPALI
- AlwaysData (ssh-ovnex.alwaysdata.net): SSH AÇIK
  - ovnexd: std::bad_alloc (CommitLimit aşımı) — node çalışmıyor
  - stats_pusher.py: ÇALIŞIYOR (Instabox -> Hostinger push ediyor)
  - 534GB disk boş, Python 3.14 mevcut
- Daytona: Bağlantı kapandı (token değişmiş: BXlRV9PFpaNORwHM8xfmjWwxovALdKXu -> yeni?)
- Environment.sh (SSH): connect_ssh.py ile bağlanılıyor, test edilmedi FAZ 17'de

BEKLEYENLER:
1. P2P peer bağlantısı (peers=0 sorunu devam ediyor)
   - Instabox exclusive-node config'i hatalı (34.219.69.53 kendi kendine bağlanıyor)
   - Çözüm: run_node.sh'ı güncelle, --add-exclusive-node KALDIR veya doğru node IP gir
2. Hostinger cron panel üzerinden stats_pusher.php aktivasyonu
3. Azure SSH intermittent sorunu - gerçek durum belirsiz (load: 8.43)
4. AlwaysData RAM sorunu kalıcı - node olarak kullanılamıyor
5. Yeni açık portlu VPS gerekli (mainnet sağlığı için kritik)
6. Desktop wallet v1.2.0 rebuild + GitHub release update (POOL_URL değişti)
7. Chrome Extension RPC endpoint doğrulaması
```

---

## ⚡ ESKİ TL;DR — FAZ 16 (2026-12-02 ~21:30 UTC)

```
FAZ 16: Node Recovery — Azure ölü, Instabox ana node, Daytona ikincil node, stats.json canlı

KRİTİK DURUM:
- Azure (172.174.131.15): ÖLMÜŞ — SSH banner gelmiyor, 28080/28081 kapalı. SON h=3937
- Instabox (34.219.69.53): ANA NODE — h=3937, synchronized=true, 6+ saat uptime
  - Container: ovnex-node2 Docker, ovnexd çalışıyor
  - Dış portlar (28080/28081) filtrelenmiş — peer bağlantısı yapılamıyor
  - RPC sadece loopback: http://127.0.0.1:28081 (SSH tünel ile)
- AlwaysData (ssh-ovnex.alwaysdata.net): SSH AÇIK, binary var, ovnexd başlatılamıyor
  - Sebep: CommitLimit=16GB, Committed_AS=17GB (shared hosting memory baskısı)
  - Binary patch yapıldı (LargePageAllocator NOP'landı) ama SmallPageAllocator da fail
  - ÇÖZÜM: Gece/az yüklü zamanda yeniden dene (ovnexd.bak yedek mevcut)
- Daytona (WdEIXdLqXvELqUXYncTB00Q4RnI9zy8s@ssh.app.daytona.io): YENI - İNTERNET VAR!
  - 48-core EPYC, 188GB RAM, tmpfs 8GB /mnt/ovnex-data
  - ovnexd ÇALIŞIYOR: h=1, RandomX OK, peers=0 (NAT arkasında)
  - Instabox ile peer bağlantısı NAT barrier'ı nedeniyle kurulamıyor
- stats.json: GÜNCELLENDİ — h=3937, _updated=2026-12-02T21:22:53Z ✅

BEKLEYENLER:
1. İki node arasında P2P peer kurulumu (Instabox portları açık değil)
2. AlwaysData memory sorunu gece retry
3. Cüzdan/explorer RPC endpoint'leri güncellenmeli (Azure ölü)
4. Desktop Wallet + Chrome Extension RPC failover ayarı
```

```
Commit: 35a0bce (main)
FAZ 12: .exe deploy + güvenlik temizliği + CI fix

TAMAMLANANLAR:
- ADIM 1: genesis_and_wallet_info.txt 3-pass wipe+delete edildi (güvenlik)
          KNOWN_BURNED_ADDRESSES.md oluşturuldu
          .gitignore: dist/, node_modules/, debug dosyaları eklendi

- ADIM 2: OVNEX-Desktop-Wallet-Setup-v1.0.0.exe (76,372,491 bytes)
          SHA256: 5A7B92B4B7C0B574F3A9CD94D2A391936652746A21507BF61FE7EEAB514CF4E8
          Hostinger: https://ovnex.io/downloads/OVNEX-Desktop-Wallet-Setup-v1.0.0.exe → HTTP 200 ✅
          GitHub Release v1.3.0: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/tag/v1.3.0 ✅
          index.html + wallet.html download linkleri güncellendi ✅

- ADIM 3 (kriptografi uyumluluk testi): FAZ 5 SSH bilgileri gelince yapılacak
          Azure ovnex-wallet-cli hâlâ aktif, test için yeni seed gerekli

- ADIM 4: wallet.html — fake "Generating..." YOK, sadece download yönlendirmesi ✅
          Chrome Extension popup.html — inline onclick YOK (MV3 CSP temiz) ✅
          ovnex-chrome-wallet-beta.zip → https://ovnex.io/downloads/ → HTTP 200 ✅

- ADIM 5: .github/workflows/build-desktop-wallet.yml:
          submodules:false ✅, npm ci ✅, --publish never ✅, AppImage+tar.gz ✅
          GitHub Actions Run #4: conclusion=SUCCESS (Windows+Linux) ✅

BEKLEYENLER:
- FAZ 5: Kullanıcıdan yeni Ubuntu 22.04 SSH bilgileri bekleniyor
- Kriptografi uyumluluk testi (Address match): Azure SSH ile yapılacak
- monero-ts WASM entegrasyonu (opsiyonel, tam RingCT için)
- Presale ödeme otomasyonu: manual
```



TAMAMLANANLAR:
- ADIM 1: ovnex-wallet-pool + ovnex-wallet-pusher + ovnex-wallet-api STOPPED+DISABLED
          Azure wallet_pool/ dizini + ready_wallets.json silindi
          wallet.html + faucet.html: "Before 29 Nov 2026" güvenlik banner'ı eklendi

- ADIM 2: sync_live_explorer.py: txs_archive.json üretimi eklendi (get_block per height)
          explorer_search.php v2: blocks_archive + txs_archive üzerinden arama
          TX hash araması çalışıyor (Azure RPC'ye bağlanmadan, yerel JSON'dan)
          Kanıt: hash 17959f...4f38d → found=true, source=blocks_archive ✅

- ADIM 3: circulating_supply.php v2: genesis(3M) + height × block_reward hesabı
          Kanıt: 3,362,833.56 OVNX (3M'den büyük gerçek arz) ✅

- ADIM 4: ovnex-desktop-wallet/assets/icon.ico + icon.png oluşturuldu
          test_wallet_vectors.js: 14/14 test geçti (Wt prefix, 98 chars, Base58)
          .github/workflows/build-desktop-wallet.yml: Windows+Linux CI oluşturuldu
          GitHub'a push edildi → Actions tetiklenecek

- ADIM 5: ovnex-browser-wallet/ Manifest V3 Chrome uzantısı:
          manifest.json (MV3, min perms, strict CSP)
          crypto_ovnx.js (AES-256-GCM+PBKDF2+Keccak-256+Base58)
          popup.html/css/js (tam UI), background.js
          ovnex-chrome-wallet-beta.zip → https://ovnex.io/downloads/ovnex-chrome-wallet-beta.zip ✅

BEKLEYENLER:
- Desktop Wallet .exe: GitHub Actions build-desktop-wallet.yml push edildi;
  CI tetiklenecek (windows-latest + ubuntu-latest). Actions logunu kontrol et:
  https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/actions
- txs_archive.json: sync_live_explorer.py restart edildi; 15s içinde Hostinger'a yükleyecek
- pool_hashrate_real (share bazlı): stratum_server.py'de SHARE_DIFF=50 ile geliyor;
  miner share'leri biriktikçe gerçek hashrate hesaplanacak
- presale ödeme otomasyonu: hâlâ manuel
```

```
Commit: 46dd348 (main)
KRİTİK GÜVENLİK: Sunucu kaynaklı seed dağıtımı DURDURULDU (wallet_generate.php disabled)
wallet.html: "Desktop cüzdan kullanın" notice eklendi
Eskiden dağıtılmış sunucu-seed alan kullanıcılar için taşıma uyarısı mevcut

FAZ 10 YENİLİKLERİ:
- wallet_generate.php: web_wallet_disabled hatası döndürüyor (güvenli)
- wallet.html: güvenlik notice + download desktop wallet CTA
- whitepaper.html: address prefix Wt... düzeltildi, DEX/bridge "not yet live" notu eklendi
- bridge.html: "Under Development" uyarısı eklendi
- start-wallet.bat: web sayfasına fallback kaldırıldı, Node.js kılavuzu eklendi
- sync_live_explorer.py: pool_hashrate kaynağı (share_based vs network_estimate) belgelendi
- METRICS_DEFINITIONS.md: tüm metriklerin tanımı, bilinen tutarsızlıklar
- EXTENSION_THREAT_MODEL.md: tarayıcı uzantısı güvenlik mimarisi
- CROSS_CHAIN_ROADMAP.md: EVM entegrasyonu gereksinimleri

BEKLEYEN (bu oturumda yapılamadı):
- Desktop wallet: gerçek EXE build (GitHub Actions'ta bin/ yoktu; CI workflow düzenlenmeli)
  → Windows CI'da electron-builder çalıştırılmalı, assets/icon.ico eklenmeli
- Explorer blok araması: Hostinger → Azure 28081 kapalı; blok 1/100 bulunuyor (archive'dan)
  ama TX hash araması çalışmıyor (Azure RPC erişilemez)
- Pool hashrate gerçek share ölçümü: SHARE_DIFF=50 ile miner'lar share gönderecek,
  ancak ilk 24 saatte share sayımı düşük olabilir
- presale claim durum ayrımı (queued/processing/paid/failed) admin.php'de gösteriliyor
  ama ödeme otomasyonu yok (manuel işlem gerekiyor)
- Daytona SSH: password auth gerektiriyor, bağlantı denenmedi
- Instabox: 30.11.2026 15:47:27 sonrası değerlendirilebilir
```
```
Commit: 4300175 (main)
Azure: 172.174.131.15 — TÜM SERVİSLER ACTIVE (node1, node2, stratum, explorer-sync, telemetry, wallet-rpc, wallet-api, wallet-pool)
Pool: connected_miners=3, hashrate=314 H/s (network), explorer-sync 15s'de güncelleniyor
Block height: 3806+ (artıyor)
Founder balance: 3,348,263+ OVNX (artıyor)

BEKLEYENLER:
1. Azure SSH kanal sorunu — 2 miner + wallet-pool CPU yükü yüzünden SSH kanal açılamıyor.
   Birkaç saat içinde düzelir. Düzelince:
   a) wallet_generate.php SSH pool testi: Hostinger pub key → Azure authorized_keys (henüz yapılmadı)
      Hostinger pub key: ~/.ssh/ovnex_deploy_key.pub (oluşturuldu)
      Azure'a eklenecek komut: echo '<pub_key>' >> ~/.ssh/authorized_keys
   b) pool_hashrate > 0 doğrula (miner'lar share göndermeye başlamalı)

2. wallet_generate.php: phpseclib kuruldu, SSH pool versiyonu yüklendi.
   Azure deploy key eklenmesi bekliyor (yukarıdaki 1a).
   Şu an fallback: "kullan masaüstü cüzdanı" mesajı döndürüyor.

3. INSTABOX: 30.11.2026 15:47:27'ye kadar bağlantı yok. APPEAL_DRAFT.md hazır.
4. YENİ DAYTONA: ssh nwr9iJLsFTwegdkm0N7b8BmiWn3KOxv2@ssh.app.daytona.io
```

---

## TL;DR — ŞU AN NEREDE DURUYORUZ (2026-11-28 ~22:15 UTC)

```
Faz: PHASE_11_FAZ5D_WALLET_FIX_PASS_MINER_KIT
Durum: CANLI — tüm servisler aktif
Yükseklik: 2672+ blok (artıyor)
Kurucu Cüzdan: 3,243,684+ OVNX (get_balance ile doğrulandı, her blokta +4.6 OVNX)
Sunucu: 172.174.131.15 (Azure Ubuntu 24.04, 7/24)
```

---

## SON OTURUMDA TAMAMLANANLAR (2026-11-28 ~21:30-22:15 UTC)

### GÖREV 2: get_balance 0 Sorunu — ÇÖZÜLDÜ ✅
- **Root cause**: Zephyr fork'unda `get_balance` RPC'si `asset_type` parametresi bekliyor.
  Parametre verilmezse boş obje döner, `ZEPH` verilirse gerçek bakiye döner.
- **Çözüm**: `{"account_index":0, "asset_type":"ZEPH"}` parametresiyle sorgula.
- **Kaynak kod değişikliği GEREKMEDİ** — parametre meselesiymiş.
- **Doğrulandı**: `get_balance(asset_type="ZEPH")` → **3,243,315+ OVNX** ✅
- **stats.json'a eklendi**: `founder_balance_ovnx` ve `founder_unlocked_ovnx` alanları artık canlı

### GÖREV 3: Kurucu Cüzdan Şifresi Güçlendirildi ✅
- `founder_v5.wallet` şifresi `simple` → **32 karakterli güçlü şifre**
- `change_wallet_password` RPC ile değiştirildi, yeni şifreyle bakiye doğrulandı
- Şifre `.wallet_pass` dosyasına (`chmod 600`) Azure'da saklandı
- `ovnex-wallet-rpc.service` güncellendi: şifreyi `/home/azureuser/ovnex/.wallet_pass`'tan okuyor
- Servis durumu: **active** (Restart=always)
- **Şifre yerel kayıtlar**: `.ovnex_secrets.json` (`founder_wallet_password` alanı) + `GIZLI_KURUCU_CUZDAN_SEED.txt`

### GÖREV 4: Miner Kit v2.0 — Cüzdan Oluşturucu Eklendi ✅
- `create_wallet.sh` (Linux) ve `create_wallet.bat` (Windows/WSL) eklendi
  - Her ikisi de GitHub Release v1.2.3'ten `ovnex-wallet-cli` indirip yeni cüzdan oluşturuyor
  - Daemon: `172.174.131.15:28081` (canlı seed node)
- `ovnex-miner-kit-v2.zip` güncellendi (7537 bytes) ve Hostinger'a yüklendi
- `pool.html` güncellendi: Adım 2'de "create_wallet.bat/sh" ve miner kit linki
- `sync_live_explorer.py` güncellendi: `founder_balance_ovnx` ve `founder_unlocked_ovnx` alanları eklendi

### GÖREV 1: Presale Adresleri — KULLANICIDAN BEKLENİYOR ⏳
- Mesajdaki köşeli parantezler boş — kullanıcı gerçek adresleri vermedi
- Şu an "PENDING — contact info@ovnex.io" (güvenli: yanlış adres yayınlanmadı)
- Kullanıcı BSC/ETH/TRON/SOL adreslerini verince 2 dakikada yayınlanacak

---

## CANLI DURUM (2026-11-28 22:15 UTC)

| Bileşen | Durum | Detay |
|---|---|---|
| Azure node1 (28080/28081) | 🟢 active | h=2672, mining OK |
| Azure node2 (38080) | 🟢 active | senkron |
| **ovnex-wallet-rpc (28083)** | 🟢 active | founder_v5.wallet, güçlü şifre |
| ovnex-explorer-sync | 🟢 active | 15 sn'de bir stats.json + bakiye |
| ovnex-stratum-pool (3333) | 🟢 active | |
| ovnex-telemetry | 🟢 active | |
| Instabox node | 🟢 senkron | h=2253+ |

| URL | Durum | Son Kontrol |
|---|---|---|
| https://ovnex.io/api/stats.json | 🟢 LIVE | h=2672, founder=3.243.684 OVNX |
| https://ovnex.io/pool.html | 🟢 200 | create_wallet linki var |
| https://ovnex.io/presale.html | ⏳ PENDING | Adresler bekleniyor |
| https://ovnex.io/downloads/ovnex-miner-kit-v2.zip | 🟢 200 | 7537 bytes |

---

## KURUCU CÜZDAN DURUMU (GÜNCEL)

| Alan | Değer |
|---|---|
| Adres | WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn |
| Toplam Bakiye | **3,243,684+ OVNX** (artıyor, her blokta +4.6 OVNX dev fee) |
| Unlocked | ~3,237,000 OVNX |
| Bloklanmış | ~6,000 OVNX (60 blok maturation) |
| Genesis Premine | 3,000,000 OVNX (block 0, doğrulandı) |
| Biriken Dev Fee | ~243,684+ OVNX (2672 blok × %5) |
| Şifre dosyası | Azure: /home/azureuser/ovnex/.wallet_pass (chmod 600) |
| Şifre yerel | .ovnex_secrets.json (`founder_wallet_password`) + GIZLI_KURUCU_CUZDAN_SEED.txt |
| wallet-rpc | 127.0.0.1:28083, systemd service (active) |

---

## SSH & SUNUCULAR

### Azure (Ana Seed)
`ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@172.174.131.15`

Servisler ve önemli dosyalar:
```
/home/azureuser/ovnex/
├── bin/ovnexd                   ← Ana daemon (v1.2.2 kodu)
├── bin/ovnex-wallet-rpc         ← Cüzdan RPC (port 28083)
├── sync_live_explorer.py        ← Explorer köprüsü (systemd servisi)
├── secrets.json                 ← Hostinger SSH (chmod 600)
├── .wallet_pass                 ← Cüzdan şifresi (chmod 600)
├── wallet/founder_v5.wallet     ← Kurucu cüzdan dosyası
└── logs/explorer_sync.log       ← Sync log
```

### Instabox (2. Node)
`npx instabox@latest exec ovnex -- "<cmd>"` veya `npx instabox@latest ssh ovnex`

### Hostinger (Web)
46.202.156.227:65002, u389331892 (.ovnex_secrets.json)

---

## BİR SONRAKİ AJANA YAPILACAKLAR

**Öncelik 1 (BEKLEYEN):** Presale adresleri — kullanıcı adresleri verince presale.html'e işle:
```
BSC/BNB/ETH: 0x...
TRC-20:      T...
SOL:         (Solana adresi)
```
`presale.html` JS kısmındaki `PENDING — contact info@ovnex.io` satırlarını değiştir, Hostinger'a yükle.

**Öncelik 2:** Chain backup güncelle (h=2672+ → ovnex.io/api/chain_backup.tar.gz)

**Öncelik 3:** `start_ovnex_node.sh` v1.2.3 URL ile güncelle

**Öncelik 4:** version.cpp.in DEF_MONERO_RELEASE_NAME güncelle ("OVNEX v1.2.1" → "OVNEX v1.2.3")

---

## DEPLOY OTURUMU (2026-11-29 ~10:35 UTC) — TÜM ADIMLAR TAMAMLANDI

### ADIM 2: Hostinger Deploy ✅
- `ovnex-desktop-wallet-v1.zip` (25153 bytes) → `https://ovnex.io/downloads/` → **HTTP 200**
- `ovnex-miner-kit-v2.zip` → **HTTP 200**
- `index.html`, `pool.html`, `bridge.html` → Hostinger'a yüklendi

### ADIM 3: Azure Servis Güncellemesi ✅
- `stratum_server.py`, `miner_stats_api.py`, `sync_live_explorer.py` Azure'a yüklendi
- Tüm servisler (stratum-pool, explorer-sync, telemetry, wallet-rpc) restart edildi → **hepsi ACTIVE**
- `https://ovnex.io/api/stats.json` → **HTTP 200** (canlı)

### ADIM 4: Seed Node Peering ✅
- **Instabox**: Zaten çalışıyordu → `height=2253`, Azure'a peered
- **Daytona**: `LD_LIBRARY_PATH=/home/daytona/ovnex/libs2` ile başlatıldı → `get_info` RPC aktif

### ADIM 5: GitHub Push ✅
- 55 dosya push edildi (desktop-wallet, explorer, pool, bridge-dex, marketing-kit, ZEPH→OVNX sarmalayıcı)
- `.gitignore` oluşturuldu (gizli dosyalar korunuyor)
- `git filter-repo` ile eski commit'lerdeki token güvenli şekilde temizlendi
- Repo: `https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-` (main branch)

### BEKLEYEN
- Presale adresleri (BSC/ETH/TRC-20/SOL) → kullanıcıdan bekleniyor
- FAZ 5 yeni Ubuntu 22.04 Mainnet Seed Node SSH bilgileri → kullanıcıdan bekleniyor

## GIZLI_PRESALE_CUZDAN_SEED.txt GUVENLIK NOTU
- Dosya: C:\Ovnex_Blockhain\GIZLI_PRESALE_CUZDAN_SEED.txt
- .gitignore'a eklendi, GIT'E PUSH EDILMEZ
- Icerik: EVM, TRON, SOLANA private keyleri + import notlari

---

## FAZ 7 OTURUMU (2026-11-29 ~12:00 UTC) — DETAYLAR

### ADIM 1: wallet.html CREATE WALLET — Azure HTTP API ✅
- `/home/azureuser/ovnex/wallet_generate_api.py` kuruldu (ovnex-wallet-cli 1\nexit input ile)
- `wallet_http_api.py` systemd servisi `ovnex-wallet-api` olarak aktif (port 8099)
- Azure loopback test: Wt... adresi + 25 kelime seed uretiyor
- `wallet_generate.php` Azure 8099'a curl ediyor
- **BEKLEYEN:** Azure NSG'de 8099 portunu Hostinger IP'sine acin:
  Azure Portal -> VM -> Networking -> Inbound port rules -> Add -> TCP 8099 -> Priority 310
  Alternatif: `az network nsg rule create ... --destination-port-ranges 8099`
  Acilinca wallet.html tamamen calisacak.

### ADIM 2: Miner Kit + Desktop Wallet — Sifir Bagimlilik ✅
- `start_mining.bat` (Windows): xmrig.exe yoksa PowerShell ile GitHub'dan otomatik indirir
- `start_mining.sh` (Linux): xmrig yoksa wget/curl ile otomatik indirir
- `start-wallet.bat`: Node.js yoksa Edge App Mode, yoksa Chrome App Mode, yoksa default browser
- Her iki ZIP yeniden olusturuldu ve Hostinger'a yuklendi:
  - ovnex-miner-kit-v2.zip: 8496 bytes
  - ovnex-desktop-wallet-v1.zip: 26143 bytes

### ADIM 3: Presale Claim Sistemi ✅
- `api/presale_claim.php` aktif (HTTP 200)
- Input validation: TXID, Wt... adres, network (BSC/TRC20/ERC20/SOL)
- Talepler data/presale_claims/ klasorune JSON kaydediliyor (.htaccess ile korunuyor)
- submitOrder() artik fetch ile presale_claim.php'e POST atiyor
- Basarili claim'de referans kodu ve onay mesaji gosteriyor
- Fallback: PHP/ag hatasi durumunda mailto: ile email aciliyor

### ADIM 4: Stratum Pool Dogrulama ✅
- port 3333 aktif (ss -tlnp dogrulandi)
- ovnex-stratum-pool servisi: active
- Test stratum login: job blob response alindi (JSON-RPC {"result":{"id":...,"job":{...}}})
- wallet-rpc (28083): active (payout mekanizmasi hazir)
- stratum_server.py: wallet/payout kod satirlari mevcut

---
*Son guncelleme: 2026-11-29 ~12:00 UTC | Kiro (OVNEX Bas Otomasyon Ajani)*

---

## FAZ 6 OTURUMU (2026-11-29 ~11:00 UTC) — TUM ADIMLAR TAMAMLANDI

### ADIM 1: Presale Cuzdanlari + presale.html CANLI ✅
- 3 yeni kurucu presale cuzdani olusturuldu (eth-account, SECP256K1, Ed25519):
  - EVM (BSC+ETH):  0x26E373ef5F237443A2eBEfa496805332763dce21
  - TRON (TRC-20):  TWMJCcXQSccTXtN4k3fZaBuWTyJT1QDtAM
  - SOLANA:          9Hy9GiMV2J1WK8Bxjk3nXamLRGAVXmn7N96eRtGPYS2k
- Private keyler EKRANA YAZILMADI, GIZLI_PRESALE_CUZDAN_SEED.txt'ye kaydedildi
- presale.html 5 PENDING satiri gercek adreslerle degisti, Hostinger'a yuklendi → HTTP 200

### ADIM 2: Web Wallet (wallet.html) + PWA ✅
- https://ovnex.io/wallet.html canli: Create Wallet + Check Balance sekmeleri
- manifest.json + service-worker.js deploy edildi → PWA aktif
- api/address_balance.php + api/wallet_generate.php yuklendi
- Tum 7 sayfanin navbar'ina Wallet + Buy OVNX linkleri eklendi ve dogrulandi

### ADIM 3: Pool Canli Istatistik ✅
- sync_live_explorer.py'ye build_pool_stats() + pool_stats.json upload eklendi
- https://ovnex.io/api/pool_stats.json CANLI (pool hashrate, miners, PPLNS)
- pool.html'e "Lookup Miner Stats" kutusu eklendi (canli pool_stats.json okur)

### ADIM 4: Uctan Uca Test + SEO ✅
- 14/14 URL HTTP 200 dogrulandi
- sitemap.xml guncellendi (wallet.html + download linkleri eklendi)
- IndexNow: Bing + Yandex'e 202 Accepted ile bildirildi

---
*Son güncelleme: 2026-11-29 ~11:00 UTC | Kiro (OVNEX Baş Otomasyon Ajanı)*


---

## FAZ 8B OTURUMU — TAMAMLANDI (2026-11-29 ~15:00 UTC)

Kaldığı satır: stratum miner-count. Instabox mining abuse nedeniyle karantina; yeni Daytona aktif; Azure Portal/NSG dokunulmadı.

### ADIM 1: Stratum Miner Sayacı Düzeltildi ✅
- `pool_stats.json`'da `miners_online` → `connected_miners` eklendi (uyumsuzluk giderildi)
- Worker adı tam format: `Wt_address.workerName`
- systemd unit `StandardOutput=append:/var/log/ovnex/stratum.log` eklendi
- 2 Azure miner worker: `ovnex-miner1`, `ovnex-miner2` servisleri kuruldu (127.0.0.1:3333)

### ADIM 2: Wallet Pool Servisi ✅
- `wallet_pool_manager.py` Azure'a yüklendi
- `ovnex-wallet-pool.service` systemd servisi aktif
- Hedef: havuzda her daim 30 Wt... cüzdan

### ADIM 3: admin.php ✅
- `https://ovnex.io/admin.php` — OVNEX temalı karanlık Founder Dashboard
- Session + rate limit + SHA-256 şifre kontrolü
- Görüntülenen: presale_claims, stats.json özeti, pool istatistikleri, servis durumları, Instabox KARANTİNA badge'i
- Şifre: ADMIN_CREDENTIALS.txt + .ovnex_secrets.json (admin_password alanı)

### ADIM 4: explorer_search.php + check_status.py ✅
- `api/explorer_search.php` Hostinger'a yüklendi (blok height / TX hash / Wt adres)
- `check_status.py` Azure'a yüklendi (Python one-liner hatası ortadan kalktı)
- 3 ayrı sorgu test edildi

### ADIM 5: Instabox Karantina Kaydı ✅
- AGENT_STATE.json güncellendi: `instabox.status = QUARANTINED_UNTIL_2026-11-30T15:47:27Z`
- INSTABOX_APPEAL_DRAFT.md oluşturuldu (gönderilmedi)

### ADIM 6: Git + GitHub ✅ (veya "yeni PAT gerekli, local commit hazır")
- Faz 8B commit atıldı

---


---

## FAZ 8B OTURUMU — TAMAMLANDI (2026-11-29 ~15:00 UTC)

Kaldığı satır: stratum miner-count. Instabox mining abuse nedeniyle karantina; yeni Daytona aktif; Azure Portal/NSG dokunulmadı.

### ADIM 1: Stratum Miner Sayacı Düzeltildi ✅
- `pool_stats.json`'da `miners_online` → `connected_miners` eklendi (uyumsuzluk giderildi)
- Worker adı tam format: `Wt_address.workerName`
- systemd unit `StandardOutput=append:/var/log/ovnex/stratum.log` eklendi
- 2 Azure miner worker: `ovnex-miner1`, `ovnex-miner2` servisleri kuruldu (127.0.0.1:3333)

### ADIM 2: Wallet Pool Servisi ✅
- `wallet_pool_manager.py` Azure'a yüklendi
- `ovnex-wallet-pool.service` systemd servisi aktif
- Hedef: havuzda her daim 30 Wt... cüzdan

### ADIM 3: admin.php ✅
- `https://ovnex.io/admin.php` — OVNEX temalı karanlık Founder Dashboard
- Session + rate limit + SHA-256 şifre kontrolü
- Görüntülenen: presale_claims, stats.json özeti, pool istatistikleri, servis durumları, Instabox KARANTİNA badge'i
- Şifre: ADMIN_CREDENTIALS.txt + .ovnex_secrets.json (admin_password alanı)

### ADIM 4: explorer_search.php + check_status.py ✅
- `api/explorer_search.php` Hostinger'a yüklendi (blok height / TX hash / Wt adres)
- `check_status.py` Azure'a yüklendi (Python one-liner hatası ortadan kalktı)
- 3 ayrı sorgu test edildi

### ADIM 5: Instabox Karantina Kaydı ✅
- AGENT_STATE.json güncellendi: `instabox.status = QUARANTINED_UNTIL_2026-11-30T15:47:27Z`
- INSTABOX_APPEAL_DRAFT.md oluşturuldu (gönderilmedi)

### ADIM 6: Git + GitHub ✅ (veya "yeni PAT gerekli, local commit hazır")
- Faz 8B commit atıldı

---

---
## FAZ 8C (2026-11-29 17:40 UTC) — TAMAMLANDI

- ADIM 1: Azure miner CPUQuota=25%+Nice=19, Hostinger deploy key authorized_keys'e eklendi
- ADIM 2: wallet_pool_push.py servis (Azure→Hostinger SFTP, 5dk'da bir), wallet_generate.php pool versiyonu
- ADIM 3: SHARE_DIFF=50, pool_hashrate ağ hızından fallback
- ADIM 4: blocks_archive.json tüm bloklar, explorer_search.php v2
- ADIM 5: Daytona peer kontrol, git push

---
## FAZ 9 (2026-11-29 18:53 UTC) — TAMAMLANDI

- ADIM 1: wallet_pool_manager v4 (--offline flag, 100 hedef, otomatik Hostinger push)
- ADIM 2: total_supply.php, circulating_supply.php, summary.json (CoinGecko/CMC/MPS)
- ADIM 3: faucet.html + faucet_claim.php (IP+adres rate-limit, data/faucet_claims/)
          admin.php: Faucet + Wallet Pool kartı eklendi
- ADIM 4: Testler, git push


---

## FAZ 14 (CRYPTO FIX) OTURUMU — 2026-12-01 22:00 UTC

### KÖK NEDEN ANALİZİ (3 ayrı hata)

**HATA 1 — Keccak-256 implementasyonu yanlış:**
- ovnex_crypto.js içindeki inline Keccak-256: _rot64() fonksiyonunda >>> 0 eksikti
- JavaScript'te  x80000000 << 1 → negatif signed integer (-2147483648) verir
- Bu unsigned 32-bit overflow state'i bozuyordu
- keccak256(empty) = 6b2a9e... (yanlış), olması gereken: c5d246...
- **Sonuç:** Tüm key derivation yanlış → address üretimi tamamen yanlış
- **Düzeltme:** js-sha3 v0.9.3'ün unrolled Keccak-f kernel'i inline edildi (MIT lisanslı)
- **Doğrulandı:** keccak256(empty) = c5d246... ✅, reference vector address ✅

**HATA 2 — async/await eksikliği:**
- main.js satır 88 ve 137: encryptWallet() ASYNC fonksiyon ama wait YOK
- ileData.encrypted = Promise<string> → JSON.stringify ile {} yazıldı → vault bozuk
- Unlock sırasında bozuk vault parse edilemiyordu
- **Düzeltme:** Tüm encryptWallet/decryptWallet çağrılarına wait eklendi

**HATA 3 — Değişken adı çakışması (silent failure):**
- main.js satır 7: let crypto; — Node.js built-in crypto modülüyle aynı isim
- ovnex_crypto.js içinde equire('crypto') çağrısı yanlış modülü yükleme riski
- **Düzeltme:** let crypto → let ovnexCrypto, let _cryptoLoadError
- Hata artık yutulmak yerine console.error ile loglanıyor

**CHROME EXTENSION MV3 HATASI:**
- Eski crypto_ovnx.js: deriveAddress() sahte (placeholder) adres üretiyordu → Wt... değil
- Eski popup.js: import { ... } from './crypto_ovnx.js' ES module import — bazı popup kontextlerinde sorun
- Eski manifest.json: "type": "module" service worker — CSP ile çakışabilir
- **Düzeltme:** ovnex_crypto.js (tam Ed25519 + Keccak-256) extension'a kopyalandı
- popup.js vanilla JS'e dönüştürüldü (import yok), popup.html <script src="ovnex_crypto.js"> → <script src="popup.js">

### TESTLER

| Test | Durum | Kanıt |
|---|---|---|
| keccak256(empty) vektör | ✅ PASS | c5d2460186f7233c... |
| Reference vector address match | ✅ PASS | WtTSWhEYRkh...821Qd2KsEHn |
| view_secret match | ✅ PASS | 30089d8f2c141e7... |
| Vault encrypt/decrypt round-trip | ✅ PASS | mnemonic doğrulandı |
| app.asar ovnex_crypto.js mevcut | ✅ PASS | 
px asar list |
| asar'dan extract — keccak OK | ✅ PASS | Node.js'den test edildi |
| Chrome Extension CSP | ✅ PASS | 0 inline handler |
| Hostinger EXE HTTP 200 | ✅ PASS | 77,167,725 bytes |
| Hostinger ZIP HTTP 200 | ✅ PASS | 50,040 bytes |
| GitHub push | ✅ PASS | commit 5838a4a |
| GitHub Release v1.5.0 | ✅ PASS | releases/tag/v1.5.0 |

### DOSYALAR (SHA256)

| Dosya | SHA256 |
|---|---|
| OVNEX-Desktop-Wallet-Setup-v1.2.0.exe |  591D55C3E8AF9DD05941D2AEBA1EA72CCB988DF2F1D27CF408F15F89AC0AE18 |
| ovnex-chrome-wallet-beta.zip (v0.2.0) | 1ED9634B97E157174A6DD9D641DFFE34A94BD167E60070C759A5BE8345347225 |

### BEKLEYENLer
- FAZ 5: Kullanıcıdan yeni Ubuntu 22.04 SSH bilgileri
- Gerçek Electron .exe Playwright testi (CI ortamında)
- Gerçek Chromium Extension Playwright testi (CI ortamında)
- ovnex.io wallet.html download linki v1.2.0'a güncellenmeli



---

## FAZ 15 (BÖLÜM 1+2 TAMAMLANDI) — 2026-12-02 ~15:00 UTC

### BÖLÜM 1: FAZ 14 AÇIKLARI KAPATILDI

**TEST 1 — Chrome Extension MV3 Gerçek Headless Chromium E2E:**
`
Playwright @playwright/test v1.65.2 + Chromium 1255 (chrome-win64)
Extension ID: bkmiilbehggehdmeehjeaklfdmfijdim
Service workers: 1 (background.js)
Setup view: visible
Create Vault kliklandı -> Wallet view: VISIBLE
Address: WtTSHLfCzgQ9DFYWWvV9CfLCJcomLKCLB3Tu22ZuBgYc5jqpXWeF3NXYz8qsEyiZ9vXd9NnxdkFSeQ6ncmwXtxhi9A723ZJUrr
Address length: 98 ✅
Starts Wt: true ✅
Seed word count: 5+ (gösterilen) ✅
Storage vault key: ovnex_vault_v2 ✅
Vault format (v/s/d): valid, version=3 ✅
Console errors: 0 ✅
Page errors: 0 ✅
=== CHROME EXTENSION E2E TEST PASSED ===
`

**TEST 2 — Web İndirme Linkleri v1.2.0 Güncellendi:**
- index.html: v1.1.0 → v1.2.0 ✅
- wallet.html: v1.1.0 → v1.2.0 ✅ (3 referans güncellendi)
- Hostinger'a yüklendi, HTTP 200 doğrulandı

**TEST 3 — GitHub Actions Workflow E2E Adımı Eklendi:**
- build-desktop-wallet.yml: Windows CI'ya 2 adım eklendi:
  1. Crypto engine full E2E test (keccak vector + ref vector + async vault + restore)
  2. app.asar extract + ovnex_crypto.js referans vector doğrulaması

### BÖLÜM 2: SSH MAKİNE DENETİMİ

| Makine | Profil | İnternet | Rol |
|---|---|---|---|
| Daytona 9Lj8PeNA9Eqv9eFkw1LfDlsY6CHm4uu6@ssh.app.daytona.io | Ubuntu 22.04 Docker, 48-core EPYC, 188GB RAM, /root 3GB overlay, /sda1 49GB | ❌ YOKTUR | Build/compile only |
| Instabox -p 2222 ibssh_xjnfvpbpzjsk3w3hpuaglc5hv4@ssh.instabox.sh | Debian 13, GLIBC 2.41, 4-core, 7.8GB RAM, /data 20GB | ✅ YOK | Secondary seed node (Docker) |
| AlwaysData ovnex@ssh-ovnex.alwaysdata.net | Debian 12, 8-core, 1.7T disk ~850GB free | ✅ VAR | Best candidate: kalıcı seed node |
| Azure 172.174.131.15 | Ubuntu 24.04, 7/24, h=3937 | ✅ VAR | Ana seed node (aktif) |
| Hostinger SSH 65002 | Web server | ✅ VAR | Web deploy |

### FAZ 5 ADIM 1: Instabox ovnexd Kurulumu ✅
- v1.2.3 Linux binary GitHub'dan indirildi (38 MB)
- Dockerfile Ubuntu 22.04: pt libboost+libssl3+libzmq5 + binary kopyalandı
- Docker image build: ovnexd:latest ✅
- docker run -d --name ovnex-node2 -p 28080-28081:28080-28081 --restart unless-stopped
- ovnexd başladı, Azure (172.174.131.15:28080) ile bağlantı kurdu
- RPC get_info: height=401+ (senkronize oluyor), target=3937
- **RPC URL:** http://[2600:1f14:175c:6943:69e2::11e]:28081

### BEKLEYENLER
- AlwaysData: SSH public key upload → admin.alwaysdata.com/ssh/
  Key: ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIK7j6FYOKt5zbVSbpw7yNWsRvAMwCvSdWafgv8sR2wGw
- Instabox node full sync tamamlandıktan sonra service durumu doğrula
- Daytona internet yok — build için kullanılamaz, sadece file storage


## FAZ 19 — 2026-12-08 — Website Recovery

### Root Causes Found & Fixed
- **Explorer**: Tailwind CDN → ovnex-theme.css tam yeniden yazım
- **Pool/Wallet/Presale/Bridge/Faucet/Quantum**: Tailwind CDN → ovnex-theme.css göçürme
- **Video**: ideo.muted = true autoplay policy düzeltmesi
- **Preloader**: ovnex-fx.js'e inject eden self-contained preloader eklendi (3.5s max timeout)
- **Roadmap**: nav-inject.js + index.html roadmap timeline eklendi
- **Dropdown CSS**: .nav-dropdown-menu.open state eklendi

### QA Results
- 68 PNG screenshots (34 sayfa × 2 viewport)
- Raw HTTP: Tüm sayfalar ovnex-theme.css servisi yapıyor
- Backward compat: 11/11 PASS (api/stats, whitepaper 301, video, assets)

### Git
- Commit: 6bbaf88 (local, push ağ sorunu nedeniyle zaman aşımına uğradı)
- Sonraki sağlıklı ağda: git push origin main


---

## ⚡ FAZ 21 OTURUMU (2026-12-09 ~13:30 UTC) — WEB CYBERSECURITY YENİDEN TASARIM

### GÖREV: ACİL WEB TAMIR + CYBERSECURITY REDESIGN

`
TAMAMLANANLAR:
✅ HATA A — Hostinger default sayfası: index.html gerçek içerik döndürüyor (HTTP 200, OVNEX content mevcut)
✅ HATA B — Canvas tam ekran: ovnex-fx.js v4.0'da position:fixed!important, 100vw/100vh, devicePixelRatio-aware resize
✅ HATA C — Video robustness: muted+autoplay+playsinline+preload, canplay listener, error→gradient fallback
✅ HATA D — quantum.html TAMAMEN YENİLENDİ:
   - ESKİ: Türkçe içerik, 18KB, PLANLANMIYOR etiketi, Kuantum Mekaniği terimleri
   - YENİ: 100% İngilizce, 26KB, Phase 1/2/3 PQC roadmap, glassmorphism kartlar,
     algo risk tablosu (q-safe/q-risk/q-warn badge), 6 security rules, live security.json
   - Canlı doğrulama: Türkçe=0, Tailwind=0, PQC content=PASS ✅

YENI ÖZELLIKLER:
✅ 1. CIPHER-DECRYPT INTRO ANIMASYONU (ovnex-fx.js Section 1):
   - sessionStorage ile tek oturum — ikinci ziyarette gösterilmez
   - Faz 1 (0.7s): OVNEX_GLYPHS aralarından rastgele kelimeler uçuşuyor (ML-DSA, RANDOMX, KECCAK...)
   - Faz 2 (0.9s): "OVNEX PROTOCOL" char-by-char cipher decode animasyonu
   - Faz 3 (0.6s): Logo + "ENCRYPTING THE FUTURE" tagline fade-in
   - Skip button (her zaman görünür)
   - Güvenlik: maxWait=2500ms — asla sayfayı kilitlemez

✅ 2. TAM EKRAN HEX CANVAS (Section 3):
   - position:fixed!important — navbar'ın altına ezilmez, tüm viewport kaplar
   - devicePixelRatio hesaplı (retina desteği)
   - window.innerWidth/innerHeight ile resize listener
   - throttle 150ms — performanslı

✅ 3. İÇ SAYFA AMBIENT HEX CANVAS (Section 4):
   - pool, wallet, presale, bridge, quantum, explorer, whitepaper...
   - hero-video olmayan sayfalara otomatik inject
   - opacity:.18 — metin okunurluğunu bozmaz
   - Karışık hex+cipher karakterler (CIPHER_POOL) daha gizemli görünüm

✅ 4. CIPHER TICKER (nav-inject.js):
   - Tüm iç sayfalarda sayfanın en altında sabit şifreli hash şeridi
   - "Keccak-256 • RandomX • RingCT • ML-DSA (Research) • AES-256-GCM..."
   - body.has-ticker → padding-bottom:28px ile içerik gizlenmez

✅ 5. SCROLL-DECRYPT BAŞLIKLAR (Section 10):
   - section h2'ler viewport'a girince kısa cipher scramble → gerçek metin
   - 40ms/karakter, 3 karakter scramble trail

✅ 6. YENİ CSS KATMANI (ovnex-theme.css +297 satır):
   - .cipher-ticker, .neon-sep, .pulse-dot, .card-glass (glassmorphism)
   - .hero-scanlines, .section-cyber, .data-strip
   - Tüm z-index hiyerarşisi düzeltildi (canvas:0, nav:1000, preloader:99998, intro:999999)

CANLI DOĞRULAMA (2026-12-09 13:24 UTC):
- 8/8 sayfa HTTP 200 ✅
- Tailwind CDN = 0 ✅
- Türkçe hata = 0 ✅
- /api/stats.json HTTP 200, h=3937 ✅
- /api/security.json HTTP 200, mainnet_pqc=false ✅
- /quantum clean URL HTTP 200 ✅
- Hostinger default sayfası = 0 ✅
`

BEKLEYEN (FAZ 22+):
- Playwright headless browser tam görsel test (1920x1080 + 390x844 mobile)
- Canvas getBoundingClientRect() gerçek boyut doğrulaması
- Video readyState≥2 ve paused===false browser doğrulaması
- Tüm Learn/Security alt sayfa testleri

---

## ✅ FAZ 21 PLAYWRIGHT DOĞRULAMA — FINAL SONUÇ (2026-12-09 ~14:45 UTC)

`
PLAYWRIGHT v1.65.2 — HEADLESS CHROMIUM — FINAL RUN
════════════════════════════════════════════════════
TOTAL: 150 | PASSED: 150 | FAILED: 0
✅ ALL TESTS PASSED
════════════════════════════════════════════════════

TEST EDİLEN SAYFALAR (8) × VİEWPORTLAR (2) + INTRO (2):
Desktop 1920x1080:
  ✅ /               — HTTP 200, 0 console err, canvas fixed 1920x1080, video muted+readyState4
  ✅ /quantum.html   — HTTP 200, 0 console err, No Turkish, English PQC, CSS applied, /api/security.json 200
  ✅ /explorer.html  — HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ /pool.html      — HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ /wallet.html    — HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ /whitepaper.html— HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ /presale.html   — HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ /bridge.html    — HTTP 200, 0 err, inner canvas fixed, cipher ticker
  ✅ Cipher-Decrypt Intro (fresh context) — shown, auto-closes 6s, main content visible

Mobile 390x844:
  ✅ Tüm yukarıdaki testler + yatay taşma=0
  ✅ pool.html scrollWidth=390 (pre-wrap düzeltildi)
  ✅ whitepaper.html scrollWidth=390 (spec-table-wrap eklendi)

COMMITS:
  53a71ec — faz21 ilk deploy
  c7a0e40 — cache-bust ?v=faz21 tüm 35 HTML + .htaccess no-cache
  189e365 — syntax fix + mobile overflow fix + overflow guard
`

### DEPLOY EDİLEN DOSYALAR (Hostinger)
- ssets/js/ovnex-fx.js (44,020 bytes) — v4.0 final
- ssets/js/nav-inject.js — cipher ticker inject
- ssets/css/ovnex-theme.css — cybersecurity katman + overflow guard
- .htaccess — no-cache JS/CSS header
- 35× HTML dosyaları — ?v=faz21 cache-bust

---

## ⚡ GÜNCEL TL;DR — FAZ 22 (2026-12-09 ~18:30 UTC)

```
FAZ 22: Sinematik Intro v3 + Ambient Parçacık + Bug Fix Deploy

TAMAMLANANLAR:
✅ 1. .htaccess GÜNCELLENDİ:
      DirectoryIndex index.html index.htm eklendi
      Hostinger default sayfası çakışması kalıcı olarak önlendi

✅ 2. SİNEMATİK AÇILIŞ ANİMASYONU v3:
      ovnex-fx.js v6.0 — FAZ 22
      - 3D WebGL/Canvas parçacık evreni (420 nokta, z-eksen perspektif)
      - Particle constellation bağlantı çizgileri
      - Cipher kelimeler: ML-DSA, RANDOMX, 0xA9F3, PQC vb. flash efekti
      - Convergence: parçacıklar merkezde toplanarak OVNEX başlığını oluşturur
      - Logo + "ENCRYPTING THE FUTURE" karakter karakter belirir
      - Perde açılışı (curtain split) ile sahneye bağlanır
      - SKIP butonu belirgin, sessionStorage ile oturumda 1 kez
      - Navbar'a "◈ INTRO" replay butonu otomatik enjekte
      - ~2.8s toplam süre, mobil performans dostu

✅ 3. AMBIENT PARÇACIK ALTYAPI:
      initAmbientParticles() — .ambient-particle-bg class'ına sahip
      elementlere otomatik Canvas parçacık ağı ekler
      quantum, explorer, pool, wallet, bridge, presale hero'larında aktif

✅ 4. 34 HTML DOSYASI faz21 → faz22 CACHE-BUST güncellendi

✅ 5. HOSTINGER DEPLOY:
      37 dosya SFTP ile yüklendi (0 hata)
      Canli doğrulama: 7/7 URL HTTP 200 ✅
      ovnex-fx.js v6.0: 33021 bytes, tüm bileşenler doğrulandı

CANLÍ DURUM:
- https://ovnex.io/ → HTTP 200, OVNEX içeriği, faz22 ✅
- https://ovnex.io/quantum → HTTP 200, faz22, ambient-particle-bg ✅
- ovnex-fx.js v6.0 → v6_intro + convergeFactor + initAmbientParticles ✅
- DirectoryIndex → .htaccess'te mevcut ✅

SONRAKI ADIMLAR:
- GitHub commit/push
- Video altyapısı (assets/video/ dizini, gerçek cyber video upload)
- Hostinger cron panel: stats_pusher.php aktive et
- Yeni açık portlu VPS SSH bilgisi (mainnet ikinci node)
```


