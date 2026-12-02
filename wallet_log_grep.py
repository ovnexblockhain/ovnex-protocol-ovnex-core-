import subprocess
r = subprocess.run(["grep", "-i", "not enough\|unlocked_balance\|source_asset\|ZEPH.*available", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
for l in r.stdout.split("\n")[-20:]:
    if l.strip():
        print(l)