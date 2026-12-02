#!/usr/bin/env python3
"""Upload v1.2.2 binary tarball to Azure (SCP only, no extraction)"""
import paramiko, os, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"
LOCAL_TAR  = r"C:\Ovnex_Blockhain\mainnet-launcher\ovnex-linux-x64-v1.2.2.tar.gz"
REMOTE_TAR = "/home/azureuser/ovnex-v122.tar.gz"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
print(f"Connecting...")
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print(f"Connected. Uploading {os.path.getsize(LOCAL_TAR)//1024//1024}MB...")

class Progress:
    def __init__(self, total):
        self.total = total
        self.last = 0
    def __call__(self, done, total):
        pct = done * 100 // total
        if pct // 10 != self.last // 10:
            self.last = pct
            print(f"  {pct}% ({done//1024//1024}MB / {total//1024//1024}MB)")

sftp = ssh.open_sftp()
sftp.put(LOCAL_TAR, REMOTE_TAR, callback=Progress(os.path.getsize(LOCAL_TAR)))
sftp.close()
print(f"Upload complete!")

# Verify
stdin, stdout, stderr = ssh.exec_command(f"ls -lh {REMOTE_TAR}", timeout=10)
print(stdout.read().decode().strip())

ssh.close()
print("Done.")
