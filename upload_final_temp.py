import paramiko, os

host = "46.202.156.227"
port = 65002
user = "u389331892"
pwd = "Stroame789!"

local_base = r"C:\Ovnex_Blockhain\artifact-run23-temp"
remote_bin = "/home/u389331892/ovnex/bin"

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(host, port=port, username=user, password=pwd, timeout=20)

# Önce: sunucudaki lib/ klasörünü temizle
stdin, stdout, stderr = ssh.exec_command(f"rm -rf {remote_bin}/lib && mkdir -p {remote_bin}/lib")
stdout.channel.recv_exit_status()
print("Cleaned lib/ dir")

# Yeni ovnexd (Run #23'ten)
sftp = ssh.open_sftp()
ovnexd_local = os.path.join(local_base, "ovnexd")
sftp.put(ovnexd_local, f"{remote_bin}/ovnexd")
print(f"Uploaded: ovnexd ({os.path.getsize(ovnexd_local)//1024}KB)")

# Kritik lib'ler (ICU data hariç - her halükarda deneyeceğiz)
# Önce ICU olmadan deneyelim - ICU eğer gerekirse ekleriz
critical_libs = [
    "libboost_chrono.so.1.74.0",
    "libboost_filesystem.so.1.74.0", 
    "libboost_program_options.so.1.74.0",
    "libboost_regex.so.1.74.0",
    "libboost_serialization.so.1.74.0",
    "libboost_thread.so.1.74.0",
    "libgcc_s.so.1",
    "libstdc++.so.6",
    "libhidapi-libusb.so.0",
    "libhidapi-hidraw.so.0",
    "libunbound.so.8",
    "libzmq.so.5",
    "libsodium.so.23",
    "libssl.so.3",
    "libcrypto.so.3",
    "libnorm.so.1",
    "libpgm-5.3.so.0",
    "libreadline.so.8",
    "libtinfo.so.6",
]

lib_dir = os.path.join(local_base, "lib")
for fname in critical_libs:
    local = os.path.join(lib_dir, fname)
    if os.path.exists(local):
        sftp.put(local, f"{remote_bin}/lib/{fname}")
        print(f"  Lib: {fname} ({os.path.getsize(local)//1024}KB)")

sftp.close()

# chmod
stdin, stdout, stderr = ssh.exec_command(f"chmod +x {remote_bin}/ovnexd")
stdout.channel.recv_exit_status()
print("chmod OK")

# ldd kontrol
stdin, stdout, stderr = ssh.exec_command(
    f"LD_LIBRARY_PATH={remote_bin}/lib ldd {remote_bin}/ovnexd 2>&1 | grep 'not found' || echo 'ALL_LIBS_OK'"
)
stdout.channel.recv_exit_status()
result = stdout.read().decode().strip()
print(f"ldd: {result}")

ssh.close()
