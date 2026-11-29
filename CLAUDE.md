# OVNEX Blockchain — Claude Code / AI Agent Memory File
# Bu dosya Claude Code, Clixad, OpenCode ve diğer AI CLI ajanları için yazılmıştır.
# Oturumu açar açmaz bu dosyayı oku, ardından HANDOVER_LOG.md ve AGENT_STATE.json'u oku.

## PROJE ÖZETI
OVNEX (OVNX) — CPU-mineable Layer-1 blockchain. Zephyr Protocol forku.
RandomX PoW, %3 premine, %5 protokol-level dev fee, Oracle DISABLED.
GitHub: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-
Website: https://ovnex.io/ (CANLI)
Email: info@ovnex.io

## ÇALIŞMA DİZİNİ
C:\Ovnex_Blockhain\

## KRİTİK KURALLAR
1. `ovnex_config.json` içindeki değerleri DEĞİŞTİRME (ticker, supply, ports, fees)
2. Her işlem sonrası `AGENT_STATE.json` güncelle
3. `.ovnex_secrets.json` asla git commit/push'a dahil etme
4. Derleme YALNIZCA GitHub Actions üzerinde — yerel compile yok
5. Oracle/Djed/ZSD/ZRS OVNEX'te DISABLED (HF_VERSION_DJED=99)

## ŞU AN BEKLEYEN KRİTİK GÖREV
GitHub Actions Run #3 çalışıyor. Tamamlanınca:

```python
# .ovnex_secrets.json'dan token oku:
import json
with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json") as f:
    secrets = json.load(f)
token = secrets["github_token"]
```

```powershell
# 1. Run #3 durumunu kontrol et
$h = @{ Authorization = "token $token"; "User-Agent" = "OVNEX-Agent" }
$runs = Invoke-RestMethod "https://api.github.com/repos/ovnexblockhain/ovnex-protocol-ovnex-core-/actions/runs" -Headers $h
$runs.workflow_runs | Select-Object -First 3 | % { Write-Host "$($_.run_number) [$($_.status)] $($_.conclusion)" }

# 2. Genesis artifact'ı indir
$arts = Invoke-RestMethod "https://api.github.com/repos/ovnexblockhain/ovnex-protocol-ovnex-core-/actions/artifacts" -Headers $h
$art = $arts.artifacts | Where-Object { $_.name -like "*GENESIS*" } | Select-Object -First 1
Invoke-WebRequest $art.archive_download_url -Headers $h -OutFile "C:\Ovnex_Blockhain\genesis.zip"
Expand-Archive "C:\Ovnex_Blockhain\genesis.zip" -DestinationPath "C:\Ovnex_Blockhain\genesis_out" -Force
Get-Content "C:\Ovnex_Blockhain\genesis_out\genesis_and_wallet_info.txt"

# 3. cryptonote_config.h güncelle:
#    GENESIS_TX_HEX_ONLY → config::GENESIS_TX = "..."
#    DEV_FUND_ADDRESS    → config::GOVERNANCE_WALLET_ADDRESS = "..."
#    (testnet + stagenet GOVERNANCE_WALLET_ADDRESS'leri de güncelle)

# 4. Seed phrase'i kaydet:
#    C:\Ovnex_Blockhain\GIZLI_KURUCU_CUZDAN_SEED.txt
#    (Bu dosyayı .gitignore'a ekle, asla GitHub'a push etme)

# 5. Artifact'ı sil (güvenlik):
Invoke-RestMethod "https://api.github.com/repos/ovnexblockhain/ovnex-protocol-ovnex-core-/actions/artifacts/$($art.id)" -Method DELETE -Headers $h

# 6. Push et (token .ovnex_secrets.json'dan al, sadece URL'de kullan, sonra temizle):
cd C:\Ovnex_Blockhain\ovnex-core
git add src/cryptonote_config.h
git commit -m "mainnet: real genesis TX + dev fund wallet address"
$repoUrl = $secrets.github_repo_url_with_token  # JSON'da token dahil URL var
git push origin ovnex-clean:main --force
# Hemen temizle:
git remote set-url origin "https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-.git"
```

## DOSYA YOLLARI — KRİTİK

| Dosya | Durum | Açıklama |
|---|---|---|
| `ovnex-core/src/cryptonote_config.h` | ⚠️ PLACEHOLDER | GENESIS_TX ve GOVERNANCE_WALLET_ADDRESS değiştirilecek |
| `ovnex-core/src/cryptonote_core/cryptonote_tx_utils.cpp` | ✅ | 5% dev fee implement edildi |
| `ovnex-core/src/cryptonote_core/blockchain.cpp` | ✅ | Oracle stub, validate_miner_tx yeniden yazıldı |
| `ovnex-core/src/hardforks/hardforks.cpp` | ✅ | 2-fork schedule |
| `ovnex-core/.github/workflows/build.yml` | ✅ | Linux+Windows CI/CD |
| `.ovnex_secrets.json` | 🔐 | Token + SSH (git'e ekleme!) |
| `ovnex-bridge-dex/wOVNX.sol` | ✅ | Wrapped OVNEX ERC20/BEP20 |
| `ovnex-website/index.html` | ✅ CANLI | https://ovnex.io/ |
| `ovnex-website/pool.html` | ✅ CANLI | https://ovnex.io/pool.html |
| `ovnex-website/bridge.html` | ✅ CANLI | https://ovnex.io/bridge.html |

## SSH DEPLOY
```python
# Secrets'tan oku ve deploy et:
import json, paramiko, os
with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json") as f:
    s = json.load(f)
ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(s["ssh_host"], port=s["ssh_port"], username=s["ssh_user"], password=s["ssh_pass"])
sftp = ssh.open_sftp()
sftp.put(r"C:\Ovnex_Blockhain\ovnex-website\index.html", s["web_path"] + "/index.html")
# ... diğer dosyalar
sftp.close(); ssh.close()
```

## BUILD DURUMU
- Run #1: Linux compile ✅ / Artifact ❌ (binary isim hatası)
- Run #2: Linux compile ✅ / Genesis ❌ (build/release/bin bulunmadı)
- Run #3: 🔄 IN PROGRESS — binary auto-detect fix uygulandı
- Beklenen: Run #3 sonucu genesis TX + wallet artifact üretmeli

---
*Son güncelleme: 2026-11-22 | Kiro (OVNEX Baş Mimarı)*
*Detaylı bilgi için: HANDOVER_LOG.md, AGENT_STATE.json*
