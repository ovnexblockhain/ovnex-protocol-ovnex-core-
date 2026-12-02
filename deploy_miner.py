import paramiko, os, json

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    s = json.load(f)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(s["ssh_host"], port=int(s["ssh_port"]), username=s["ssh_user"], password=s["ssh_pass"], timeout=20)
sftp = ssh.open_sftp()
web = s["web_path"]

# downloads dizini var mı?
try:
    sftp.stat(web + "/downloads")
    print("downloads/ mevcut")
except FileNotFoundError:
    sftp.mkdir(web + "/downloads")
    print("downloads/ olusturuldu")

# Madenci kitini yükle
sftp.put(r"C:\Ovnex_Blockhain\ovnex-miner-kit-v2.zip", web + "/downloads/ovnex-miner-kit-v2.zip")
print("ovnex-miner-kit-v2.zip yuklendi")

# README.txt
sftp.put(r"C:\Ovnex_Blockhain\ovnex-miner-kit-v2\README.txt", web + "/downloads/README.txt")
print("README.txt yuklendi")

# sync_live_explorer.py de yükle (yedek olarak)
sftp.put(r"C:\Ovnex_Blockhain\sync_live_explorer.py", web + "/downloads/sync_live_explorer.py")
print("sync_live_explorer.py yuklendi")

sftp.close()
ssh.close()
print("DEPLOY TAMAMLANDI")
