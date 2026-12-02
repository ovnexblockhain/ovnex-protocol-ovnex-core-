import paramiko, json, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8-sig") as f:
    s = json.load(f)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(s["ssh_host"], port=int(s["ssh_port"]), username=s["ssh_user"], password=s["ssh_pass"], timeout=30)
sftp = ssh.open_sftp()
web = s["web_path"]

files = [
    (r"C:\Ovnex_Blockhain\ovnex-miner-kit-v2.zip", web + "/downloads/ovnex-miner-kit-v2.zip"),
    (r"C:\Ovnex_Blockhain\ovnex-website\pool.html",              web + "/pool.html"),
]
for local, remote in files:
    sftp.put(local, remote)
    print(f"OK: {os.path.basename(local)}")

sftp.close(); ssh.close()
print("DEPLOY OK")
