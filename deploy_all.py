import paramiko, json, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    s = json.load(f)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(s["ssh_host"], port=int(s["ssh_port"]), username=s["ssh_user"], password=s["ssh_pass"], timeout=30)
sftp = ssh.open_sftp()
web = s["web_path"]

files = [
    (r"C:\Ovnex_Blockhain\ovnex-website\presale.html",  web + "/presale.html"),
    (r"C:\Ovnex_Blockhain\ovnex-website\pool.html",     web + "/pool.html"),
    (r"C:\Ovnex_Blockhain\ovnex-website\index.html",    web + "/index.html"),
]

for local, remote in files:
    if os.path.exists(local):
        sftp.put(local, remote)
        print(f"OK: {os.path.basename(local)}")
    else:
        print(f"SKIP (not found): {local}")

sftp.close()
ssh.close()
print("DEPLOY TAMAMLANDI")
