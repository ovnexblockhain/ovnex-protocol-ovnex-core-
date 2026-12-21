# 05 — Altyapı ve Operasyon

## 1. Sunucular

| Ad | Rol | Erişim | Durum |
|---|---|---|---|
| **Hostinger** | Web barındırma (ovnex.io) | SSH `46.202.156.227:65002` (parola, kullanıcı `u389331892`), FTP deploy | **AKTİF** — tüm sayfalar + API canlı, `stats.json` güncel |
| **Instabox-2** | ANA seed node | `ssh.instabox.sh:2222`, `ibssh_vq4rs...`, public IP `134.119.219.122` | **ÇALIŞIYOR** ama **SSH yönetim erişimi YOK** (publickey-only; panelden anahtar eklenmeli) |
| Instabox (eski) | Eski ana node | `ibssh_xjnfvp...` | Auth fail (publickey) |
| Instabox-1 | — | `ibssh_gvzdim...` | Auth fail — anahtar eklenmemiş |
| Daytona-1 / -2 | Deneme node'ları | — | Workspace expired / auth fail |
| Environment.sh | Geçici sandbox | — | Her sıfırlamada credential değişiyor → kalıcı seed için uygunsuz |
| AlwaysData | Deneme node | `ssh-ovnex.alwaysdata.net`, `ovnex` | SSH açık; `ovnexd` **stack smashing** (bundled GLIBC çakışması) → binary çalışmıyor. 524 GB boş disk |
| Azure | Eski seed node | `172.174.131.15` | **ÖLMÜŞ** — SSH timeout |

**Instabox-2 teknik künyesi:** Debian 13, 4 çekirdek, 7.8 GB RAM, `/data` 20 GB,
Docker 29.8.2, sudo, internet OK. Zincir `/data/ovnex-blockchain/lmdb/data.mdb`.
P2P/RPC dışarıya kapalı (NAT) → RPC yalnızca SSH tüneliyle `127.0.0.1:28081`.

## 2. Ağ topolojisi (gerçekte olan)

```
        ┌──────────────────────────────┐
        │  Instabox-2 (tek düğüm)      │  h=3937, peers=0
        │  ovnexd (Docker)             │  P2P/RPC dışa kapalı
        └──────────┬───────────────────┘
                   │ stats_pusher_v3.sh (HTTPS POST, API key)
                   ▼
        ┌──────────────────────────────┐
        │  Hostinger  ovnex.io         │
        │  update_stats.php → stats.json│
        │  rpc.php → 127.0.0.1:28081    │◄── reverse SSH tüneli (yoksa fallback)
        └──────────┬───────────────────┘
                   │ HTTPS
        ┌──────────┴───────────────────┐
        ▼                              ▼
  Website / Explorer          Desktop Wallet / Extension
```

**Kritik sonuç:** `peers = 0` → ağ tek düğümden ibaret. Bu, dağıtık konsensüsün
fiilen olmadığı anlamına gelir (bkz. bulgular B-05).

## 3. Deploy zincirleri

### 3.1 Web sitesi → Hostinger
`.github/workflows/deploy-hostinger.yml`
- Tetik: `main`'e push (`ovnex-website/**` değişince) veya manuel.
- Yöntem: `SamKirkland/FTP-Deploy-Action@v4.3.4`, sunucu `46.202.156.227:21`,
  hedef `/domains/ovnex.io/public_html/`, hariç: `.git*`, `node_modules/**`.
- Sır: `secrets.HOSTINGER_FTP_PASS`.
- Alternatif: `paramiko`/SFTP ile Python script'leri (`_deploy_web.py`, `_deploy_logos.py`,
  `_hostinger_deploy_api.py`, `_envsh_*` serisi).

### 3.2 Cüzdan → GitHub Release
`.github/workflows/build-desktop-wallet.yml`
- Tetik: `wallet-v*` tag'i, `main` push (`ovnex-desktop-wallet/**`), manuel.
- Windows x64: NSIS installer + portable ZIP (`electron-builder`).
- Yayın: GitHub Release (+ manuel Hostinger `/downloads/` yüklemesi).

### 3.3 Çekirdek → GitHub Actions artifact
`ovnex-core/.github/workflows/build.yml`
- Ubuntu 22.04 + Windows MSYS2/MinGW64, ccache (`CCACHE_MAXSIZE=500M`), `-j2`.
- Artifact: `ovnexd`, `ovnex-wallet-cli`, `ovnex-wallet-rpc`, `ovnex-miner`.
- Ek: `depends.yml`, `gitian.yml` (deterministik derleme), `copyright.yml`.

### 3.4 Telemetri / stats akışı (4 yöntem, `AGENT_STATE.json`)

| # | Nerede | Script | Durum |
|---|---|---|---|
| 1 | Instabox | `/data/stats_pusher_v3.sh` → `https://ovnex.io/api/update_stats.php` | Çalışıyor (son test h=3937, 2026-12-13) |
| 2 | AlwaysData | `/home/ovnex/ovnex/stats_pusher.py` | Çalışıyor (h=3937) |
| 3 | Hostinger | `/home/u389331892/stats_pusher.php` | Cron kurulu değil (panelden kurulmalı) |
| 4 | Yerel PC | `python update_stats_now.py` | Manuel |

Cron'lar hiçbir ortamda otomatik kurulu değil → stats güncellemesi **manuel/yarı otomatik**.

## 4. Domain ve URL'ler

Canlı (AGENT_STATE, HTTP 200):

| URL | |
|---|---|
| `https://ovnex.io/` | Ana sayfa |
| `/quantum.html`, `/post-quantum.html`, `/security.html`, `/threat-model.html`, `/supply-chain.html`, `/cold-storage.html`, `/seed-security.html` | Güvenlik sayfaları |
| `/explorer.html`, `/pool.html`, `/presale.html`, `/bridge.html`, `/wallet.html`, `/whitepaper.html`, `/faucet.html`, `/status.html` | Ürün sayfaları |
| `/api/stats.json`, `/api/security.json`, `/api/summary.json.php`, `/api/rpc.php` | API |
| `/downloads/OVNEX-Desktop-Wallet-Setup-v1.2.0.exe` (~75 MB), `-v1.1.0.exe`, `ovnex-chrome-wallet-beta.zip` | İndirmeler |

> `downloads/` içindeki .exe'ler sürüm numarası 1.2.0 iken kökteki build 1.2.1/1.2.2 →
> **sürüm karmaşası** (B-08).

Pool DNS kaydı: `pool.ovnex.io:3333` (GUI cüzdanda), seed: `ovnex.io:28080`.
Gerçekte bu portlar Hostinger'da açık değil → alan adları **fiilen çalışmıyor**
(Explorer/Pool sayfaları stats.json okuyor, gerçek P2P yok).

## 5. Sır dağıtımı

| Sır | Yer | Not |
|---|---|---|
| GitHub PAT | `.ovnex_secrets.json → github_token` | FAZ 30'da git geçmişinden temizlendi (filter-repo), remote URL token'sız |
| GitHub repo URL (token'lı) | `github_repo_url_with_token` | Push sırasında geçici kullanılır |
| Hostinger SSH/FTP | `ssh_host/ssh_port/ssh_user/ssh_pass`, `web_path` | Web deploy |
| Kurucu cüzdan şifresi | `founder_wallet_password` | git dışı |
| Admin şifresi | `admin_password` + `ADMIN_CREDENTIALS.txt` | git dışı |
| Node SSH credential'ları | `instabox_new`, `daytona_new`, `azure_seed_node` blokları | |
| Seed phrase'ler | `GIZLI_KURUCU_CUZDAN_SEED.txt`, `GIZLI_PRESALE_CUZDAN_SEED.txt` | git dışı, 0600 olmalı |
| RSA anahtarı | `ovnex_key.pem` | Azure için, artık kullanılmıyor |

`.gitignore` bu dosyaların tamamını kapsıyor; `AGENT_STATE.json → gitignore_audit`
bunların git geçmişinde **olmadığını** doğruluyor (2026-12-06).

## 6. Yerel geliştirme ortamı

- Windows + Git Bash, Python 3, Node.js, `paramiko`, `pexpect` kullanılıyor.
- `node_modules/` kökte (19 MB) — muhtemelen `@electron/asar` testleri için.
- Kökte ~350 adet tek kullanımlık script (`_az_*`, `az_*`, `faz*_deploy.py`,
  `_envsh_*`, `transfer*.py`, `wait_*.py`, `test_*.sh`). Bunlar operasyon izleri;
  hiçbiri üretim bağımlılığı değil.
- Build YASAK: hiçbir ajan yerelde `cmake/make/g++/cl.exe` çalıştırmaz (Kural 4).
