#!/usr/bin/env python3
import paramiko, time

AZURE_HOST = "172.174.131.15"
AZURE_USER = "azureuser"
KEY_PATH   = r"C:\Ovnex_Blockhain\ovnex_key.pem"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
pkey = paramiko.RSAKey.from_private_key_file(KEY_PATH)
print(f"Connecting to {AZURE_HOST}...")
ssh.connect(AZURE_HOST, username=AZURE_USER, pkey=pkey, timeout=20)
print("Connected!")

stdin, stdout, stderr = ssh.exec_command("curl -s http://127.0.0.1:28081/get_height && echo OK", timeout=30)
out = stdout.read().decode().strip()
err = stderr.read().decode().strip()
print(f"Height: {out}")
print(f"Err: {err}")

stdin, stdout, stderr = ssh.exec_command("df -h /home/azureuser && free -h", timeout=20)
print(stdout.read().decode().strip())

ssh.close()
print("Done.")
