import paramiko, os, time

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"

local_lib = r"C:\Ovnex_Blockhain\artifact-run18-temp\lib"
remote_lib = "/home/u389331892/ovnex/bin/lib"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=20)

# mkdir
stdin, stdout, stderr = ssh.exec_command(f"mkdir -p {remote_lib}")
stdout.channel.recv_exit_status()
print("lib/ dir OK")

sftp = ssh.open_sftp()
libs = os.listdir(local_lib)
print(f"Uploading {len(libs)} lib files...")
for i, fname in enumerate(libs):
    local = os.path.join(local_lib, fname)
    remote = f"{remote_lib}/{fname}"
    sftp.put(local, remote)
    if i % 5 == 0:
        print(f"  Progress: {i+1}/{len(libs)}")

sftp.close()
print(f"Done - all {len(libs)} libs uploaded")
ssh.close()
