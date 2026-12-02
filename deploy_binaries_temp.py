import paramiko, os, sys, time

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=30)

print("[1] Dizinleri oluştur")
cmds = [
    "mkdir -p ~/ovnex/bin ~/ovnex/data ~/ovnex/logs",
]
for cmd in cmds:
    stdin, stdout, stderr = ssh.exec_command(cmd)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out: print(f"  OUT: {out}")
    if err: print(f"  ERR: {err}")

print("[2] ovnexd binary'sini upload et (14.2 MB)...")
sftp = ssh.open_sftp()
sftp.put(r"C:\Ovnex_Blockhain\mainnet-launcher\linux-v1.0.0\ovnexd", "/home/u389331892/ovnex/bin/ovnexd")
sftp.put(r"C:\Ovnex_Blockhain\mainnet-launcher\linux-v1.0.0\ovnex-wallet-cli", "/home/u389331892/ovnex/bin/ovnex-wallet-cli")
sftp.put(r"C:\Ovnex_Blockhain\mainnet-launcher\linux-v1.0.0\ovnex-wallet-rpc", "/home/u389331892/ovnex/bin/ovnex-wallet-rpc")
sftp.close()
print("  Upload TAMAM")

print("[3] Çalıştırma izni ver")
stdin, stdout, stderr = ssh.exec_command("chmod +x ~/ovnex/bin/ovnexd ~/ovnex/bin/ovnex-wallet-cli ~/ovnex/bin/ovnex-wallet-rpc")
stdout.channel.recv_exit_status()

print("[4] ovnexd versiyonunu kontrol et")
stdin, stdout, stderr = ssh.exec_command("~/ovnex/bin/ovnexd --version 2>&1 || echo 'No --version flag'")
stdout.channel.recv_exit_status()
print("  " + stdout.read().decode().strip())

print("[5] ldd ile dinamik bağımlılıkları kontrol et")
stdin, stdout, stderr = ssh.exec_command("ldd ~/ovnex/bin/ovnexd 2>&1 | head -20")
stdout.channel.recv_exit_status()
print("  " + stdout.read().decode().strip())

ssh.close()
print("DONE")
