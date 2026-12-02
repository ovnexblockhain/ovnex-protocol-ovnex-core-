import subprocess, time, urllib.request, json, os

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

# Kill old
subprocess.run(["pkill", "-f", "ovnex-wallet-rpc"], capture_output=True)
time.sleep(5)

# Start
cmd = ["/home/azureuser/ovnex/bin/ovnex-wallet-rpc",
    "--wallet-file", "/home/azureuser/ovnex/wallet/founder_v5.wallet",
    "--password", "simple",
    "--rpc-bind-port", "28083", "--rpc-bind-ip", "127.0.0.1",
    "--daemon-address", "127.0.0.1:28081",
    "--trusted-daemon", "--disable-rpc-login",
    "--log-level", "1", "--log-file", "/tmp/wallet_rpc_v5.log"]
proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(f"PID: {proc.pid}")

# Wait until RPC responds
print("Waiting for wallet-rpc to start...")
for i in range(30):
    time.sleep(2)
    try:
        r = rpc("get_height")
        print(f"wallet-rpc ready after {(i+1)*2}s, height: {r}")
        break
    except:
        if i % 5 == 0:
            print(f"  ...{(i+1)*2}s elapsed")
else:
    print("wallet-rpc did not start!")
    r = subprocess.run(["tail", "-10", "/tmp/wallet_rpc_v5.log"], capture_output=True, text=True)
    print(r.stdout)
    exit(1)

print("wallet-rpc is up!")
print("Saving PID to /tmp/wallet_rpc.pid")
with open("/tmp/wallet_rpc.pid", "w") as f:
    f.write(str(proc.pid))
print("Done. Run the transfer script now.")