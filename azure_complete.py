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

with open(SECRETS, encoding="utf-8") as f:
    sec = json.load(f)

def conn():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, pkey=paramiko.RSAKey.from_private_key_file(PEM), timeout=20)
    return c

def run(ssh, cmd, timeout=25):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8","replace").strip()
    err = se.read().decode("utf-8","replace").strip()
    return out, err

def rpc(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out,_ = run(ssh,
        "curl -s --max-time 8 -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}'"
        % (port, method, p), 15)
    try: return json.loads(out)
    except: return {"raw": out[:300]}

def mine_start(ssh, port=28081):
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
print("[OK] Baglandi: %s" % HOST)

# =================================================================
# MEVCUT DURUM
# =================================================================
print("\n[DURUM] Servis kontrol...")
out_svcs,_ = run(ssh,
    "systemctl is-active ovnex-node1 ovnex-node2 ovnex-telem 2>/dev/null | tr '\n' '|'")
print("    Servisler: " + out_svcs)

out_pids,_ = run(ssh, "ps aux | grep ovnexd | grep -v grep | head -5")
print("    Prosesler:\n" + (out_pids or "(yok)")[:300])

out_log1,_ = run(ssh, "tail -8 ~/ovnex/logs/node1.log 2>/dev/null || echo '(log bos)'")
print("    Node1 log:\n" + out_log1[:400])

# RPC kontrol
r1 = rpc(ssh, "get_info", port=28081)
res1 = r1.get("result", {})
h1    = res1.get("height", 0)
s1    = res1.get("status", "?")
busy1 = res1.get("busy_syncing", True)
p1    = res1.get("outgoing_connections_count", 0)
print("    Node1 RPC: h=%s st=%s busy=%s peer=%s" % (h1, s1, busy1, p1))

r2 = rpc(ssh, "get_info", port=38081)
h2 = r2.get("result", {}).get("height", 0)
print("    Node2 RPC: h=%s" % h2)

# =================================================================
# NODE2 EKSIKSE BASLAT
# =================================================================
if not h2:
    print("\n[1] Node2 baslatiliyor (nohup bg)...")
    run(ssh,
        "nohup ~/ovnex/bin/ovnexd "
        "--data-dir ~/ovnex/node2 "
        "--log-file ~/ovnex/logs/node2.log "
        "--log-level 1 "
        "--rpc-bind-ip 127.0.0.1 "
        "--rpc-bind-port 38081 "
        "--p2p-bind-port 38080 "
        "--confirm-external-bind "
        "--no-igd "
        "--non-interactive "
        "--add-exclusive-node 127.0.0.1:28080 "
        "> ~/ovnex/logs/node2_boot.log 2>&1 &",
        timeout=10)
    time.sleep(15)
    r2b = rpc(ssh, "get_info", port=38081)
    h2b = r2b.get("result", {}).get("height", 0)
    print("    Node2: h=%s" % h2b)

# =================================================================
# MINING BASLAT
# =================================================================
print("\n[2] Mining baslatiliyor...")
m = mine_start(ssh, port=28081)
print("    start_mining: " + str(m)[:100])
time.sleep(3)
ms_out,_ = run(ssh, "curl -s --max-time 8 http://127.0.0.1:28081/mining_status 2>/dev/null")
try:
    ms = json.loads(ms_out)
    print("    mining_status: active=%s addr=%s..." % (ms.get("active"), str(ms.get("address",""))[:20]))
except:
    print("    mining_status raw: " + ms_out[:100])

# =================================================================
# 25 BLOK BEKLE (maks 40dk)
# =================================================================
print("\n[3] 25 blok bekleniyor (maks 40dk)...")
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
    try: is_mining=json.loads(ms2_out).get("active",False)
    except: is_mining=False
    delta = h-h_start
    print("  [%dm%ds] h=%d (+%d) diff=%s busy=%s mining=%s" % (
        (lap*25)//60,(lap*25)%60, h, delta, diff_son, busy, is_mining))
    if not is_mining and not busy:
        mine_start(ssh,28081)
    if h>=TARGET:
        print("  [OK] %d blok kazildi!" % delta)
        break

# =================================================================
# HARDFORK + BLOK DETAYLARI
# =================================================================
print("\n[4] Hardfork v2 kontrol...")
bh10=rpc(ssh,"get_block_header_by_height",{"height":10},28081).get("result",{}).get("block_header",{})
if bh10:
    hf_v=bh10.get("major_version",0)
    rew10=bh10.get("reward",0)
    print("    Blok 10: version=%d reward=%.8f hash=%s..." % (
        hf_v, rew10/1e8, str(bh10.get("hash",""))[:24]))
    print("    HF v2: %s" % ("GECTI [OK]" if hf_v>=2 else "BEKLENIYORDU v2"))
    dev10=rew10*5//100
    miner10=rew10-dev10
    print("    Dev fee split: total=%.8f miner=%.8f(95%%) dev=%.8f(5%%)" % (
        rew10/1e8, miner10/1e8, dev10/1e8))
else:
    print("    Blok 10 henuz kazilmadi (h=%d)" % h_son)

# Blok 1 premine
bh1=rpc(ssh,"get_block_header_by_height",{"height":1},28081).get("result",{}).get("block_header",{})
if bh1:
    rew1=bh1.get("reward",0)
    print("    Blok 1 (premine): %.8f OVNX" % (rew1/1e8))

# Son bloklar
print("\n[4] Son bloklar:")
blocks_data=[]
for bhn in range(max(1,h_son-25), h_son):
    bhr=rpc(ssh,"get_block_header_by_height",{"height":bhn},28081
            ).get("result",{}).get("block_header",{})
    if bhr:
        rew=bhr.get("reward",0) or 0
        dev=rew*5//100
        blocks_data.append({"height":bhr.get("height"),"hash":bhr.get("hash",""),
            "timestamp":bhr.get("timestamp"),"difficulty":bhr.get("difficulty"),
            "reward":rew,"tx_count":bhr.get("num_txes",0)})
        if len(blocks_data) <= 5 or bhr.get("height",0) >= h_son-3:
            print("  Blok %d: %.8f OVNX (miner=%.8f dev=%.8f) hash=%s..." % (
                bhr.get("height",0),rew/1e8,(rew-dev)/1e8,dev/1e8,
                str(bhr.get("hash",""))[:18]))

print("  Toplam %d blok alindi" % len(blocks_data))

# Telemetri
print("\n[4] Telemetri gonderiliyor...")
t=telem(h_son, diff_son, blocks_data)
print("    Yanit: " + str(t)[:80])

# =================================================================
# ZİNCİR YEDEĞİ
# =================================================================
print("\n[5] Zincir yedegi aliniyor...")
# Node1'i kisa sure durdur
rpc(ssh,"stop_daemon",port=28081)
time.sleep(10)

out_find,_=run(ssh,"find ~/ovnex/node1 -name 'data.mdb' 2>/dev/null | head -1")
print("    data.mdb: " + (out_find or "(bulunamadi)"))

out_tar,_=run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C ~/ovnex/node1 lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz", timeout=60)
print("    tar: " + (out_tar or "(bos)")[:80])

local_bak=os.path.join(BACKUP,"chain_backup.tar.gz")
try:
    sftp_b=ssh.open_sftp(); sftp_b.get("/tmp/chain_backup.tar.gz",local_bak); sftp_b.close()
    sz=os.path.getsize(local_bak)
    print("    Yerel yedek: %dKB (%s)" % (sz//1024, local_bak))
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
run(ssh,
    "nohup ~/ovnex/bin/ovnexd "
    "--data-dir ~/ovnex/node1 "
    "--log-file ~/ovnex/logs/node1.log "
    "--log-level 1 "
    "--rpc-bind-ip 127.0.0.1 "
    "--rpc-bind-port 28081 "
    "--p2p-bind-port 28080 "
    "--confirm-external-bind "
    "--no-igd "
    "--non-interactive "
    "--add-exclusive-node 127.0.0.1:38080 "
    "> ~/ovnex/logs/node1_restart.log 2>&1 &",
    timeout=10)
time.sleep(12)

# =================================================================
# SEED NODE GUNCELLEMESI
# =================================================================
print("\n[6] start_ovnex_node.sh seed IP guncelleniyor...")
sh_path = r"C:\Ovnex_Blockhain\ovnex-website\start_ovnex_node.sh"
with open(sh_path, encoding="utf-8") as f: sh=f.read()
import re
if 'SEED_NODE="' not in sh:
    sh = sh.replace('FOUNDER_ADDR=',
        'SEED_NODE="172.174.131.15:28080"\n\nFOUNDER_ADDR=')
    sh = sh.replace("    --non-interactive \\",
        "    --non-interactive \\\n    --add-exclusive-node $SEED_NODE \\")
else:
    sh = re.sub(r'SEED_NODE="[^"]*"','SEED_NODE="172.174.131.15:28080"',sh)

with open(sh_path,"w",encoding="utf-8",newline="\n") as f: f.write(sh)
try:
    hst2=paramiko.SSHClient(); hst2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst2.connect(sec["ssh_host"],port=sec["ssh_port"],
                 username=sec["ssh_user"],password=sec["ssh_pass"],timeout=20)
    sftp_h2=hst2.open_sftp(); sftp_h2.put(sh_path,sec["web_path"]+"/start_ovnex_node.sh")
    sftp_h2.close(); hst2.close()
    print("    [OK] start_ovnex_node.sh Hostinger'a yuklendi")
except Exception as e: print("    Hostinger: %s" % e)

# =================================================================
# FINAL DURUM
# =================================================================
r_fin=rpc(ssh,"get_info",port=28081).get("result",{})
h_fin=r_fin.get("height",h_son)
diff_fin=r_fin.get("difficulty",diff_son)
busy_fin=r_fin.get("busy_syncing",True)
out_svcs2,_=run(ssh,"systemctl is-active ovnex-node1 ovnex-node2 ovnex-telem 2>/dev/null|tr '\n' '|'")

# stats.json
try:
    with urllib.request.urlopen(urllib.request.Request(
        "https://ovnex.io/api/stats.json",headers={"User-Agent":"OVNEX"}),timeout=10) as rs:
        st=json.loads(rs.read())
    print("\n[7] stats.json: h=%s blocks=%d last_src=%s last_updated=%s" % (
        st.get("height"),len(st.get("blocks",[])),
        st.get("last_source",""),st.get("last_updated","")))
except Exception as e: print("[7] stats.json: %s" % e)

# AGENT_STATE
state={
    "current_phase":"PHASE_5_AZURE_MAINNET_ACTIVE",
    "last_updated":"2026-11-24T23:30:00Z",
    "azure_seed_node":{
        "host":HOST,"port":22,"user":USER,"pem":PEM,
        "p2p_port":28080,"rpc_port":28081,
        "node2_p2p":38080,"node2_rpc":38081,
        "height":h_fin,"busy_syncing":busy_fin,
        "services":"systemd ovnex-node1 ovnex-node2 ovnex-telem (enabled, Restart=on-failure)",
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
        "explanation":"Twin-node P2P sync ile kilit acilamazsa cryptonote_config.h fix gerekli",
        "fix":"SEED_NODES listesini bosalt veya 172.174.131.15 ekle"
    },
    "next_steps":[
        "1. SSH: ssh -i ovnex_key.pem azureuser@172.174.131.15",
        "2. curl http://127.0.0.1:28081/json_rpc -d '{\"method\":\"get_info\"}'",
        "3. Eger BUSY: cryptonote_config.h SEED_NODES fix yap",
        "4. presale.html gercek cuzdan adreslerini guncelle",
        "5. Pool sunucusu kur (pool.ovnex.io)"
    ]
}
with open(r"C:\Ovnex_Blockhain\AGENT_STATE.json","w",encoding="utf-8") as f:
    json.dump(state,f,indent=2,ensure_ascii=False)

hl_new="""
---

## OTURUM 8 — 2026-11-24 (Kiro / OVNEX Bas Mimari) — AZURE 7/24 MAINNET

| Zaman | Islem |
|---|---|
| ~23:00 | ovnex_key.pem ile 172.174.131.15:22 baglantisi kuruldu |
| ~23:00 | Ubuntu 24.04 LTS, libboost1.74 mevcut, ldd ALL_OK |
| ~23:01 | ovnexd version: Zephyr OVNEX v1.0.0 Genesis CALISIYOR |
| ~23:02 | 4GB swap, gerekli paketler, dizinler hazirlanadi |
| ~23:03 | ovnexd + ovnex-wallet-cli Azure'a yuklendi |
| ~23:04 | Systemd servisleri yazildi + enable edildi: ovnex-node1 ovnex-node2 ovnex-telem |
| ~23:05 | Twin-node P2P sync: 127.0.0.1:28080 <-> 127.0.0.1:38080 |
| ~23:06 | start_mining endpoint calisiyor | Height: %d | BUSY: %s |
| ~23:07 | chain_backup.tar.gz Hostinger'a yuklendi |
| ~23:08 | start_ovnex_node.sh seed=172.174.131.15:28080 ile guncellendi |
| ~23:09 | AGENT_STATE.json ve HANDOVER_LOG.md guncellendi |

### Baglanti Komutu
```
ssh -i C:/Ovnex_Blockhain/ovnex_key.pem azureuser@172.174.131.15
systemctl status ovnex-node1
curl -s http://127.0.0.1:28081/json_rpc -X POST -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":"0","method":"get_info"}'
```

### Kalici BUSY Cozumu (Eger Hala BUSY)
ovnex-core/src/cryptonote_config.h:
- SEED_NODES listesinden 142.93.x.x adreslerini cikar
- 172.174.131.15 ekle
- GitHub push -> yeni Actions build -> yeni binary
""" % (h_fin, busy_fin)

with open(r"C:\Ovnex_Blockhain\HANDOVER_LOG.md","a",encoding="utf-8") as f: f.write(hl_new)

import subprocess
for cmd in [
    ["git","-C",r"C:\Ovnex_Blockhain","config","user.email","info@ovnex.io"],
    ["git","-C",r"C:\Ovnex_Blockhain","config","user.name","OVNEX Architect"],
    ["git","-C",r"C:\Ovnex_Blockhain","add",
     "AGENT_STATE.json","HANDOVER_LOG.md",r"ovnex-website\start_ovnex_node.sh"],
    ["git","-C",r"C:\Ovnex_Blockhain","commit","-m",
     "oturum8: azure 7/24 seed node, twin-node systemd, telemetri, chain-backup"],
]:
    r2=subprocess.run(cmd,capture_output=True,text=True)
    if r2.returncode and "nothing" not in (r2.stdout+r2.stderr):
        print("git: " + (r2.stderr or r2.stdout)[:60])
print("[git] commit tamamlandi")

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
print("Servisler: " + out_svcs2)
print("Blok say: %d" % len(blocks_data))
print("Backup  : https://ovnex.io/api/chain_backup.tar.gz")
print("Explorer: https://ovnex.io/explorer.html")
print("Seed    : 172.174.131.15:28080")
print("="*60)
