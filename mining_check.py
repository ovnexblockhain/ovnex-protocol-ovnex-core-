import subprocess
import json
import urllib.request

# Mining status detailed
try:
    resp = urllib.request.urlopen("http://127.0.0.1:28081/mining_status", timeout=5)
    print("MINING_STATUS_HTTP:", resp.read().decode()[:500])
except Exception as e:
    print("MINING_HTTP_ERROR:", e)

# Node1 service config
r = subprocess.run(["cat", "/etc/systemd/system/ovnex-node1.service"], capture_output=True, text=True)
print("SERVICE FILE:")
print(r.stdout)

# Son 50 satirlik log - mining ile ilgili
r2 = subprocess.run(["grep", "-i", "mining\|mined\|error\|failed\|invalid\|miner", 
                      "/home/azureuser/ovnex/logs/node1.log"], capture_output=True, text=True)
lines = r2.stdout.split("\n")
print("MINING/ERROR LOGS (last 30):")
for l in lines[-30:]:
    print(l)