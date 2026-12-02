import paramiko, os, sys

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"

local_base = r"C:\Ovnex_Blockhain\artifact-run18-temp"
remote_base = "/home/u389331892/ovnex"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=20)

# Dizinler
stdin, stdout, stderr = ssh.exec_command(f"mkdir -p {remote_base}/bin/lib {remote_base}/data {remote_base}/logs")
stdout.channel.recv_exit_status()
print("Dirs OK")

sftp = ssh.open_sftp()

# Lib files
lib_dir = os.path.join(local_base, "lib")
if os.path.isdir(lib_dir):
    for fname in os.listdir(lib_dir):
        local_path = os.path.join(lib_dir, fname)
        remote_path = f"{remote_base}/bin/lib/{fname}"
        sftp.put(local_path, remote_path)
    print(f"  Uploaded {len(os.listdir(lib_dir))} lib files")
else:
    print("WARNING: lib/ dir not found in temp")

sftp.close()

# Test
print("Testing ovnexd with full lib bundle...")
import time
cmd = f"LD_LIBRARY_PATH={remote_base}/bin/lib timeout 5 {remote_base}/bin/ovnexd --version 2>&1; " \
      f"LD_LIBRARY_PATH={remote_base}/bin/lib ldd {remote_base}/bin/ovnexd 2>&1 | grep 'not found' || echo 'ALL_LIBS_OK'"
stdin, stdout, stderr = ssh.exec_command(cmd)
stdout.channel.recv_exit_status()
out = stdout.read().decode().strip()
print(f"Test: {out[:500]}")

ssh.close()
