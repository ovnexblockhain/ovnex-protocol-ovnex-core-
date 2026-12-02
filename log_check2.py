import subprocess
r = subprocess.run(["grep", "-n", "loaded\|unlocked\|balance\|ZEPH\|not enough", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
print(r.stdout[-3000:])