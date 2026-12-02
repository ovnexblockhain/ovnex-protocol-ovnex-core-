import paramiko, json, time, os, urllib.request

PEM    = r"C:\Ovnex_Blockhain\ovnex_key.pem"
HOST   = "172.174.131.15"
USER   = "azureuser"
BDIR   = r"C:\Ovnex_Blockhain\mainnet-launcher"
SECRETS= r"C:\Ovnex_Blockhain\.ovnex_secrets.json"
BACKUP = r"C:\Ovnex_Blockhain\mainnet-launcher\chain-backup"
os.makedirs(BACKUP, exist_ok=True)
FOUNDER = "WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"

with open(SECRETS, encoding="utf-8") as f:
    sec = json.load(f)

def conn():
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, 22, USER, pkey=paramiko.RSAKey.from_private_key_file(PEM), timeout=15)
    return c

def run(ssh, cmd, timeout=30):
    _, so, se = ssh.exec_command(cmd, timeout=timeout, get_pty=False)
    out = so.read().decode("utf-8","replace").strip()
    err = se.read().decode("utf-8","replace").strip()
    return out, err

def sudo(ssh, cmd, timeout=60):
    return run(ssh, "sudo DEBIAN_FRONTEND=noninteractive %s" % cmd, timeout)

def rpc(ssh, method, params=None, port=28081):
    p = json.dumps(params) if params else "{}"
    out,_ = run(ssh,
        "curl -s --max-time 8 -X POST http://127.0.0.1:%d/json_rpc "
        "-H 'Content-Type: application/json' "
        "-d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"%s\",\"params\":%s}'"
        % (port, method, p), 15)
    try: return json.loads(out)
    except: return {"raw": out[:200]}

def mine(ssh, port=28081):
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

HOME = "/home/%s" % USER
print("[0] Baglantı kuruldu:", conn() and "OK")
ssh = conn()

# ── ADIM 1: PAKETLER (sadece eksikler) ─────────────────────────
print("\n[1] Eksik paketler kuruluyor...")
# apt-get update (kisa)
out,_ = sudo(ssh, "apt-get update -qq -o Acquire::ForceIPv4=true 2>&1 | tail -1", timeout=60)
print("    update: " + out[:60])

# Sadece eksik olanlar
pkg = "libzmq5 libsodium23 libunbound8 libhidapi-libusb0 libssl3 curl screen"
out2,err2 = sudo(ssh,
    "apt-get install -y -qq --no-install-recommends %s 2>&1 | tail -2" % pkg, timeout=90)
print("    install: " + (out2 or err2 or "OK")[:80])

# Swap (4GB)
out3,_ = run(ssh, "swapon --show 2>/dev/null | wc -l")
if int(out3 or "0") <= 1:
    print("    Swap olusturuluyor (4GB)...")
    for c in [
        "fallocate -l 4G /swapfile 2>/dev/null || dd if=/dev/zero of=/swapfile bs=1M count=4096 status=none",
        "chmod 600 /swapfile && mkswap /swapfile -q && swapon /swapfile",
        "grep -q swapfile /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab"
    ]:
        sudo(ssh, c, timeout=120)
    out4,_ = run(ssh, "free -h | awk '/^Swap/{print $2}'")
    print("    Swap: " + out4)

# Dizinler
run(ssh, "mkdir -p ~/ovnex/bin ~/ovnex/node1/lmdb ~/ovnex/node2/lmdb ~/ovnex/logs ~/ovnex/wallet")
print("    Dizinler OK")

# ── ADIM 2: BINARY YUKLE ────────────────────────────────────────
print("\n[2] Binary yukleniyor...")
sftp = ssh.open_sftp()
for fname in ["ovnexd","ovnex-wallet-cli"]:
    lp = os.path.join(BDIR, fname)
    if not os.path.exists(lp):
        lp = os.path.join(BDIR, "linux-v1.0.0", fname)
    if os.path.exists(lp):
        rp = "%s/ovnex/bin/%s" % (HOME, fname)
        sftp.put(lp, rp)
        sftp.chmod(rp, 0o755)
        print("    [OK] %s (%dMB)" % (fname, os.path.getsize(lp)//1024//1024))
sftp.close()

# ldd + versiyon
out_ldd,_ = run(ssh, "ldd ~/ovnex/bin/ovnexd 2>&1 | grep 'not found' || echo ALL_OK")
print("    ldd: " + out_ldd[:100])
out_ver,_ = run(ssh, "~/ovnex/bin/ovnexd --version 2>&1 | head -1")
print("    version: " + (out_ver or "?")[:80])

# ── ADIM 3: SYSTEMD SERVISLERI ───────────────────────────────────
print("\n[3] Systemd servisleri yaziliyor...")
BIN = "%s/ovnex/bin/ovnexd" % HOME

ld_env = ""
if "not found" in out_ldd:
    ld_env = "Environment=LD_LIBRARY_PATH=%s/ovnex/lib\n" % HOME

def make_svc(node_num, rpc_p, p2p_p, peer_p, data_dir):
    return """[Unit]
Description=OVNEX Node{num}
After=network.target
[Service]
Type=forking
User={user}
{ld}ExecStart={bin} --data-dir {data} --log-file {home}/ovnex/logs/node{num}.log --log-level 1 --rpc-bind-ip 127.0.0.1 --rpc-bind-port {rpc} --p2p-bind-port {p2p} --confirm-external-bind --no-igd --non-interactive --add-exclusive-node 127.0.0.1:{peer} --detach
ExecStop=/bin/kill -SIGTERM $MAINPID
Restart=on-failure
RestartSec=15
TimeoutStopSec=60
[Install]
WantedBy=multi-user.target
""".format(num=node_num, user=USER, home=HOME, bin=BIN, data=data_dir,
           rpc=rpc_p, p2p=p2p_p, peer=peer_p, ld=ld_env)

telem_sh = """#!/usr/bin/env bash
set -euo pipefail
LOG="{h}/ovnex/logs/telem.log"
while true; do
  sleep 20
  I=$(curl -s --max-time 8 -X POST http://127.0.0.1:28081/json_rpc -H 'Content-Type: application/json' -d '{{"jsonrpc":"2.0","id":"0","method":"get_info"}}' 2>/dev/null||echo '{{}}')
  HT=$(echo "$I"|python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('result',{{}}).get('height',0))" 2>/dev/null||echo 0)
  DF=$(echo "$I"|python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('result',{{}}).get('difficulty',0))" 2>/dev/null||echo 0)
  ST=$(echo "$I"|python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('result',{{}}).get('status','?'))" 2>/dev/null||echo '?')
  HR=$(( DF / 60 )) 2>/dev/null || HR=0
  PAYLOAD='{{"api_key":"ovnex_telemetry_7x9k2m4p","source":"azure-seed","height":'$HT',"difficulty":'$DF',"hashrate":'$HR',"status":"'$ST'","blocks":[]}}'
  curl -s --max-time 10 -X POST "https://ovnex.io/api/update_stats.php" -H 'Content-Type: application/json' -d "$PAYLOAD" >>"$LOG" 2>&1 || true
  echo "$(date -u +%H:%M:%S) h=$HT d=$DF" >> "$LOG"
done
""".format(h=HOME)

telem_svc = """[Unit]
Description=OVNEX Telemetry
After=ovnex-node1.service
[Service]
Type=simple
User={user}
ExecStart=/bin/bash {home}/ovnex/telem.sh
Restart=always
RestartSec=15
[Install]
WantedBy=multi-user.target
""".format(user=USER, home=HOME)

# Dosyalari yukle ve aktiflestir
items = {
    "/etc/systemd/system/ovnex-node1.service": make_svc(1, 28081, 28080, 38080, "%s/ovnex/node1"%HOME),
    "/etc/systemd/system/ovnex-node2.service": make_svc(2, 38081, 38080, 28080, "%s/ovnex/node2"%HOME),
    "/etc/systemd/system/ovnex-telem.service": telem_svc,
    "%s/ovnex/telem.sh" % HOME: telem_sh,
}

sftp2 = ssh.open_sftp()
for path, content in items.items():
    tmp = r"C:\Ovnex_Blockhain\_tmp_svc"
    with open(tmp,"w",encoding="utf-8",newline="\n") as f: f.write(content)
    if path.startswith("/etc"):
        sftp2.put(tmp, "/tmp/_ovnex_svc")
        sudo(ssh, "cp /tmp/_ovnex_svc %s && chmod 644 %s" % (path, path))
    else:
        sftp2.put(tmp, path)
        sftp2.chmod(path, 0o755)
    os.remove(tmp)
    print("    [OK] " + path.split("/")[-1])
sftp2.close()

# systemd reload + enable + start
sudo(ssh, "systemctl daemon-reload", timeout=15)
for svc in ["ovnex-node1","ovnex-node2","ovnex-telem"]:
    sudo(ssh, "systemctl enable %s 2>/dev/null" % svc, timeout=10)
sudo(ssh, "systemctl start ovnex-node1", timeout=15)
time.sleep(6)
sudo(ssh, "systemctl start ovnex-node2", timeout=15)
time.sleep(6)
sudo(ssh, "systemctl start ovnex-telem", timeout=15)
print("    Servisler baslatildi")

# Durum kontrol
out_svc,_ = sudo(ssh, "systemctl is-active ovnex-node1 ovnex-node2 ovnex-telem 2>/dev/null")
print("    Durum: " + out_svc.replace("\n"," | "))

# ── ADIM 4: P2P SYNC VE MINING ─────────────────────────────────
print("\n[4] P2P sync bekleniyor (60s)...")
time.sleep(60)

h1=h2=0; busy1=True
for i in range(20):
    time.sleep(8)
    r1 = rpc(ssh,"get_info",port=28081).get("result",{})
    r2 = rpc(ssh,"get_info",port=38081).get("result",{})
    h1 = r1.get("height",0) or 0
    h2 = r2.get("height",0) or 0
    s1 = r1.get("status","?")
    busy1 = r1.get("busy_syncing",True)
    p1 = r1.get("outgoing_connections_count",0)
    print("  [%ds] N1:h=%s st=%s busy=%s peer=%s | N2:h=%s" % (
        (i+1)*8+60, h1, s1, busy1, p1, h2))
    if h1 and not busy1:
        print("  [OK] BUSY kilidi acildi!")
        break

# Mining
print("\n[4] Mining baslatiliyor...")
m1 = mine(ssh, port=28081)
print("    start_mining: " + str(m1)[:80])
time.sleep(3)
ms_out,_ = run(ssh,"curl -s --max-time 8 http://127.0.0.1:28081/mining_status 2>/dev/null")
try:
    ms = json.loads(ms_out)
    print("    mining_status: active=%s addr=%s..." % (ms.get("active"), str(ms.get("address",""))[:20]))
except: print("    mining_status: " + ms_out[:80])

# ── ADIM 5: 25 BLOK BEKLE ──────────────────────────────────────
print("\n[5] 25 blok bekleniyor (maks 40dk)...")
h_start = rpc(ssh,"get_info",port=28081).get("result",{}).get("height",1) or 1
TARGET  = max(h_start+23, 25)
print("    Baslangic:%d  Hedef:%d" % (h_start, TARGET))

h_son=h_start; diff_son=0
deadline = time.time()+2400

while time.time() < deadline:
    time.sleep(25)
    r = rpc(ssh,"get_info",port=28081).get("result",{})
    h    = r.get("height", h_son) or h_son
    diff_son = r.get("difficulty",0) or 0
    busy = r.get("busy_syncing",False)
    h_son = h
    ms2_out,_ = run(ssh,"curl -s --max-time 5 http://127.0.0.1:28081/mining_status 2>/dev/null")
    try: is_mining = json.loads(ms2_out).get("active",False)
    except: is_mining = False
    print("  h=%d (+%d) diff=%s busy=%s mining=%s" % (h, h-h_start, diff_son, busy, is_mining))
    if not is_mining and not busy:
        mine(ssh, port=28081)
    if h >= TARGET:
        print("  [OK] %d blok kazildi!" % (h-h_start))
        break

# Hardfork v2 kontrol
print("\n[5] Hardfork v2 kontrol (blok 10)...")
bh10 = rpc(ssh,"get_block_header_by_height",{"height":10},port=28081).get("result",{}).get("block_header",{})
if bh10:
    print("    Blok 10: version=%s reward=%.8f hash=%s..." % (
        bh10.get("major_version"), bh10.get("reward",0)/1e8, str(bh10.get("hash",""))[:24]))
else:
    print("    Blok 10 henuz kazilmadi (h=%d)" % h_son)

# Bloklar
print("[5] Son bloklar:")
blocks_data=[]
for bhn in range(max(1,h_son-25), h_son):
    bhr = rpc(ssh,"get_block_header_by_height",{"height":bhn},port=28081
              ).get("result",{}).get("block_header",{})
    if bhr:
        rew=bhr.get("reward",0) or 0
        dev=rew*5//100
        blocks_data.append({"height":bhr.get("height"),"hash":bhr.get("hash",""),
            "timestamp":bhr.get("timestamp"),"difficulty":bhr.get("difficulty"),
            "reward":rew,"tx_count":bhr.get("num_txes",0)})
        print("  Blok %d: %.8f OVNX (miner=%.8f dev=%.8f)" % (
            bhr.get("height",0),rew/1e8,(rew-dev)/1e8,dev/1e8))

# Telemetri
print("\n[5] Telemetri gonderiliyor...")
t=telem(h_son, diff_son, blocks_data)
print("    " + str(t)[:80])

# ── ADIM 6: ZİNCİR YEDEĞİ ──────────────────────────────────────
print("\n[6] Zincir yedegi aliniyor...")
# Node1 durdur
rpc(ssh,"stop_daemon",port=28081)
time.sleep(8)
sudo(ssh,"systemctl stop ovnex-node1 2>/dev/null || true",timeout=15)
time.sleep(5)

out_tar,_ = run(ssh,
    "tar czf /tmp/chain_backup.tar.gz -C %s/ovnex/node1 lmdb/ 2>/dev/null && "
    "ls -lh /tmp/chain_backup.tar.gz" % HOME, timeout=60)
print("    tar: " + (out_tar or "(bos)")[:80])

local_bak = os.path.join(BACKUP, "chain_backup.tar.gz")
try:
    sftp_b=ssh.open_sftp(); sftp_b.get("/tmp/chain_backup.tar.gz",local_bak); sftp_b.close()
    print("    Yerel yedek: %dKB" % (os.path.getsize(local_bak)//1024))
except Exception as e: print("    Yerel indirme: %s"%e)

try:
    hst=paramiko.SSHClient(); hst.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst.connect(sec["ssh_host"],port=sec["ssh_port"],username=sec["ssh_user"],password=sec["ssh_pass"],timeout=20)
    _,so,_=hst.exec_command("mkdir -p %s/api" % sec["web_path"]); so.read()
    sftp_h=hst.open_sftp(); sftp_h.put(local_bak,sec["web_path"]+"/api/chain_backup.tar.gz")
    sftp_h.close(); hst.close()
    print("    [OK] https://ovnex.io/api/chain_backup.tar.gz")
except Exception as e: print("    Hostinger: %s"%e)

sudo(ssh,"systemctl start ovnex-node1",timeout=15)
time.sleep(10)

# ── ADIM 7: SEED NODE ILANINA START_OVNEX_NODE.SH ───────────────
print("\n[7] start_ovnex_node.sh seed IP guncelleniyor (172.174.131.15)...")
sh_path = r"C:\Ovnex_Blockhain\ovnex-website\start_ovnex_node.sh"
with open(sh_path, encoding="utf-8") as f: sh = f.read()

# Seed node ekle/guncelle
if 'SEED_NODE="' not in sh:
    sh = sh.replace(
        'FOUNDER_ADDR=',
        'SEED_NODE="172.174.131.15:28080"\n\nFOUNDER_ADDR='
    )
    sh = sh.replace(
        "    --non-interactive \\",
        "    --non-interactive \\\n    --add-exclusive-node $SEED_NODE \\"
    )
else:
    import re
    sh = re.sub(r'SEED_NODE="[^"]*"','SEED_NODE="172.174.131.15:28080"',sh)

with open(sh_path,"w",encoding="utf-8",newline="\n") as f: f.write(sh)
print("    start_ovnex_node.sh guncellendi")

try:
    hst2=paramiko.SSHClient(); hst2.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    hst2.connect(sec["ssh_host"],port=sec["ssh_port"],username=sec["ssh_user"],password=sec["ssh_pass"],timeout=20)
    sftp_h2=hst2.open_sftp(); sftp_h2.put(sh_path,sec["web_path"]+"/start_ovnex_node.sh")
    sftp_h2.close(); hst2.close()
    print("    [OK] Hostinger guncellendi")
except Exception as e: print("    Hostinger: %s"%e)

# UFW
sudo(ssh,"ufw allow 22/tcp comment 'SSH' 2>/dev/null || true",10)
sudo(ssh,"ufw allow 28080/tcp comment 'OVNEX-P2P' 2>/dev/null || true",10)
sudo(ssh,"ufw --force enable 2>/dev/null || true",10)

# ── FINAL ───────────────────────────────────────────────────────
r_fin=rpc(ssh,"get_info",port=28081).get("result",{})
h_fin=r_fin.get("height",h_son)
diff_fin=r_fin.get("difficulty",diff_son)
busy_fin=r_fin.get("busy_syncing",True)

out_svcs,_=sudo(ssh,"systemctl is-active ovnex-node1 ovnex-node2 ovnex-telem 2>/dev/null",10)

# .ovnex_secrets.json guncelle
sec["azure_seed_node"]={"host":HOST,"port":22,"user":USER,"pem":PEM,
    "p2p_port":28080,"rpc_port":28081,"note":"7/24 Azure mainnet seed"}
with open(SECRETS,"w",encoding="utf-8") as f: json.dump(sec,f,indent=2,ensure_ascii=False)

try:
    with urllib.request.urlopen(urllib.request.Request(
        "https://ovnex.io/api/stats.json",headers={"User-Agent":"OVNEX"}),timeout=10) as rs:
        st=json.loads(rs.read())
    print("\nstats.json: h=%s blocks=%d" % (st.get("height"),len(st.get("blocks",[]))))
except: pass

ssh.close()

print("\n" + "="*60)
print("AZURE MAINNET SEED NODE — FINAL RAPOR")
print("="*60)
print("SSH     : ssh -i ovnex_key.pem azureuser@%s" % HOST)
print("Height  : %d" % h_fin)
print("Zorluk  : %d" % diff_fin)
print("Mining  : RPC denendi | Busy: %s" % busy_fin)
print("Servisler: " + out_svcs.replace("\n"," | "))
print("Chain   : https://ovnex.io/api/chain_backup.tar.gz")
print("Explorer: https://ovnex.io/explorer.html")
print("Seed    : 172.174.131.15:28080")
print("="*60)
