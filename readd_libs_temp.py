import paramiko, os

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"
remote = "/home/u389331892/ovnex"
local_lib = r"C:\Ovnex_Blockhain\artifact-run18-temp\lib"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=20)
sftp = ssh.open_sftp()

# Bundle'dan tüm missing lib'leri yükle
for fname in ["libstdc++.so.6", "libgcc_s.so.1", "libicui18n.so.70", "libicuuc.so.70", 
              "libicudata.so.70", "libpgm-5.3.so.0", "libnorm.so.1"]:
    local = os.path.join(local_lib, fname)
    if os.path.exists(local):
        sftp.put(local, f"{remote}/bin/lib/{fname}")
        print(f"Uploaded: {fname}")
sftp.close()

# ldd check
stdin, stdout, stderr = ssh.exec_command(
    f"LD_LIBRARY_PATH={remote}/bin/lib ldd {remote}/bin/ovnexd 2>&1 | grep 'not found' || echo 'ALL_LIBS_OK'"
)
stdout.channel.recv_exit_status()
result = stdout.read().decode().strip()
print(f"ldd: {result}")

if "ALL_LIBS_OK" in result or not result.strip():
    # Çalıştır
    print("Trying to run...")
    stdin, stdout, stderr = ssh.exec_command(
        f"LD_LIBRARY_PATH={remote}/bin/lib timeout 5 {remote}/bin/ovnexd --non-interactive 2>&1 | head -10"
    )
    import time; time.sleep(6)
    stdout.channel.recv_exit_status()
    print(stdout.read().decode())

ssh.close()
