import subprocess
r = subprocess.run(["grep", "-n", "ERROR\|FAIL\|invalid\|wrong\|password",
                    "/home/azureuser/ovnex/logs/wallet_rpc.log"], capture_output=True, text=True)
lines = r.stdout.split("\n")
for l in lines[-30:]:
    print(l)