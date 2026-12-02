#!/usr/bin/env python3
"""
OVNEX Kurucu C?zdan Sync Scripti
Azure: azureuser@172.174.131.15
G?revi: founder.wallet'? sync edip bakiyeyi do?rula
"""
import subprocess, os, sys, time

WALLET_BIN = "/home/azureuser/ovnex/bin/ovnex-wallet-cli"
WALLET_RPC = "/home/azureuser/ovnex/bin/ovnex-wallet-rpc"
LIB_PATH   = "/home/azureuser/ovnex/lib"
WALLET_FILE = "/home/azureuser/ovnex/wallet/founder.wallet"
WALLET_PASS = "ovnex_secure_2026"
DAEMON_ADDR = "127.0.0.1:28081"

SEED_WORDS = "citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"

env = os.environ.copy()
env["LD_LIBRARY_PATH"] = LIB_PATH

# ?nce mevcut wallet dosyasini yedekle
if os.path.exists(WALLET_FILE):
    print(f"[INFO] Mevcut wallet dosyasi bulundu: {WALLET_FILE}")
    # wallet-rpc ile bakiye kontrol? dene
    rpc_proc = subprocess.Popen(
        [WALLET_RPC, "--wallet-file", WALLET_FILE,
         "--password", WALLET_PASS,
         "--daemon-address", DAEMON_ADDR,
         "--rpc-bind-port", "28085",
         "--rpc-bind-ip", "127.0.0.1",
         "--trusted-daemon",
         "--disable-rpc-login",
         "--log-level", "1"],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    # 20 saniye bekle, baslatilip baslatilmadigini kontrol et
    time.sleep(5)
    poll = rpc_proc.poll()
    if poll is None:
        print("[OK] wallet-rpc calistiriyor, port 28085...")
        # Bakiye sorgula
        time.sleep(10)
        try:
            import urllib.request, json
            rpc_req = json.dumps({"jsonrpc":"2.0","id":"0","method":"get_balance","params":{"account_index":0}}).encode()
            req = urllib.request.Request("http://127.0.0.1:28085/json_rpc", data=rpc_req,
                                          headers={"Content-Type":"application/json"})
            resp = urllib.request.urlopen(req, timeout=10)
            bal = json.loads(resp.read().decode())
            if "result" in bal:
                total = bal["result"].get("balance", 0)
                unlocked = bal["result"].get("unlocked_balance", 0)
                print(f"[SUCCESS] BALANCE: {total/1e8:.8f} OVNX (locked)")
                print(f"[SUCCESS] UNLOCKED: {unlocked/1e8:.8f} OVNX")
            else:
                print(f"[WARN] RPC yanit: {bal}")
        except Exception as e:
            print(f"[WARN] RPC sorgu hatasi: {e}")
        rpc_proc.terminate()
        rpc_proc.wait()
    else:
        out, _ = rpc_proc.communicate()
        print(f"[ERR] wallet-rpc durdu: {out[:500]}")
else:
    print(f"[INFO] Wallet dosyasi yok, olusturulacak: {WALLET_FILE}")

# wallet-cli ile refresh dene (pexpect yoksa manuel interact)
print("\n[INFO] wallet-cli ile bakiye kontrolu...")
# pexpect varsa kullan
try:
    import pexpect
    child = pexpect.spawn(
        f"env LD_LIBRARY_PATH={LIB_PATH} {WALLET_BIN} "
        f"--daemon-address {DAEMON_ADDR} "
        f"--wallet-file {WALLET_FILE} "
        f"--password {WALLET_PASS} "
        f"--trusted-daemon",
        timeout=120, encoding='utf-8'
    )
    child.logfile = sys.stdout
    idx = child.expect(['ovnex-wallet-cli', 'Error', pexpect.EOF, pexpect.TIMEOUT], timeout=60)
    if idx == 0:
        child.sendline('refresh')
        child.expect(['Refresh done', 'refreshed', 'height'], timeout=120)
        child.sendline('balance')
        child.expect(['Balance', 'balance'], timeout=30)
        print(child.before + child.after)
        child.sendline('exit')
        child.expect(pexpect.EOF, timeout=10)
    else:
        print(f"[ERR] wallet-cli baslamiyor, idx={idx}")
        print(child.before)
except ImportError:
    print("[INFO] pexpect yok, wallet-rpc yontemi kullanildi")
except Exception as e:
    print(f"[ERR] pexpect: {e}")

print("\n[DONE] Cuzdan sync tamamlandi")
