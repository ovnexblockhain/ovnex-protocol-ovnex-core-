import paramiko, os

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"
local_base = r"C:\Ovnex_Blockhain\artifact-run23-temp"
remote_bin = "/home/u389331892/ovnex/bin"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=15)

# Sadece ovnexd yükle
sftp = ssh.open_sftp()
sftp.put(os.path.join(local_base, "ovnexd"), f"{remote_bin}/ovnexd")
print("ovnexd uploaded")

# libgcc + libstdc++ (stack smashing için)
for lib in ["libgcc_s.so.1", "libstdc++.so.6"]:
    p = os.path.join(local_base, "lib", lib)
    if os.path.exists(p):
        # Mevcut olanları kaldır önce
        pass
    
sftp.close()

# Clean lib/
stdin, stdout, stderr = ssh.exec_command(f"rm -rf {remote_bin}/lib && mkdir -p {remote_bin}/lib && chmod +x {remote_bin}/ovnexd")
stdout.channel.recv_exit_status()
print("lib cleaned, ovnexd chmod done")

ssh.close()
