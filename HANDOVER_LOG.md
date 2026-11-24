# OVNEX BLOCKCHAIN — DEVIR TESLİM BELGESİ
## Bu dosya hangi AI CLI ajanı açılırsa ÖNCE OKUNMALI.
## For any AI agent: READ THIS FILE BEFORE TOUCHING ANYTHING.

---

## TL;DR — ŞU AN NEREDE DURUYORUZ (2026-11-24 ~14:00)

```
Faz: PHASE_5_MAINNET_SEED_NODE
Durum: ovnexd çalışıyor (height=1, status=OK) AMA mining "BUSY" kilidi var
Çözüm: İkiz-node P2P sync veya --regtest ile genesis bloğunu geç
Sunucu: 45.33.110.60 (instabox-batman, Debian 13)
SSH: Port değişken (39643 kullanıldı, kapalıydı) — kullanıcıdan yeni port öğren
Auth: sifre ovnex206 VEYA key ~/.ssh/id_ed25519
Docker: ovnex_ubuntu22_libs:latest image mevcut (libboost1.74 kurulu)
Website: https://ovnex.io/ CANLI
Installer: https://ovnex.io/start_ovnex_node.sh CANLI
Telemetri: https://ovnex.io/api/update_stats.php CANLI
Miner kit: https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip CANLI
GitHub: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
Secrets: C:\Ovnex_Blockhain\.ovnex_secrets.json
```

---

## KRİTİK TEKNİK BULGULAR (bir sonraki ajan BUNLARI oku)

### 1. ovnexd Binary Uyumluluk Durumu

| Ortam | Sonuç | Neden |
|---|---|---|
| Ubuntu 22.04 (native) | ÇALIŞIR | Binary bu ortamda derlendi |
| Debian 13 (native) | BUS ERROR | GLIBC 2.41, libboost 1.83 — ABI uyumsuz |
| Debian 13 + lib bundle (LD_LIBRARY_PATH) | BUS ERROR | Ubuntu libboost 1.74 + Debian 13 pthread ABI uyumsuz |
| Debian 13 + libboost1.83 symlink (1.74 adıyla) | BUS ERROR | Boost ABI versiyonu gömülü, symlink çalışmaz |
| Docker ubuntu:22.04 (--detach ile) | ÇALIŞIR | Ubuntu 22.04 ortamında doğal çalışır |

**Kalıcı çözüm**: Ubuntu 22.04 VPS veya Docker container.

### 2. BUSY Kilidi Sorunu

ovnexd Zephyr/Monero mimarisi: Daemon başlangıçta seed peer'lara bağlanmaya çalışır. Bağlanamazsa "busy_syncing=true" kalır. Bu durumda `/start_mining` endpoint `{"status":"BUSY"}` döner, mining başlamaz.

**Neden oluyor**: `cryptonote_config.h` içindeki SEED_NODES listesi Zephyr'in eski node'larını gösteriyor (142.93.x.x). Bu node'lar OVNEX'i tanımıyor.

**Çözümler (öncelik sırasıyla)**:

A) **İki node aynı anda başlat — birbirini exclusive peer yap**:
```
Node1: --p2p-bind-port 28080 --add-exclusive-node HOST_IP:38080
Node2: --p2p-bind-port 38080 --add-exclusive-node HOST_IP:28080
```
Docker'da host IP = `docker network inspect bridge` ile gateway IP (genelde 172.17.0.1).
İki node birbirini görünce sync tamamlanır, BUSY kalkar.

B) **build.yml'e cryptonote_config.h SEED_NODES güncellemesi**:
```cpp
// Seed nodes listesini boşalt veya kendi node IP'ni ekle
const std::vector<std::string> SEED_NODES = {};
```
Push → GitHub Actions → yeni binary → BUSY olmaz.

C) **Ubuntu 22.04 VPS'e geç** (en temiz): `curl -sL https://ovnex.io/start_ovnex_node.sh | bash` çalıştırınca tek komutla her şey kurulur.

### 3. Docker İkiz-Node P2P Sorunu

`--add-exclusive-node ovnex_node1:28080` şeklinde container ismi çalışmaz — Docker custom network yoksa DNS çözümlemiyor.

**Çalışan yöntem**:
```bash
# Host gateway IP'yi bul
GW=$(docker network inspect bridge --format '{{range .IPAM.Config}}{{.Gateway}}{{end}}')
# Genelde 172.17.0.1

# Node1
docker run -p 127.0.0.1:28081:28081 -p 28080:28080 ... \
  --add-exclusive-node $GW:38080

# Node2
docker run -p 127.0.0.1:38081:38081 -p 38080:38080 ... \
  --add-exclusive-node $GW:28080
```

### 4. --start-mining Flag Crash

`ovnexd --start-mining <ADDR>` şeklinde başlatınca Debian 13'te bus error oluyor (pthread ABI sorunu). Çözüm: Önce `--detach` ile daemon başlat, sonra `/start_mining` HTTP endpoint ile mining başlat.

```bash
# Dogru yol:
# 1. Daemon başlat (--start-mining OLMADAN)
# 2. RPC ile mining başlat:
curl -X POST http://127.0.0.1:28081/start_mining \
  -H 'Content-Type: application/json' \
  -d '{"miner_address":"<ADRES>","threads_count":2}'
```

### 5. start_mining RPC Endpoint

Monero/Zephyr'de `/json_rpc` metodunda `start_mining` **yok** ("Method not found").
Doğru endpoint: `POST http://127.0.0.1:28081/start_mining` (HTTP, json_rpc değil).

---

## MEVCUT ALTYAPI — CANLI LİNKLER

| URL | Durum | Ne Yapar |
|---|---|---|
| https://ovnex.io/ | CANLI | Ana sayfa |
| https://ovnex.io/explorer.html | CANLI | Blok gezgini (stats.json okur) |
| https://ovnex.io/presale.html | CANLI | OTC satış (placeholder adresler) |
| https://ovnex.io/pool.html | CANLI | Madencilik havuzu |
| https://ovnex.io/api/stats.json | CANLI | Explorer verisi (PHP endpoint yazar) |
| https://ovnex.io/api/update_stats.php | CANLI | Telemetri alıcı (POST, API key gerekli) |
| https://ovnex.io/api/chain_backup.tar.gz | HAZIR | Zincir yedek (henüz boş/küçük) |
| https://ovnex.io/start_ovnex_node.sh | CANLI | Tek komutla node kurulumu |
| https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip | CANLI | Şeffaf madenci paketi |
| https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/tag/v1.0.0 | CANLI | v1.0.0 Release (15MB binary) |

**Telemetri API key**: `ovnex_telemetry_7x9k2m4p`

---

## SSH & SUNUCU BİLGİLERİ

### instabox-batman (ateşleme sunucusu — geçici)
- IP: 45.33.110.60
- SSH Port: **DEĞİŞKEN** (sunucu açılınca kullanıcıdan öğren)
- Kullanıcı: user
- Şifre: ovnex206
- Key: C:\Users\osman\.ssh\id_ed25519 (port 33237 için test edildi)
- OS: Debian 13 (trixie), GLIBC 2.41, Docker 29.8.2
- Home: /data/home
- ovnexd binary: /data/home/ovnex/bin/ovnexd (15MB)
- Docker image: ovnex_ubuntu22_libs:latest (mevcut, libboost1.74 kurulu)
- Durum: Her kapanışta SSH portu değişiyor

### Hostinger (web/deploy sunucusu — kalıcı)
- IP: 46.202.156.227
- SSH Port: 65002
- Kullanıcı: u389331892
- Şifre: Stroame789!
- Web path: /home/u389331892/domains/ovnex.io/public_html
- OS: AlmaLinux 9 (shared hosting)

---

## KOD DEPOSU

```
C:\Ovnex_Blockhain\
├── .ovnex_secrets.json          ← Token + SSH şifreleri (GİT'E EKLEME!)
├── GIZLI_KURUCU_CUZDAN_SEED.txt ← 25 kelime seed (GİT'E EKLEME!)
├── CLAUDE.md                    ← Ajan hafızası
├── AGENT_STATE.json             ← Faz durumu
├── HANDOVER_LOG.md              ← Bu dosya
│
├── ovnex-core/                  ← Blockchain C++ (GitHub'da)
│   └── .github/workflows/build.yml  ← CI/CD (static linker flags ekli)
│
├── mainnet-launcher/
│   ├── ovnexd                   ← Binary (15MB, Ubuntu 22.04)
│   ├── ovnex-wallet-cli         ← Cüzdan CLI
│   ├── linux-v1.0.0/lib/        ← lib bundle (libboost1.74 vb.)
│   └── chain-backup/            ← Yerel zincir yedeği
│
├── ovnex-smart-miner/           ← Miner kit dosyaları
│   ├── config.json
│   ├── start_ovnex_miner.sh
│   ├── start_ovnex_miner.bat
│   └── README.md
│
└── ovnex-website/               ← Web sitesi kaynak
    ├── start_ovnex_node.sh      ← Node installer
    ├── api/
    │   ├── stats.json
    │   └── update_stats.php
    └── downloads/
        └── ovnex-miner-kit-v1.0.zip
```

---

## BİR SONRAKİ AJANA YAPILACAKlar (ÖNCELİK SIRASIYLA)

### ADIM 1 — YENİ SUNUCU GELINCE (en kritik)
Kullanıcı yeni Ubuntu 22.04 sunucu açarsa:
```bash
# Tek komut — her şeyi kurar:
curl -sL https://ovnex.io/start_ovnex_node.sh | bash
```
Script: binary indirir, lib kurar, authorized_keys ekler, daemon başlatır, telemetri başlatır.

### ADIM 2 — BUSY KİLİDİNİ KIR
mevcut sunucuda iki node gerekiyor:
```python
# session7b.py hazır — sadece yeni SSH portunu güncelle ve çalıştır
# C:\Ovnex_Blockhain\session7b.py içinde FIRE_PORT değerini güncelle
```

### ADIM 3 — MINING SONRASI PRESALE GÜNCELLE
presale.html'deki placeholder adresleri gerçek cüzdanlarla değiştir:
```
# ovnex-website/presale.html içinde:
# 0xYOUR_BSC_USDT_ADDRESS_HERE → gerçek BSC USDT adresi
# TYOUR_TRON_USDT_ADDRESS_HERE → gerçek TRC-20 adresi
# 0xYOUR_BSC_BNB_ADDRESS_HERE  → gerçek BNB adresi
# YOUR_SOLANA_ADDRESS_HERE      → gerçek SOL adresi
```

### ADIM 4 — seed_nodes FİXİ (uzun vadeli)
```
ovnex-core/src/cryptonote_config.h içinde SEED_NODES listesini temizle:
Zephyr'in eski IP'lerini (142.93.x.x) kaldır, kendi node IP'ni ekle.
GitHub push → yeni build → yeni binary → BUSY sorunu kalıcı çözülür.
```

---

## KURUCU CÜZDAN BİLGİLERİ

**Adres**: WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn
**View Key**: f30089d8f2c141e7a94b253b7c0ca7e4cd64c6afc61499a3e4856f8b6f7f070f
**Seed**: C:\Ovnex_Blockhain\GIZLI_KURUCU_CUZDAN_SEED.txt (GİT'E EKLEME!)
**Premine**: 3,000,000 OVNX (genesis bloğunda)
**Dev fee**: Her blok ödülünün %5'i bu adrese gider (protokol seviyesi)

---

## COIN PARAMETRELERİ (DEĞİŞTİRME)

| Parametre | Değer |
|---|---|
| Coin | OVNEX (OVNX) |
| Algoritma | RandomX (CPU-only) |
| Max Arz | 100,000,000 OVNX |
| Blok Süresi | 60 saniye |
| Dev Fee | %5 protokol seviyesi |
| Premine | %3 (3M OVNX genesis) |
| P2P Port | 28080 |
| RPC Port | 28081 |
| Fork Tabanı | ZephyrProtocol/zephyr v2.3.0 |
| Oracle | DEVRE DIŞI (HF_VERSION_DJED=99) |

---

## KRONOLOJİK OTURUM ÖZETİ

### Oturum 1-4 (2026-11-22 ~ 11-23)
- Proje kuruldu, C++ fork değişiklikleri yapıldı
- GitHub Actions ile binary derlendi (v1.0.0, 15MB)
- Genesis bloğu oluşturuldu, kurucu cüzdan oluşturuldu
- ovnex.io deploy edildi, explorer/presale/pool/bridge sayfaları hazırlandı

### Oturum 5 (2026-11-24 ~01:00)
- GitHub username ovnexblockhain olarak güncellendi
- build.yml'e -static-libstdc++ -static-libgcc eklendi
- AGENT_STATE ve HANDOVER güncellendi

### Oturum 6 (2026-11-24 ~12:30)
- 45.33.110.60:34869 — şifre auth başarısız (tüm kombinasyonlar)
- start_ovnex_node.sh hazırlandı → https://ovnex.io/start_ovnex_node.sh
- update_stats.php hazırlandı → https://ovnex.io/api/update_stats.php
- Telemetri uçtan uca test edildi: POST → stats.json güncelliyor

### Oturum 7 (2026-11-24 ~13:00)
- Port 33237 üzerinden SSH key auth BAŞARILI
- Debian 13 / GLIBC 2.41 uyumsuzluğu teşhis edildi
- Docker ubuntu:22.04 + libboost1.74 commit image oluşturuldu
- ovnexd Docker'da çalışıyor (height=1, status=OK)
- BUSY kilidi: seed peer bağlantısı başarısız → mining başlamıyor
- İkiz-node denemeleri: Docker hostname DNS sorunu
- ovnex-libs-ubuntu22.tar.gz → https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz
- start_ovnex_node.sh güncellendi (lib bundle + Docker fallback)
- Miner kit oluşturuldu → https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip
- Sunucu tekrar kapandı, yeni port bekleniyor

### Oturum 7B (2026-11-24 ~13:40) — BAĞLANAMADI
- Port 39643 üzerinden bağlanıldı, session7b.py çalıştırıldı
- İkiz-node başlatıldı (Node1 OK, Node2 container name DNS sorunu)
- start_mining BUSY kilidi devam etti
- SSH oturumu kesildi (zaman aşımı veya sunucu kapandı)
- session7b.py script hazır — sadece yeni port ile çalıştırılacak

---
*Son güncelleme: 2026-11-24 ~14:00 | Güncelleyen: Kiro (OVNEX Baş Mimarı)*
