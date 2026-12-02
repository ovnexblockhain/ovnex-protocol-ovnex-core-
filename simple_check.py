import subprocess
r = subprocess.run(["/home/azureuser/ovnex/bin/ovnex-wallet-cli", "--help"], capture_output=True, text=True, timeout=10)
for l in r.stdout.split("\n"):
    if any(k in l.lower() for k in ["password", "ask", "prompt", "spend", "key"]):
        print(l.strip())