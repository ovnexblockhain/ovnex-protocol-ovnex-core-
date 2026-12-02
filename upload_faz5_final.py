#!/usr/bin/env python3
"""Upload GUI wallet ZIP + updated explorer.html to Hostinger"""
import paramiko, json, tempfile, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(S["ssh_host"], port=S["ssh_port"], username=S["ssh_user"], password=S["ssh_pass"], timeout=30)
print(f"✓ Hostinger bağlandı")

sftp = ssh.open_sftp()
WEB = S["web_path"]

files = {
    r"C:\Ovnex_Blockhain\ovnex-website\explorer.html": WEB+"/explorer.html",
    r"C:\Ovnex_Blockhain\OVNEX-Windows-GUI-Wallet-v1.0.zip": WEB+"/downloads/OVNEX-Windows-GUI-Wallet-v1.0.zip",
    r"C:\Ovnex_Blockhain\ovnex-desktop-wallet\OVNEX-GUI-Wallet.html": WEB+"/downloads/OVNEX-GUI-Wallet.html",
}

# downloads dizini oluştur
_, out, _ = ssh.exec_command(f"mkdir -p {WEB}/downloads")
out.read()

for local, remote in files.items():
    if os.path.exists(local):
        sftp.put(local, remote)
        print(f"  ✓ {os.path.basename(local)} → {remote}")
    else:
        print(f"  ✗ BULUNAMADI: {local}")

sftp.close()
ssh.close()
print("\nHostinger yükleme tamamlandı.")
print("GUI Wallet URL: https://ovnex.io/downloads/OVNEX-GUI-Wallet.html")
print("ZIP URL:        https://ovnex.io/downloads/OVNEX-Windows-GUI-Wallet-v1.0.zip")
