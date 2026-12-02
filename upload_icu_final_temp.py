import paramiko, os

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"
remote = "/home/u389331892/ovnex"
local_icu = r"C:\Ovnex_Blockhain\artifact-run23-temp\lib\libicudata.so.70"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=20)

sftp = ssh.open_sftp()
size_mb = os.path.getsize(local_icu) / 1024 / 1024
print(f"Uploading libicudata.so.70 ({size_mb:.1f}MB)...")
sftp.put(local_icu, f"{remote}/bin/lib/libicudata.so.70",
    callback=lambda t,tt: print(f"\r{t//1024//1024}MB/{tt//1024//1024}MB", end="", flush=True))
print(f"\nUpload OK")
sftp.close()

# ldd kontrol
stdin, stdout, stderr = ssh.exec_command(
    f"LD_LIBRARY_PATH={remote}/bin/lib ldd {remote}/bin/ovnexd 2>&1 | grep not.found || echo ALL_LIBS_OK"
)
stdout.channel.recv_exit_status()
print("ldd:", stdout.read().decode().strip())

ssh.close()
