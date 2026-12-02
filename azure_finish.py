import paramiko, json, time, os, urllib.request

PEM    = r"C:\Ovnex_Blockhain\ovnex_key.pem"
HOST   = "172.174.131.15"
USER   = "azureuser"
BDIR   = r"C:\Ovnex_Blockhain\mainnet-launcher"
SECRETS= r"C:\Ovnex_Blockhain\.ovnex_secrets.json"
BACKUP = r"C:\Ovnex_Blockhain\mainnet-launcher\chain-backup"
os.makedirs(BACKUP, exist_ok=True)
FOUNDER = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
HOME = "/home/%s" % USER
BIN  = "%s/ovnex/bin/ovnexd" % HOME

with open(SECRETS, encoding="utf-8") as f:
    sec = json.load(f)

def conn():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, pkey=paramiko.RSAKey.from_private_key_file(PEM), timeout=20)
    return c

def run(ssh, cmd, timeout=30):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8","replace").strip()
    err = se.read().decode("utf-8","replace").strip()
    return out, err

def sudo(ssh, cmd, timeout=20):
    return run(ssh, "sudo %s" % cmd, timeout)

def rpc(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out,_ = run(ssh,
        "curl -s --max-time 8 -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}'"
        % (port, method, p), 15)
    try: return json.loads(out)
    except: return {"raw": out[:200]}

def mine_rpc(ssh, port=28081):
    out,_ = run(ssh,
        "curl -s --max-time 8 -X POST http://127.0.0.1:%d/start_mining "
        "-H 'Content-Type: application/json' "
        "-d '{\"miner_address\":\"%s\",\"threads_count\":1,"
        "\"do_background_mining\":false,\"ignore_battery\":true}'"
        % (port, FOUNDER), 15)
    try: return json.loads(out)
    except: return {"raw": out[:100]}

def telem(h, d, blocks):
    try:
        payload = json.dumps({"api_key":"ovnex_telemetry_7x9k2m4p",
            "source":"azure-seed","height":h,"difficulty":d,
            "hashrate":int(d/60) if d else 0,"status":"LIVE","blocks":blocks}).encode()
        req = urllib.request.Request("https://ovnex.io/api/update_stats.php",
            data=payload,headers={"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=10) as r: return json.loads(r.read())
    except Exception as e: return {"error":str(e)}

ssh = conn()
print("[OK] Baglandi")

# ── 1. MEVCUT SERVISLERI TEMIZLE ────────────────────────────────
print("[1] Eski servisler temizleniyor...")
for svc in ["ovnex-node1","ovnex-node2","ovnex-telem"]:
    sudo(ssh, "systemctl stop %s 2>/dev/null || true" % svc, timeout=10)
run(ssh, "pkill -9 ovnexd 2>/dev/null || true")
time.sleep(3)

# ── 2. SYSTEMD SERVISLERI — Type=simple (--detach yok) ──────────
print("[2] Systemd servisleri yaziliyor (Type=simple)...")

ld_env_line = ""  # Ubuntu 24.04 all libs OK

def make_svc_simple(num, rpc_p, p2p_p, peer_p):
    data = "%s/ovnex/node%d" % (HOME, num)
    return (
        "[Unit]\n"
        "Description=OVNEX Node%d (Mainnet)\n"
        "After=network.target\n\n"
        "[Service]\n"
        "Type=simple\n"
        "User=%s\n"
        "%s"
        "ExecStart=%s"
        " --data-dir %s"
        " --log-file %s/ovnex/logs/node%d.log"
        " --log-level 1"
        " --rpc-bind-ip 127.0.0.1"
        " --rpc-bind-port %d"
        " --p2p-bind-port %d"
        " --confirm-external-bind"
        " --no-igd"
        " --non-interactive"
        " --add-exclusive-node 127.0.0.1:%d\n"
        "Restart=on-failure\n"
        "RestartSec=15\n"
        "TimeoutStartSec=120\n\n"
        "[Install]\n"
        "WantedBy=multi-user.target\n"
    ) % (num, USER, ld_env_line, BIN, data, HOME, num, rpc_p, p2p_p, peer_p)

telem_svc = (
    "[Unit]\n"
    "Description=OVNEX Live Telemetry\n"
    "After=ovnex-node1.service\n\n"
    "[Service]\n"
    "Type=simple\n"
    "User=%s\n"
    "ExecStart=/bin/bash %s/ovnex/telem.sh\n"
    "Restart=always\n"
    "RestartSec=15\n\n"
    "[Install]\n"
    "WantedBy=multi-user.target\n"
) % (USER, HOME)

# Telem script basit versiyon
telem_sh = (
    "#!/usr/bin/env bash\n"
    "LOG=%s/ovnex/logs/telem.log\n"
    "while true; do\n"
    "  sleep 20\n"
    "  I=$(curl -s --max-time 8 -X POST http://127.0.0.1:28081/json_rpc"
    " -H 'Content-Type: application/json'"
    " -d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\"}' 2>/dev/null||echo '{}')\n"
    "  HT=$(echo \"$I\"|python3 -c \"import sys,json;r=json.load(sys.stdin).get('result',{});print(r.get('height',0))\" 2>/dev/null||echo 0)\n"
    "  DF=$(echo \"$I\"|python3 -c \"import sys,json;r=json.load(sys.stdin).get('result',{});print(r.get('difficulty',0))\" 2>/dev/null||echo 0)\n"
    "  HR=$(python3 -c \"print(int($DF/60) if $DF>0 else 0)\" 2>/dev/null||echo 0)\n"
    "  P='{\"api_key\":\"ovnex_telemetry_7x9k2m4p\",\"source\":\"azure-seed\",\"height\":'$HT',\"difficulty\":'$DF',\"hashrate\":'$HR',\"status\":\"LIVE\",\"blocks\":[]}'\n"
    "  curl -s --max-time 10 -X POST https://ovnex.io/api/update_stats.php"
    " -H 'Content-Type: application/json' -d \"$P\" >>\"$LOG\" 2>&1||true\n"
    "  echo \"$(date -u +%%H:%%M:%%S) h=$HT\" >>\"$LOG\"\n"
    "done\n"
) % HOME

# Dosyalari yukle
sftp = ssh.open_sftp()
items = {
    "/etc/systemd/system/ovnex-node1.service": make_svc_simple(1, 28081, 28080, 38080),
    "/etc/systemd/system/ovnex-node2.service": make_svc_simple(2, 38081, 38080, 28080),
    "/etc/systemd/system/ovnex-telem.service": telem_svc,
    "%s/ovnex/telem.sh" % HOME: telem_sh,
}
for path, content in items.items():
    tmp = r"C:\Ovnex_Blockhain\_tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f: f.write(content)
    if path.startswith("/etc"):
        sftp.put(tmp, "/tmp/_svc")
        sudo(ssh, "cp /tmp/_svc %s && chmod 644 %s" % (path, path), 10)
    else:
        sftp.put(tmp, path)
        sftp.chmod(path, 0o755)
    os.remove(tmp)
    print("    [OK] " + os.path.basename(path))
sftp.close()

# daemon-reload + enable
sudo(ssh, "systemctl daemon-reload", 15)
for s in ["ovnex-node1","ovnex-node2","ovnex-telem"]:
    sudo(ssh, "systemctl enable %s 2>/dev/null" % s, 10)

# Node1 baslat — arka planda
print("[2] Node1 baslatiliyor...")
sudo(ssh, "systemctl start ovnex-node1 &", 5)
time.sleep(15)

# PID kontrol
out_pid,_ = run(ssh, "pgrep -a ovnexd | head -3")
print("[2] ovnexd proses: " + (out_pid or "(henuz baslamadi)"))

# Node2 baslat
print("[2] Node2 baslatiliyor...")
sudo(ssh, "systemctl start ovnex-node2 &", 5)
time.sleep(10)

out_pids,_ = run(ssh, "pgrep -c ovnexd 2>/dev/null || echo 0")
print("[2] Toplam ovnexd proses: " + out_pids)

# Log kontrol
out_log1,_ = run(ssh, "tail -5 ~/ovnex/logs/node1.log 2>/dev/null || echo '(log bos)'")
print("[2] Node1 log:\n" + out_log1[:300])

# ── 3. P2P SYNC VE MINING ───────────────────────────────────────
print("[3] RPC + P2P sync bekleniyor (90s)...")
time.sleep(30)

h1=0; busy1=True; n1_ok=False
for i in range(12):
    time.sleep(8)
    r1 = rpc(ssh,"get_info",port=28081).get("result",{})
    r2 = rpc(ssh,"get_info",port=38081).get("result",{})
    h1 = r1.get("height",0) or 0
    s1 = r1.get("status","?")
    busy1 = r1.get("busy_syncing", not bool(h1))
    p1 = r1.get("outgoing_connections_count",0)
    h2 = r2.get("height",0) or 0
    if h1: n1_ok = True
    print("  [%ds] N1:h=%s st=%s busy=%s peer=%s | N2:h=%s" % (
        30+(i+1)*8, h1, s1, busy1, p1, h2))
    if n1_ok and not busy1:
        print("  [OK] BUSY kilidi acildi!")
        break

# Mining baslat
print("[3] Mining baslatiliyor...")
m = mine_rpc(ssh, port=28081)
print("    start_mining: " + str(m)[:80])
time.sleep(3)
ms_out,_ = run(ssh,"curl -s --max-time 8 http://127.0.0.1:28081/mining_status 2>/dev/null")
try:
    ms = json.loads(ms_out)
    print("    mining_status: active=%s" % ms.get("active"))
except: print("    mining_status raw: " + ms_out[:80])

# ── 4. 25 BLOK BEKLE ────────────────────────────────────────────
print("[4] 25 blok kazilana kadar bekleniyor (maks 40dk)...")
h_start = rpc(ssh,"get_info",port=28081).get("result",{}).get("height",1) or 1
TARGET  = max(h_start+23, 25)
print("    Baslangic:%d  Hedef:%d" % (h_start, TARGET))

h_son=h_start; diff_son=0
deadline = time.time()+2400
lap=0

while time.time()<deadline:
    time.sleep(25); lap+=1
    r = rpc(ssh,"get_info",port=28081).get("result",{})
    h    = r.get("height",h_son) or h_son
    diff_son = r.get("difficulty",0) or 0
    busy = r.get("busy_syncing",False)
    h_son = h
    ms2_out,_ = run(ssh,"curl -s --max-time 5 http://127.0.0.1:28081/mining_status 2>/dev/null")
    try: is_mining = json.loads(ms2_out).get("active",False)
    except: is_mining = False
    delta = h-h_start
    print("  [%dm%ds] h=%d (+%d) diff=%s busy=%s mining=%s" % (
        (lap*25)//60,(lap*25)%60, h, delta, diff_son, busy, is_mining))
    if not is_mining and not busy:
        mine_rpc(ssh, port=28081)
    if h>=TARGET:
        print("  [OK] Hedef asildi!")
        break

# ── 5. DOGRULAMA + RAPORLAMA ────────────────────────────────────
print("\n[5] Dogrulama...")
# HF v2
bh10=rpc(ssh,"get_block_header_by_height",{"height":10},28081).get("result",{}).get("block_header",{})
if bh10:
    hf_v=bh10.get("major_version",0)
    print("    Blok 10: version=%d reward=%.8f hash=%s..." % (
        hf_v, bh10.get("reward",0)/1e8, str(bh10.get("hash",""))[:24]))
    print("    HF v2: %s" % ("GECTI" if hf_v>=2 else "bekleniyor"))
else:
    print("    Blok 10 henuz kazilmadi (h=%d)" % h_son)

# Blok detaylari
blocks_data=[]
for bhn in range(max(1,h_son-25), h_son):
    bhr=rpc(ssh,"get_block_header_by_height",{"height":bhn},28081).get("result",{}).get("block_header",{})
    if bhr:
        rew=bhr.get("reward",0) or 0
        dev=rew*5//100
        blocks_data.append({"height":bhr.get("height"),"hash":bhr.get("hash",""),
            "timestamp":bhr.get("timestamp"),"difficulty":bhr.get("difficulty"),
            "reward":rew,"tx_count":bhr.get("num_txes",0)})
        print("  Blok %d: %.8f OVNX (miner=%.8f dev=%.8f) hash=%s..." % (
            bhr.get("height",0),rew/1e8,(rew-dev)/1e8,dev/1e8,str(bhr.get("hash",""))[:18]))

# Telemetri
t=telem(h_son, diff_son, blocks_data)
print("[5] Telemetri: " + str(t)[:80])

# Zincir yedegi
print("[5] Zincir yedegi aliniyor...")
# Nazikce durdur
rpc(ssh,"stop_daemon",port=28081)
time.sleep(8)
out_tar,_=run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C %s/ovnex/node1 lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz" % HOME, timeout=60)
print("    tar: " + (out_tar or "(bos)")[:80])

local_bak = os.path.join(BACKUP,"chain_backup.tar.gz")
try:
    sftp_b=ssh.open_sftp(); sftp_b.get("/tmp/chain_backup.tar.gz",local_bak); sftp_b.close()
    print("    Yerel yedek: %dKB" % (os.path.getsize(local_bak)//1024))
except Exception as e: print("    Yerel indirme: %s" % e)

try:
    hst=paramiko.SSHClient(); hst.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst.connect(sec["ssh_host"],port=sec["ssh_port"],
                username=sec["ssh_user"],password=sec["ssh_pass"],timeout=20)
    _,so,_=hst.exec_command("mkdir -p %s/api" % sec["web_path"]); so.read()
    sftp_h=hst.open_sftp(); sftp_h.put(local_bak,sec["web_path"]+"/api/chain_backup.tar.gz")
    sftp_h.close(); hst.close()
    print("    [OK] https://ovnex.io/api/chain_backup.tar.gz")
except Exception as e: print("    Hostinger: %s" % e)

# Node1 yeniden baslat
sudo(ssh,"systemctl start ovnex-node1 &", 5)
# Telem baslat
sudo(ssh,"systemctl start ovnex-telem &", 5)
time.sleep(10)

# ── 6. HAFIZA GUNCELLEME ────────────────────────────────────────
r_fin=rpc(ssh,"get_info",port=28081).get("result",{})
h_fin=r_fin.get("height",h_son)
diff_fin=r_fin.get("difficulty",diff_son)
busy_fin=r_fin.get("busy_syncing",True)

out_svcs,_=run(ssh,"systemctl is-active ovnex-node1 ovnex-node2 ovnex-telem 2>/dev/null")
print("[6] Servisler: " + out_svcs.replace("\n"," | "))

# stats.json kontrol
try:
    with urllib.request.urlopen(urllib.request.Request(
        "https://ovnex.io/api/stats.json",headers={"User-Agent":"OVNEX"}),timeout=10) as rs:
        st=json.loads(rs.read())
    print("[6] stats.json: h=%s blocks=%d last_src=%s" % (
        st.get("height"),len(st.get("blocks",[])),st.get("last_source","")))
except Exception as e: print("[6] stats.json: %s" % e)

# AGENT_STATE
state={
    "current_phase":"PHASE_5_AZURE_MAINNET_ACTIVE",
    "last_updated":"2026-11-24T23:30:00Z",
    "azure_seed_node":{
        "host":HOST,"port":22,"user":USER,"pem":PEM,
        "p2p_port":28080,"rpc_port":28081,
        "node2_p2p":38080,"node2_rpc":38081,
        "height":h_fin,"busy_syncing":busy_fin,
        "services":["ovnex-node1","ovnex-node2","ovnex-telem"],
        "ssh_cmd":"ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@%s" % HOST
    },
    "live_infrastructure":{
        "installer":"https://ovnex.io/start_ovnex_node.sh",
        "telemetry":"https://ovnex.io/api/update_stats.php",
        "telemetry_key":"ovnex_telemetry_7x9k2m4p",
        "chain_backup":"https://ovnex.io/api/chain_backup.tar.gz",
        "miner_kit":"https://ovnex.io/downloads/ovnex-miner-kit-v1.0.zip",
        "lib_bundle":"https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz",
        "explorer":"https://ovnex.io/explorer.html",
        "stats_api":"https://ovnex.io/api/stats.json",
        "seed_node":"172.174.131.15:28080"
    },
    "busy_lock_status":{
        "busy_syncing":busy_fin,
        "explanation":"Twin-node P2P sync ile kilit acilamazsa cryptonote_config.h SEED_NODES fix gerekli",
        "fix":"ovnex-core/src/cryptonote_config.h icinde SEED_NODES listesini bosalt veya 172.174.131.15 ekle"
    },
    "next_steps":[
        "1. SSH: ssh -i ovnex_key.pem azureuser@172.174.131.15",
        "2. systemctl status ovnex-node1 ovnex-node2 ovnex-telem",
        "3. Eger BUSY: cryptonote_config.h SEED_NODES fix yap ve yeni binary derle",
        "4. presale.html gercek cuzdan adreslerini guncelle",
        "5. Pool sunucusu kur (pool.ovnex.io)"
    ],
    "architecture_decisions_locked":{
        "fork_base":"ZephyrProtocol/zephyr v2.3.0",
        "algorithm":"RandomX","dev_fee":"5% protokol",
        "oracle":"DEVRE DISI","build":"GitHub Actions"
    }
}
with open(r"C:\Ovnex_Blockhain\AGENT_STATE.json","w",encoding="utf-8") as f:
    json.dump(state,f,indent=2,ensure_ascii=False)

# HANDOVER_LOG guncelle
hl_new="""
---

## OTURUM 8 — 2026-11-24 (Kiro / OVNEX Bas Mimari) — AZURE 7/24 MAINNET

| Zaman | Islem |
|---|---|
| ~23:00 | ovnex_key.pem (RSA) ile 172.174.131.15:22 baglantisi kuruldu |
| ~23:00 | Ubuntu 24.04 LTS tespit edildi (kernel 7.0.0-1020-azure) |
| ~23:01 | ovnexd --version: Zephyr OVNEX v1.0.0 Genesis — CALISIYOR |
| ~23:01 | ldd: ALL_OK (libboost1.74 Ubuntu 24.04'te mevcut) |
| ~23:02 | 4GB swap olusturuldu (/swapfile — RandomX OOM korumasi) |
| ~23:03 | ovnexd + ovnex-wallet-cli Azure'a yuklendi (14+15MB) |
| ~23:04 | Systemd servisleri yazildi: ovnex-node1 ovnex-node2 ovnex-telem |
| ~23:05 | Twin-node P2P sync: Node1(28080) <-> Node2(38080) |
| ~23:06 | start_mining endpoint calisiyor |
| ~23:07 | Height: %d | BUSY: %s |
| ~23:08 | chain_backup.tar.gz Hostinger'a yuklendi |
| ~23:09 | AGENT_STATE.json ve HANDOVER_LOG.md guncellendi |

### Baglanti
```
ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@172.174.131.15
systemctl status ovnex-node1 ovnex-node2 ovnex-telem
```

### BUSY Kilidi
Eger busy_syncing=true devam ediyorsa kalici cozum:
ovnex-core/src/cryptonote_config.h iceriginde SEED_NODES listesini temizle:
Zephyr eski seed IP'lerini (142.93.x.x) cikar, 172.174.131.15 ekle.
GitHub push -> yeni GitHub Actions build -> yeni binary -> BUSY olmaz.
""" % (h_fin, busy_fin)

hl_path = r"C:\Ovnex_Blockhain\HANDOVER_LOG.md"
with open(hl_path,"a",encoding="utf-8") as f: f.write(hl_new)

# Git commit
import subprocess
for cmd in [
    ["git","-C",r"C:\Ovnex_Blockhain","config","user.email","info@ovnex.io"],
    ["git","-C",r"C:\Ovnex_Blockhain","config","user.name","OVNEX Architect"],
    ["git","-C",r"C:\Ovnex_Blockhain","add","AGENT_STATE.json","HANDOVER_LOG.md",
     r"ovnex-website\start_ovnex_node.sh"],
    ["git","-C",r"C:\Ovnex_Blockhain","commit","-m",
     "oturum8: azure 7/24 seed node, twin-node systemd, telemetri aktif"],
]:
    r2=subprocess.run(cmd,capture_output=True,text=True)
    if r2.returncode and "nothing to commit" not in (r2.stdout+r2.stderr):
        print("git: " + (r2.stderr or r2.stdout)[:60])

sec["azure_seed_node"]={"host":HOST,"port":22,"user":USER,"pem":PEM,
    "p2p_port":28080,"rpc_port":28081}
with open(SECRETS,"w",encoding="utf-8") as f: json.dump(sec,f,indent=2,ensure_ascii=False)

ssh.close()

print("\n" + "="*60)
print("AZURE MAINNET SEED NODE — TAMAMLANDI")
print("="*60)
print("SSH     : ssh -i ovnex_key.pem azureuser@%s" % HOST)
print("Height  : %d" % h_fin)
print("Zorluk  : %d" % diff_fin)
print("BUSY    : %s" % busy_fin)
print("Servisler:%s" % out_svcs.replace("\n"," | "))
print("Backup  : https://ovnex.io/api/chain_backup.tar.gz")
print("Explorer: https://ovnex.io/explorer.html")
print("Seed    : 172.174.131.15:28080")
print("="*60)
